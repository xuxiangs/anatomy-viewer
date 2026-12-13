AV.module('lod', function (Lod) {
  // ---------- 细节层次：结构在屏幕上够大时，换成更精细的网格（按需下载，远看仍用轻量网格） ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Shaders = AV.use('shaders'), Scene = AV.use('scene'), Data = AV.use('data'), Specimen = AV.use('specimen'), Vis = AV.use('vis'), Batch = AV.use('batch'), Render = AV.use('render');
  Lod.buildHiIndex = buildHiIndex; Lod.lodPass = lodPass; Lod.addChunk = addChunk;
  var hiOf = {}; Lod.hiState = {}; Lod.hiBusy = 0;
  function buildHiIndex(sp) {
    hiOf = {}; Lod.hiState = {}; Lod.hiBusy = 0;
    (sp.hi || []).forEach(function (b, i) { b.ids.forEach(function (id) { hiOf[id] = i; }); });
  }
  function loadHi(i) {
    if (Lod.hiState[i]) return;
    var sp = Specimen.spec; Lod.hiState[i] = 'loading'; Lod.hiBusy++; $('hiload').hidden = false;
    Data.fetchChunk(sp.hi[i].file).then(function (d) {
      Lod.hiBusy--; if (!Lod.hiBusy) $('hiload').hidden = true;
      if (Specimen.spec !== sp) return;
      d.m.parts.forEach(function (q) { var p = Specimen.parts[q.id]; if (!p) return; p.geoLo = p.geoLo || p.front.geometry; p.geoHi = Specimen.makeGeo(d.m, d.buf, q); });
      Lod.hiState[i] = 'done'; lodPass(); AV.redraw();
    }, function () { Lod.hiBusy--; if (!Lod.hiBusy) $('hiload').hidden = true; Lod.hiState[i] = 'fail'; });
  }
  var RF = { on: true, cap: Math.min(window.innerWidth, window.innerHeight) < 700 ? 800000 : 2500000, tris: 0, reserved: 0, busy: 0, list: [] }; Lod.RF = RF;
  try { if (localStorage.getItem('refine') === '0') RF.on = false; } catch (e) {}
  function lodBase(p) { return p.useHi && p.geoHi ? p.geoHi : p.geoLo; }
  function edgeMm(g) {
    if (g.userData.ae) return g.userData.ae;
    var P = g.attributes.position.array, I = g.index.array, st = Math.max(1, Math.floor(I.length / 12000)) * 3, s = 0, n = 0;
    for (var i = 0; i + 2 < I.length; i += st) {
      var a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      var cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
      s += Math.sqrt(cx * cx + cy * cy + cz * cz) / 2; n++;
    }
    return (g.userData.ae = Math.sqrt(2.31 * s / Math.max(1, n)) || 1);
  }
  function refineDrop(p) {
    if (!p.geoSub) return;
    RF.tris -= p.geoSub.index.count / 3; p.geoSub.dispose(); p.geoSub = null; p.useSub = false;
    var i = RF.list.indexOf(p); if (i >= 0) RF.list.splice(i, 1);
  }
  function refineAsk(p, src, lv) {
    var cost = src.index.count / 3 * Math.pow(4, lv), available = RF.cap - RF.reserved - cost;
    if (p.rfBusy || available < 0) return;
    var w = Data.wk(); if (!w) return;
    for (var i = 0; i < RF.list.length && RF.tris > available; i++) if (!RF.list[i].useSub) { refineDrop(RF.list[i]); i--; }
    if (RF.tris > available) return;
    p.rfBusy = true; RF.busy++; RF.reserved += cost;
    var id = ++Data.WK.n, pos = src.attributes.position.array.slice(), idx = new Uint32Array(src.index.array), ao = src.attributes.aOut.array.slice(), af = src.attributes.aFat.array.slice();
    Data.WK.cb[id] = function (r) {
      p.rfBusy = false; RF.busy--; RF.reserved -= cost;
      if (r.error || Specimen.parts[p.id] !== p) { AV.redraw(); return; }
      var g = new THREE.BufferGeometry(), B = r.B;
      g.setAttribute('position', new THREE.BufferAttribute(r.P, 3)); g.setIndex(new THREE.BufferAttribute(r.I, 1));
      g.setAttribute('aOut', new THREE.BufferAttribute(r.A, 1, true)); g.setAttribute('aFat', new THREE.BufferAttribute(r.F, 1, true));
      g.setAttribute('normal', new THREE.BufferAttribute(r.N, 3));
      g.boundingBox = new THREE.Box3(new THREE.Vector3(B[0], B[1], B[2]), new THREE.Vector3(B[3], B[4], B[5]));
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(B[6], B[7], B[8]), B[9]);
      refineDrop(p); p.geoSub = g; p.subLv = lv; p.subSrc = src; RF.tris += r.I.length / 3; RF.list.push(p);
      lodPass(); AV.redraw();
    };
    try { w.postMessage({ id: id, op: 'refine', P: pos, I: idx, A: ao, F: af, lv: lv }, [pos.buffer, idx.buffer, ao.buffer, af.buffer]); }
    catch (err) { Data.WK.cb[id]({ error: 'worker' }); delete Data.WK.cb[id]; }
  }
  function lodPass() {
    if (!Vis.vis.ok || Render.smooth) return;
    var changed = false, px2 = (Vis.vis.W / Vis.vis.w) * (Vis.vis.H / Vis.vis.h);
    Specimen.order.forEach(function (id) {
      var p = Specimen.parts[id];
      if (AV.ask('hold', id)) return;
      var b = hiOf[id], it = Vis.vis.info[id], n = it ? it.n : 0, lv = 0;
      if (b !== undefined) {
        if (n > 2200 && !Lod.hiState[b]) loadHi(b);
        if (p.geoHi) p.useHi = p.useHi ? n > 450 : n > 1300;
      }
      var base = lodBase(p);
      if (RF.on && it && p.state === 's' && n * px2 > 2500) {
        var e = edgeMm(base) * Vis.pxPerMm(Vis.partAnchor(id) || p.center);
        var nt = base.index.count / 3;
        if (nt * 4 <= 700000 && e > (p.useSub ? 5 : 7)) lv = e > 16 && nt * 16 <= 700000 ? 2 : 1;
        if (lv && (!p.geoSub || p.subSrc !== base || p.subLv < lv)) refineAsk(p, base, lv);
      }
      p.useSub = lv > 0 && !!p.geoSub && p.subSrc === base;
      var g = p.useSub ? p.geoSub : base;
      if (g !== p.front.geometry) { p.front.geometry = g; if (p.back) p.back.geometry = g; changed = true; Batch.batchSync(p); }
    });
    if (changed) { Render.shadowSig = ''; AV.redraw(); }
  }
  function addChunk(data) {
    var m = data.m, buf = data.buf, added = [];
    m.parts.forEach(function (p) { if (p.sch) Specimen.SCHEM[p.id] = 1; });
    (m.pins || []).forEach(function (q) { if (Structures.META[q.id]) Specimen.PINS[q.id] = { id: q.id, p: new THREE.Vector3().fromArray(q.p), n: new THREE.Vector3().fromArray(q.n).normalize(), src: q.src, host: q.host }; });
    m.parts.forEach(function (p) {
      if (!Structures.META[p.id] || Specimen.parts[p.id]) return;
      var geo = Specimen.makeGeo(m, buf, p);
      var sub = p.group, group = Structures.coarseOf(sub);
      var solid = (!!Structures.CUT[group] || !!p.hol) && !(Specimen.spec.open && Specimen.spec.open[p.id]);
      var teach = Structures.teachColor(p.id, sub);
      var c = new THREE.Vector3(), s = new THREE.Vector3(); geo.boundingBox.getCenter(c); geo.boundingBox.getSize(s);
      var kind = Structures.kindOf(p.id, sub);
      var axis = kind === 16 ? new THREE.Vector3(p.w.b[10], p.w.b[11], p.w.b[12]) : (kind <= 3) ? Specimen.AXIS : Specimen.UP;
      var sc0 = Scene.scatterOf(kind);
      var u = { uKind: { value: kind }, uAxis: { value: axis }, uCtr: { value: c.clone() }, uAmp: { value: Structures.AMP[p.id] || 1 }, uRing: { value: p.id === 'trachea' ? 1 : 0 },
        uWrap: { value: sc0[0] }, uScatter: { value: new THREE.Vector3().fromArray(sc0[1]) }, uRim: { value: kind === 15 ? 0 : (kind === 9 || kind === 8 ? 0.05 : 0.11) } };
      var mat = new THREE.MeshPhysicalMaterial({ color: teach, roughness: 0.6, metalness: 0, clearcoat: 0, clearcoatRoughness: 0.16, side: solid ? THREE.FrontSide : THREE.DoubleSide,
        envMapIntensity: kind === 15 ? 0.15 : (kind === 9 ? 0.22 : 0.28) });
      var pid = Batch.PAR.on ? { value: Batch.PAR.n++ } : null;
      mat.userData.u = u; mat.userData.gh = { value: 0 };
      if (pid) { mat.userData.pid = pid; mat.onBeforeCompile = Batch.patchBatch; mat.customProgramCacheKey = Batch.keyBatch; mat.index0AttributeName = 'position'; }
      else mat.onBeforeCompile = Shaders.patchPhysical;
      var front = new THREE.Mesh(geo, mat); front.userData.id = p.id; front.receiveShadow = true; front.castShadow = true;
      var g = new THREE.Group(); g.add(front);
      var back = null, bm = null;
      if (solid) {
        bm = new THREE.MeshBasicMaterial({ color: Structures.CUT[group] || (p.id === 'b_urinary_bladder' ? 0xa86a5c : 0x9a4f45), side: THREE.BackSide });
        bm.userData.u = u;
        if (pid) { bm.userData.pid = pid; bm.onBeforeCompile = Batch.patchBatchCut; bm.customProgramCacheKey = Batch.keyBatchCut; bm.index0AttributeName = 'position'; }
        else bm.onBeforeCompile = Shaders.patchCut;
        back = new THREE.Mesh(geo, bm); back.userData.id = p.id; g.add(back);
      }
      Scene.root.add(g);
      var la = (p.la || []).map(function (a) { return { p: new THREE.Vector3(a[0], a[1], a[2]), n: new THREE.Vector3(a[3], a[4], a[5]) }; });
      Specimen.parts[p.id] = { id: p.id, group: group, sub: sub, g: g, front: front, back: back, geoLo: geo, center: c, size: s, state: 's', base: teach, la: la, r: geo.boundingSphere.radius, open: !!p.open,
        u: u, solid: solid, cutCol: solid ? bm.color.getHex() : 0, env: mat.envMapIntensity, ck: data.key || '', pi: pid ? pid.value : -1, bid: -1, own: -1, batched: false };
      if (pid) Batch.parSet(Specimen.parts[p.id]);
      if (back) back.visible = !!p.open;
      Specimen.order.push(p.id); Specimen.fronts.push(front); added.push(p.id);
    });
    var gi = {}; Structures.GROUPS.forEach(function (gr, i) { gi[gr.id] = i; });
    Specimen.order.sort(function (a, b) { return gi[Specimen.parts[a].group] - gi[Specimen.parts[b].group]; });
    return added;
  }
});
