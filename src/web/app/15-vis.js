AV.module('vis', function (Vis) {
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), State = AV.use('state'), Camera = AV.use('camera'), Clip = AV.use('clip'), Steps = AV.use('steps'), Batch = AV.use('batch');
  Vis.sigNow = sigNow; Vis.visPoll = visPoll; Vis.visPass = visPass; Vis.visFinish = visFinish; Vis.idAt = idAt; Vis.visPointAt = visPointAt;
  Vis.hitPart = hitPart; Vis.partAnchor = partAnchor; Vis.pxPerMm = pxPerMm; Vis.tick = tick; Vis.sync = sync; Vis.touch = touch;
  AV.on('content', function () { Vis.visDirty = true; });
  function tick(now) {
    var sg = sigNow();
    if (sg !== Vis.visSig) { Vis.visSig = sg; Vis.visDirty = true; visT = now; }
    if (Vis.visDirty && now - visT > 160 && !Camera.fly && !vis.pending) { Vis.visDirty = false; return visPass(); }
    return false;
  }
  function sync(run) {
    Vis.visSig = sigNow(); Vis.visDirty = true; visT = -1e9; visCancel();
    var va = visAsync; visAsync = false; run(); visAsync = va;
    var fresh = Vis.visFresh; Vis.visFresh = false; return fresh;
  }
  function touch() { Vis.visDirty = true; visT = 0; }
  function sigNow() {
    var c = Scene.camera.position, q = Scene.camera.quaternion;
    return [c.x.toFixed(1), c.y.toFixed(1), c.z.toFixed(1), q.x.toFixed(3), q.y.toFixed(3), q.z.toFixed(3), Steps.stepIndex, State.stateVer, Clip.clip.on, Clip.clip.pos, Clip.clip.axis, Clip.clip.flip, $('explode').value, Specimen.spec && Specimen.spec.key, Specimen.order.length, Scene.stage.clientWidth, Scene.stage.clientHeight].join('|');
  }
  var idMats = {}, idScene = new THREE.Scene(), visRay = new THREE.Raycaster();
  var vis = { rt: null, w: 0, h: 0, data: null, ok: false, info: {}, ids: [], depth: null, pending: null, pmi: new THREE.Matrix4(), mw: new THREE.Matrix4() }; Vis.visSig = ''; Vis.visDirty = true; var visT = 0; Vis.visFresh = false; Vis.vis = vis;
  var dpk = null;
  function visDepthRender() {
    if (!vis.rt.depthTexture) return false;
    if (!dpk) {
      var mat = new THREE.ShaderMaterial({ uniforms: { tDepth: { value: null } }, depthTest: false, depthWrite: false,
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: '#include <packing>\nuniform sampler2D tDepth; varying vec2 vUv; void main(){ gl_FragColor = packDepthToRGBA(texture2D(tDepth, vUv).x); }' });
      var q = new THREE.Mesh(new THREE.PlaneBufferGeometry(2, 2), mat); q.frustumCulled = false;
      dpk = { mat: mat, scene: new THREE.Scene(), cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), rt: null }; dpk.scene.add(q);
    }
    if (!dpk.rt || dpk.rt.width !== vis.w || dpk.rt.height !== vis.h) { if (dpk.rt) dpk.rt.dispose(); dpk.rt = new THREE.WebGLRenderTarget(vis.w, vis.h, { depthBuffer: false }); }
    dpk.mat.uniforms.tDepth.value = vis.rt.depthTexture;
    var cs = Scene.renderer.clippingPlanes; Scene.renderer.clippingPlanes = [];
    Scene.renderer.setRenderTarget(dpk.rt); Scene.renderer.render(dpk.scene, dpk.cam); Scene.renderer.setRenderTarget(null);
    Scene.renderer.clippingPlanes = cs;
    if (!vis.depth || vis.depth.length !== vis.w * vis.h * 4) vis.depth = new Uint8Array(vis.w * vis.h * 4);
    return true;
  }
  function visPoint(x, y) {
    if (!vis.depth || x < 0 || y < 0 || x >= vis.w || y >= vis.h) return null;
    var o = (y * vis.w + x) * 4, D = vis.depth; if (!vis.data[o + 3]) return null;
    var d = D[o] / 4294967296 + D[o + 1] / 16777216 + D[o + 2] / 65536 + D[o + 3] / 256;
    return new THREE.Vector3((x + 0.5) / vis.w * 2 - 1, (y + 0.5) / vis.h * 2 - 1, d * 2 - 1).applyMatrix4(vis.pmi).applyMatrix4(vis.mw);
  }
  function visPointAt(px, py) {
    if (!vis.depth) return null;
    var fx = px / vis.W * vis.w - 0.5, fy = (1 - py / vis.H) * vis.h - 0.5, x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
    var cx = Math.min(vis.w - 1, Math.max(0, Math.round(fx))), cy = Math.min(vis.h - 1, Math.max(0, Math.round(fy))), co = (cy * vis.w + cx) * 4, A = vis.data, D = vis.depth;
    if (!A[co + 3]) return null;
    var d = 0, ws = 0;
    for (var j = 0; j < 4; j++) {
      var x = x0 + (j & 1), y = y0 + (j >> 1); if (x < 0 || y < 0 || x >= vis.w || y >= vis.h) continue;
      var o = (y * vis.w + x) * 4; if (!A[o + 3] || A[o] !== A[co] || A[o + 1] !== A[co + 1] || A[o + 2] !== A[co + 2]) continue;
      var wt = ((j & 1) ? tx : 1 - tx) * ((j >> 1) ? ty : 1 - ty) + 1e-6;
      d += wt * (D[o] / 4294967296 + D[o + 1] / 16777216 + D[o + 2] / 65536 + D[o + 3] / 256); ws += wt;
    }
    if (!ws) return null;
    return new THREE.Vector3(px / vis.W * 2 - 1, 1 - py / vis.H * 2, d / ws * 2 - 1).applyMatrix4(vis.pmi).applyMatrix4(vis.mw);
  }
  function idMat(i, side) {
    var k = i + '_' + side;
    if (!idMats[k]) { idMats[k] = new THREE.MeshBasicMaterial({ color: i + 1, side: side }); idMats[k].toneMapped = false; }
    return idMats[k];
  }
  var visAsync = true, VR = { on: Scene.renderer.capabilities.isWebGL2, pbo: [null, null], fence: null, depth: false };
  function visReadAsync(hasDepth) {
    var gl = Scene.renderer.getContext(), n = vis.w * vis.h * 4;
    if (!VR.pbo[0]) VR.pbo = [gl.createBuffer(), gl.createBuffer()];
    Scene.renderer.setRenderTarget(vis.rt); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, VR.pbo[0]); gl.bufferData(gl.PIXEL_PACK_BUFFER, n, gl.STREAM_READ);
    gl.readPixels(0, 0, vis.w, vis.h, gl.RGBA, gl.UNSIGNED_BYTE, 0);
    if (hasDepth) {
      Scene.renderer.setRenderTarget(dpk.rt); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, VR.pbo[1]); gl.bufferData(gl.PIXEL_PACK_BUFFER, n, gl.STREAM_READ);
      gl.readPixels(0, 0, vis.w, vis.h, gl.RGBA, gl.UNSIGNED_BYTE, 0);
    }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); Scene.renderer.setRenderTarget(null);
    VR.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); VR.depth = hasDepth;
  }
  function visPoll() {
    var gl = Scene.renderer.getContext();
    if (gl.getSyncParameter(VR.fence, gl.SYNC_STATUS) !== gl.SIGNALED) return false;
    gl.deleteSync(VR.fence); VR.fence = null;
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, VR.pbo[0]); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, vis.data);
    if (VR.depth) { gl.bindBuffer(gl.PIXEL_PACK_BUFFER, VR.pbo[1]); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, vis.depth); }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    return true;
  }
  function visCancel() { if (VR.fence) { Scene.renderer.getContext().deleteSync(VR.fence); VR.fence = null; } vis.pending = null; }
  function visPass(sync) {
    var W = Scene.stage.clientWidth, H = Scene.stage.clientHeight; if (!W || !H) return true;
    if (vis.pending) visCancel();
    var div = W * H > 1100000 ? 3 : 2;
    var w = Math.max(80, Math.round(W / div)), h = Math.max(80, Math.round(H / div));
    if (!vis.rt || vis.w !== w || vis.h !== h) {
      if (vis.rt) vis.rt.dispose();
      var dtex = (Scene.renderer.capabilities.isWebGL2 || Scene.renderer.extensions.get('WEBGL_depth_texture')) ? new THREE.DepthTexture(w, h) : null;
      if (dtex) { dtex.type = THREE.UnsignedIntType; }
      vis.rt = new THREE.WebGLRenderTarget(w, h, dtex ? { depthTexture: dtex, depthBuffer: true } : {}); vis.w = w; vis.h = h; vis.data = new Uint8Array(w * h * 4);
    }
    var touched = [];
    Specimen.order.forEach(function (id, i) {
      var p = Specimen.parts[id];
      if (!p.g.visible) return;
      var draw = p.state === 's' && !(p.bid >= 0 && !p.front.visible);
      if (!draw && !p.front.visible && !(p.back && p.back.visible)) return;
      touched.push(p, p.front.material, p.back && p.back.material, p.front.visible, p.back && p.back.visible);
      if (!draw) { p.front.visible = false; if (p.back) p.back.visible = false; return; }
      p.front.visible = true;
      p.front.material = idMat(i, p.front.material.side);
      if (p.back) p.back.material = idMat(i, THREE.BackSide);
    });
    var cc = Scene.renderer.getClearColor(new THREE.Color()).getHex(), ca = Scene.renderer.getClearAlpha();
    var bsaved = Batch.batchRoot.children.map(function (m) { var v = [m, m.material, m.visible]; if (m.userData.idm && !m.userData.ghost && m.material.side !== THREE.BackSide) m.material = m.userData.idm; else m.visible = false; return v; });
    idScene.add(Scene.root);
    Scene.renderer.setClearColor(0x000000, 0);
    Scene.renderer.setRenderTarget(vis.rt); Scene.renderer.clear(); Scene.renderer.render(idScene, Scene.camera); Scene.renderer.setRenderTarget(null);
    Scene.renderer.setClearColor(cc, ca);
    Scene.scene.add(Scene.root); bsaved.forEach(function (v) { v[0].material = v[1]; v[0].visible = v[2]; });
    for (var t = 0; t < touched.length; t += 5) {
      var q = touched[t]; q.front.material = touched[t + 1]; q.front.visible = touched[t + 3];
      if (q.back) { q.back.material = touched[t + 2]; q.back.visible = touched[t + 4]; }
    }
    var hasDepth = visDepthRender();
    if (!hasDepth) vis.depth = null;
    vis.pmi.copy(Scene.camera.projectionMatrixInverse); vis.mw.copy(Scene.camera.matrixWorld);
    vis.ok = false; vis.W = W; vis.H = H;
    var job = { ids: Specimen.order.slice(), W: W, H: H, w: w, h: h };
    if (sync || !visAsync || !VR.on) {
      Scene.renderer.readRenderTargetPixels(vis.rt, 0, 0, w, h, vis.data);
      if (hasDepth) Scene.renderer.readRenderTargetPixels(dpk.rt, 0, 0, w, h, vis.depth);
      visFinish(job); return true;
    }
    visReadAsync(hasDepth); vis.pending = job;
    return false;
  }
  function visFinish(job) {
    var W = job.W, H = job.H, w = job.w, h = job.h, ids = job.ids;
    // 每个结构露出的像素数和重心
    var D = vis.data, n = ids.length, cnt = new Int32Array(n), sx = new Float64Array(n), sy = new Float64Array(n), x, y, o, k;
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) {
      o = (y * w + x) * 4; if (!D[o + 3]) continue;
      k = ((D[o] << 16) | (D[o + 1] << 8) | D[o + 2]) - 1; if (k < 0 || k >= n) continue;
      cnt[k]++; sx[k] += x; sy[k] += y;
    }
    // 离重心最近、而且四周也是自己的像素，作为引线落点（细长血管也能落在血管上）
    var bx = new Int32Array(n).fill(-1), by = new Int32Array(n), bd = new Float64Array(n).fill(1e18);
    for (y = 1; y < h - 1; y++) for (x = 1; x < w - 1; x++) {
      o = (y * w + x) * 4; if (!D[o + 3]) continue;
      k = ((D[o] << 16) | (D[o + 1] << 8) | D[o + 2]) - 1; if (k < 0 || k >= n || !cnt[k]) continue;
      var dx = x - sx[k] / cnt[k], dy = y - sy[k] / cnt[k], d = dx * dx + dy * dy;
      if (d >= bd[k]) continue;
      var inner = (D[o + 4 + 3] && D[o - 4 + 3] && D[o + w * 4 + 3] && D[o - w * 4 + 3] &&
        D[o + 4 + 2] === D[o + 2] && D[o - 4 + 2] === D[o + 2] && D[o + w * 4 + 2] === D[o + 2] && D[o - w * 4 + 2] === D[o + 2]);
      if (!inner && cnt[k] > 12) d += 40;
      if (d < bd[k]) { bd[k] = d; bx[k] = x; by[k] = y; }
    }
    var info = {};
    for (k = 0; k < n; k++) if (cnt[k] > 0 && bx[k] >= 0) info[ids[k]] = { n: cnt[k], px: (bx[k] + 0.5) / w * W, py: (1 - (by[k] + 0.5) / h) * H, vx: bx[k], vy: by[k], a3: null };
    vis.info = info; vis.ids = ids; vis.ok = true; vis.W = W; vis.H = H; Vis.visFresh = true;
  }
  function idAt(px, py) {
    if (!vis.ok) return null;
    var x = Math.floor(px / vis.W * vis.w), y = Math.floor((1 - py / vis.H) * vis.h);
    if (x < 0 || y < 0 || x >= vis.w || y >= vis.h) return null;
    var o = (y * vis.w + x) * 4; if (!vis.data[o + 3]) return '';
    var k = ((vis.data[o] << 16) | (vis.data[o + 1] << 8) | vis.data[o + 2]) - 1;
    return vis.ids[k] || '';
  }
  function hitPart(id, px, py) {
    var W = Scene.stage.clientWidth, H = Scene.stage.clientHeight, p = Specimen.parts[id];
    visRay.setFromCamera({ x: px / W * 2 - 1, y: -(py / H) * 2 + 1 }, Scene.camera);
    var objs = [p.front]; if (p.back) objs.push(p.back);
    var hs = visRay.intersectObjects(objs, false);
    for (var i = 0; i < hs.length; i++) if (!Clip.clip.on || Scene.clipPlane.distanceToPoint(hs[i].point) >= 0) return hs[i];
    return null;
  }
  // 结构的三维落点：编号图里露出的像素反投影到网格上
  function partAnchor(k) {
    var it = vis.info[k]; if (!it) return null;
    if (!it.a3) {
      var a = visPoint(it.vx, it.vy);
      if (!a) { var h = hitPart(k, it.px, it.py); a = h ? h.point.clone() : false; }
      it.a3 = a;
    }
    return it.a3 || null;
  }
  function pxPerMm(pt) {
    var d = Scene.camera.position.distanceTo(pt);
    return Scene.stage.clientHeight / (2 * d * Math.tan(THREE.MathUtils.degToRad(Scene.camera.fov / 2)));
  }
});
