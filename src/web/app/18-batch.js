AV.module('batch', function (Batch) {
  // ---------- 合批：静止、未选中、未高亮、不透明的结构按部位块合并成少数几个网格，一次绘制（原来每个结构一次绘制调用） ----------
  'use strict';
  var Structures = AV.use('structures'), Shaders = AV.use('shaders'), Scene = AV.use('scene'), Specimen = AV.use('specimen'), State = AV.use('state'), Clip = AV.use('clip');
  Batch.keyBatch = keyBatch; Batch.keyBatchCut = keyBatchCut; Batch.parSet = parSet; Batch.batchSync = batchSync;
  Batch.patchBatch = patchBatch; Batch.patchBatchCut = patchBatchCut; Batch.batchBuild = batchBuild;
  // 每个结构的着色参数（颜色、组织类型、肌纤维方向等）放进一张小数据纹理，顶点着色器按结构编号读取，外观与单独绘制一致
  var PAR = { on: Scene.renderer.capabilities.floatVertexTextures && Scene.renderer.capabilities.maxVertexTextures > 0, n: 0, rows: 0, data: null, tex: null, c: new THREE.Color() }; Batch.PAR = PAR;
  var PARU = { value: null }, PARH = { value: 1 }, PID_BATCH = { value: -1 }; Batch.PID_BATCH = PID_BATCH;
  function keyBatch() { return 'batch'; }
  function keyBatchCut() { return 'batchcut'; }
  function parSet(p) {
    var need = Math.ceil((p.pi + 1) * 5 / 1024);
    if (need > PAR.rows) {
      var rows = Math.max(need, PAR.rows * 2, Math.ceil(Object.keys(Structures.META).length * 5 / 1024) + 1), d = new Float32Array(1024 * rows * 4);
      if (PAR.data) d.set(PAR.data);
      if (PAR.tex) PAR.tex.dispose();
      PAR.data = d; PAR.rows = rows; PAR.tex = new THREE.DataTexture(d, 1024, rows, THREE.RGBAFormat, THREE.FloatType);
      PARU.value = PAR.tex; PARH.value = rows;
    }
    var T = PAR.data, o = p.pi * 20, u = p.u, col = PAR.c.set(p.base), cut = new THREE.Color(p.cutCol || 0);
    T[o] = col.r; T[o + 1] = col.g; T[o + 2] = col.b; T[o + 3] = u.uKind.value + 32 * (p.own + 1);
    T[o + 4] = u.uAxis.value.x; T[o + 5] = u.uAxis.value.y; T[o + 6] = u.uAxis.value.z; T[o + 7] = u.uAmp.value;
    T[o + 8] = u.uCtr.value.x; T[o + 9] = u.uCtr.value.y; T[o + 10] = u.uCtr.value.z; T[o + 11] = u.uRing.value;
    T[o + 12] = u.uScatter.value.x; T[o + 13] = u.uScatter.value.y; T[o + 14] = u.uScatter.value.z; T[o + 15] = u.uWrap.value;
    T[o + 16] = u.uRim.value; T[o + 17] = cut.r; T[o + 18] = cut.g; T[o + 19] = cut.b;
    PAR.tex.needsUpdate = true;
  }
  var BAT = { on: PAR.on, groups: {}, dirty: {}, first: true, seq: 0, gen: 0, gk: -1, byKey: null, oix: null }; Batch.BAT = BAT;
  var batchRoot = new THREE.Group(); Batch.batchRoot = batchRoot; Scene.root.add(batchRoot);
  try { if (localStorage.getItem('batch') === '0') BAT.on = false; } catch (e) {}
  var NO_BATCH = { value: -1 }, NO_GHOST = { value: 0 };
  function batchKey(p) { return (p.ck || '?') + '|' + (p.solid ? 's' : 'd') + '|' + (p.state === 'g' ? 'g' : 's'); }
  function batchMark(p) { var k = (p.ck || '?') + '|' + (p.solid ? 's' : 'd'); BAT.dirty[k + '|s'] = 1; BAT.dirty[k + '|g'] = 1; BAT.gen++; }
  function batchAll() { Specimen.order.forEach(function (id) { batchMark(Specimen.parts[id]); }); }
  AV.on('rebatch', batchAll);
  function batchStatic(p) {
    var ghost = p.state === 'g';
    return BAT.on && (p.state === 's' || ghost) && !State.HL[p.group] && !AV.ask('loose', p) &&
      (ghost || !p.front.material.transparent) && !(p.open && p.back) && p.g.position.lengthSq() === 0;
  }
  function batchDyn(p) { return State.selected === p.id || !!p.useHi || !!p.useSub; }
  function setOwner(p, v) {
    if (p.own === v || p.pi < 0) return;
    p.own = v; PAR.data[p.pi * 20 + 3] = p.u.uKind.value + 32 * (v + 1); PAR.tex.needsUpdate = true;
  }
  function batchShow(p) {
    var dyn = batchDyn(p);
    setOwner(p, dyn ? -1 : p.bid);
    p.front.visible = dyn;
    if (p.back) p.back.visible = dyn && p.state === 's' && (Clip.clip.on || p.open);
  }
  function batchSync(p) {
    var want = batchStatic(p) ? batchKey(p) : '';
    if (p.bid >= 0 && want === p.batched) { batchShow(p); return; }
    if (p.bid >= 0) { setOwner(p, -1); p.front.visible = true; if (p.back) p.back.visible = p.state === 's' && (Clip.clip.on || p.open); }
    if (want || p.bid >= 0) batchMark(p);
  }
  var BATCH_V = [
    'attribute float aPid; uniform sampler2D uPar; uniform float uParH; uniform float uPid; uniform float uBatch;',
    'varying float uKind; varying vec3 uAxis; varying vec3 uCtr; varying float uAmp; varying float uRing; varying float uWrap; varying vec3 uScatter; varying float uRim; varying vec3 vPartCol;',
    'vec4 tPar(float k){ float i = (uPid < 0.0 ? aPid : uPid)*5.0 + k; return texture2D(uPar, vec2((mod(i, 1024.0) + 0.5)/1024.0, (floor(i/1024.0) + 0.5)/uParH)); }'
  ].join('\n');
  var BATCH_VMAIN = 'vec4 q0 = tPar(0.0); vec4 q1 = tPar(1.0); vec4 q2 = tPar(2.0); vec4 q3 = tPar(3.0); vec4 q4 = tPar(4.0);\n' +
    'float bOwn = floor(q0.a / 32.0); float bHide = (uPid < 0.0 && abs(bOwn - 1.0 - uBatch) > 0.5) ? 1.0 : 0.0;\n' +
    'vPartCol = q0.rgb; uKind = q0.a - 32.0 * bOwn; uAxis = q1.xyz; uAmp = q1.w; uCtr = q2.xyz; uRing = q2.w; uScatter = q3.rgb; uWrap = q3.a; uRim = q4.r;';
  var BATCH_HIDE = '#include <project_vertex>\nif (bHide > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);';
  var GLSL_COMMON_B = Shaders.GLSL_COMMON.replace('uniform float uKind; uniform vec3 uAxis; uniform vec3 uCtr; uniform float uAmp; uniform float uRing;',
    'varying float uKind; varying vec3 uAxis; varying vec3 uCtr; varying float uAmp; varying float uRing; varying float uWrap; varying vec3 uScatter; varying float uRim; varying vec3 vPartCol;');
  function patchBatch(shader) {
    shader.doubleSided = true;
    shader.uniforms.uTex = Shaders.TEX; shader.uniforms.uOct = Shaders.OCT; shader.uniforms.uShadowLive = Shaders.SHADOW_LIVE; shader.uniforms.uPar = PARU; shader.uniforms.uParH = PARH; shader.uniforms.uGhost = this.userData.gh || NO_GHOST;
    shader.uniforms.uPid = this.userData.pid; shader.uniforms.uBatch = this.userData.bid || NO_BATCH;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + Shaders.VDECL + '\n' + BATCH_V)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + Shaders.VMAIN + '\n' + BATCH_VMAIN)
      .replace('#include <project_vertex>', BATCH_HIDE);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uShadowLive; uniform float uGhost;\n' + GLSL_COMMON_B + '\n' + Shaders.GLSL_TISSUE)
      .replace('#include <lights_fragment_begin>', Shaders.LIGHTS_BEGIN)
      .replace('#include <lights_physical_pars_fragment>', Shaders.SSS_OK ? Shaders.LIGHTS_SSS : '#include <lights_physical_pars_fragment>')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
        'totalEmissiveRadiance += uScatter * diffuseColor.rgb * pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 3.0) * uRim;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vPartCol;\nvec3 tCol; float tH; float tR; float tC;\nfloat tFw = max(length(fwidth(vObj)), 1e-4);\ntissue(vObj, diffuseColor.rgb, tFw, tCol, tH, tR, tC);\ndiffuseColor.rgb = mix(diffuseColor.rgb, tCol, uTex);')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, tR, uTex);')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(mix(normal, tBump(-vViewPosition, normal, tH), uTex));\n' + Shaders.GHOST_F)
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.clearcoat = saturate(mix(material.clearcoat, tC, uTex));');
  }
  function patchBatchCut(shader) {
    shader.uniforms.uTex = Shaders.TEX; shader.uniforms.uOct = Shaders.OCT; shader.uniforms.uPar = PARU; shader.uniforms.uParH = PARH;
    shader.uniforms.uPid = this.userData.pid; shader.uniforms.uBatch = this.userData.bid || NO_BATCH;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + Shaders.VDECL + '\n' + BATCH_V)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + Shaders.VMAIN + '\n' + BATCH_VMAIN + '\nvPartCol = q4.gba;')
      .replace('#include <project_vertex>', BATCH_HIDE);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_COMMON_B + '\n' + Shaders.GLSL_CUT)
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = mix(vPartCol, tcut(vObj, vPartCol), uTex);');
  }
  function batchFree(key) {
    var b = BAT.groups[key]; if (!b) return;
    b.meshes.forEach(function (m) { batchRoot.remove(m); m.material.dispose(); if (m.customDepthMaterial) m.customDepthMaterial.dispose(); }); if (b.idm) b.idm.dispose();
    if (b.geo) b.geo.dispose();
    b.ids.forEach(function (id) {
      var p = Specimen.parts[id]; if (!p || p.bid !== b.bid) return;
      p.batched = false; p.bid = -1; setOwner(p, -1); p.front.visible = true;
      if (p.back) p.back.visible = p.state === 's' && (Clip.clip.on || p.open);
    });
    delete BAT.groups[key];
  }
  function batchBuild(budget) {
    var keys = Object.keys(BAT.dirty); if (!keys.length && !BAT.first) return;
    BAT.first = false;
    var t0 = performance.now();
    if (BAT.gk !== BAT.gen) {
      var byKey = {}, oix = {};
      if (BAT.on) Specimen.order.forEach(function (id, i) {
        oix[id] = i; var p = Specimen.parts[id], k = batchKey(p);
        if (BAT.dirty[k] && batchStatic(p)) (byKey[k] || (byKey[k] = [])).push(id);
      });
      BAT.byKey = byKey; BAT.oix = oix; BAT.gk = BAT.gen;
    }
    for (var n = 0; n < keys.length; n++) {
      if (n && performance.now() - t0 > budget) break;
      var ids = BAT.byKey[keys[n]];
      delete BAT.dirty[keys[n]]; batchFree(keys[n]);
      if (ids && ids.length >= 4) batchMake(keys[n], ids, BAT.oix);
    }
    if (!Object.keys(BAT.dirty).length) { BAT.byKey = BAT.oix = null; BAT.gk = -1; State.stateVer++; }
  }
  var OWN_DECL = 'attribute float aPid; uniform sampler2D uPar; uniform float uParH; uniform float uBatch;';
  var OWN_V = 'float bI = aPid*5.0; float bA = texture2D(uPar, vec2((mod(bI, 1024.0) + 0.5)/1024.0, (floor(bI/1024.0) + 0.5)/uParH)).a; float bHide = abs(floor(bA / 32.0) - 1.0 - uBatch) > 0.5 ? 1.0 : 0.0;';
  function patchBatchId(sh) {
    sh.uniforms.uPar = PARU; sh.uniforms.uParH = PARH; sh.uniforms.uBatch = this.userData.bid;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aOrd; ' + OWN_DECL + ' varying vec3 vIdc;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvIdc = vec3(mod(floor(aOrd / 65536.0), 256.0), mod(floor(aOrd / 256.0), 256.0), mod(aOrd, 256.0)) / 255.0;\n' + OWN_V)
      .replace('#include <project_vertex>', BATCH_HIDE);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vIdc;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vIdc;');
  }
  function patchBatchDepth(sh) {
    sh.uniforms.uPar = PARU; sh.uniforms.uParH = PARH; sh.uniforms.uBatch = this.userData.bid;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + OWN_DECL)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + OWN_V)
      .replace('#include <project_vertex>', BATCH_HIDE);
  }
  function keyBatchId() { return 'batchid'; }
  function keyBatchDepth() { return 'batchdepth'; }
  function batchMake(key, ids, oix) {
    var nv = 0, ni = 0;
    ids.forEach(function (id) { var g = Specimen.parts[id].geoLo || Specimen.parts[id].front.geometry; nv += g.attributes.position.count; ni += g.index.count; });
    var P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), AO = new Uint8Array(nv), AF = new Uint8Array(nv), PID = new Float32Array(nv), ORD = new Float32Array(nv), I = new Uint32Array(ni);
    var ov = 0, oi = 0, bid = BAT.seq = (BAT.seq + 1) % 400000, bu = { value: bid };
    ids.forEach(function (id) {
      var p = Specimen.parts[id], g = p.geoLo || p.front.geometry, n = g.attributes.position.count, idx = g.index.array;
      P.set(g.attributes.position.array, ov * 3); N.set(g.attributes.normal.array, ov * 3);
      AO.set(g.attributes.aOut.array, ov); AF.set(g.attributes.aFat.array, ov); PID.fill(p.pi, ov, ov + n); ORD.fill(oix[id] + 1, ov, ov + n);
      for (var j = 0; j < idx.length; j++) I[oi + j] = idx[j] + ov;
      ov += n; oi += idx.length;
    });
    var geo = new THREE.BufferGeometry();
    function att(a, sz, norm) { var b = new THREE.BufferAttribute(a, sz, !!norm); b.onUploadCallback = function () { this.array = null; }; return b; }
    geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('normal', att(N, 3));
    geo.setAttribute('aOut', att(AO, 1, true)); geo.setAttribute('aFat', att(AF, 1, true)); geo.setAttribute('aPid', att(PID, 1)); geo.setAttribute('aOrd', att(ORD, 1));
    geo.setIndex(att(I, 1)); geo.computeBoundingSphere(); geo.computeBoundingBox();
    geo.attributes.position.onUploadCallback = function () { this.array = null; };
    var p0 = Specimen.parts[ids[0]], solid = p0.solid, ghost = p0.state === 'g';
    var mat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.6, metalness: 0, clearcoat: 0, clearcoatRoughness: 0.16, side: solid ? THREE.FrontSide : THREE.DoubleSide, envMapIntensity: 0.26,
      transparent: ghost, opacity: ghost ? 0.13 : 1, depthWrite: !ghost });
    mat.userData.pid = PID_BATCH; mat.userData.bid = bu; mat.onBeforeCompile = patchBatch; mat.customProgramCacheKey = keyBatch; mat.index0AttributeName = 'position';
    if (ghost) mat.userData.gh = { value: 1 };
    var mesh = new THREE.Mesh(geo, mat); mesh.castShadow = !ghost; mesh.receiveShadow = true; mesh.userData.batch = key; mesh.renderOrder = ghost ? 2 : 0;
    if (!ghost) {
      var dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
      dm.userData.bid = bu; dm.onBeforeCompile = patchBatchDepth; dm.customProgramCacheKey = keyBatchDepth; mesh.customDepthMaterial = dm;
    }
    batchRoot.add(mesh);
    var meshes = [mesh];
    if (solid && Clip.clip.on && !ghost) {
      var bmat = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.BackSide });
      bmat.userData.pid = PID_BATCH; bmat.userData.bid = bu; bmat.onBeforeCompile = patchBatchCut; bmat.customProgramCacheKey = keyBatchCut; bmat.index0AttributeName = 'position';
      var bmesh = new THREE.Mesh(geo, bmat); bmesh.userData.batch = key; batchRoot.add(bmesh); meshes.push(bmesh);
    }
    var idm = new THREE.MeshBasicMaterial({ color: 0xffffff, side: solid ? THREE.FrontSide : THREE.DoubleSide }); idm.toneMapped = false;
    idm.userData.bid = bu; idm.onBeforeCompile = patchBatchId; idm.customProgramCacheKey = keyBatchId;
    mesh.userData.idm = idm; mesh.userData.ghost = ghost;
    BAT.groups[key] = { ids: ids, meshes: meshes, geo: geo, idm: idm, bid: bid };
    ids.forEach(function (id) { var p = Specimen.parts[id]; p.batched = key; p.bid = bid; batchShow(p); });
  }

});
