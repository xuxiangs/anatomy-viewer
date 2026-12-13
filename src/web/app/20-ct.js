AV.module('ct', function () {
  // ---------- 断层影像对照：把当前切面上所有已加载的结构切开，按组织类型填灰度，生成示意 CT / MRI ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), State = AV.use('state'), Clip = AV.use('clip');
  var ct = { on: false, mode: 'ct', paths: [], timer: 0 };
  var ctHint = $('ct-name').textContent, cv = $('ct-cv'), view = cv.getContext('2d');
  var base = document.createElement('canvas'), g = base.getContext('2d', { willReadFrequently: true });
  base.width = cv.width; base.height = cv.height;
  // tissue grey values: [CT soft-tissue window, CT bone window, T1, T2]
  var TIS = { air: [0, 0, 0, 0], fat: [40, 70, 228, 190], muscle: [132, 92, 78, 62], bone: [255, 235, 205, 150], cortex: [255, 255, 0, 0], cart: [150, 100, 95, 120],
    blood: [205, 110, 18, 22], vein: [180, 105, 18, 22], nerve: [118, 88, 110, 120], brain: [128, 88, 120, 105], deep: [134, 90, 130, 100], csf: [104, 80, 35, 245],
    liver: [148, 96, 112, 70], spleen: [140, 94, 92, 165], kidney: [175, 100, 100, 170], gland: [140, 94, 115, 125], bowel: [138, 94, 95, 110], lumen: [55, 70, 40, 200],
    lung: [12, 20, 15, 15], heart: [138, 94, 82, 70], lig: [120, 92, 40, 30], lymph: [125, 90, 105, 150], fluid: [104, 82, 35, 245], teeth: [255, 255, 0, 0], skin: [138, 94, 120, 110] };
  var RANK = { fat: 0, skin: 0, muscle: 2, lig: 3, cart: 4, bowel: 5, liver: 5, spleen: 5, kidney: 5, gland: 5, heart: 5, brain: 4, deep: 6, csf: 7, lung: 5, fluid: 6, lymph: 7, nerve: 8, vein: 8, blood: 9, bone: 10, teeth: 11 };
  function tissueOf(p) {
    var g = p.sub || p.group, id = p.id;
    if (/^(derm|cutan|space|perit|attach|att_|surf_hair)/.test(g) || /^line_|^lm:/.test(id) || /^fasc|fascia/.test(g) || g === 'cns_mening' || id === 'x_dura_mater_cranial' || id === 'x_pia_mater' || id === 'x_arachnoid_mater') return null;
    if (/^(surf_|surface)/.test(g) || /^reg_/.test(id)) return 'skin';
    if (/^bone_|^chest$/.test(g) || /^(t\d+|l1|c6|c7|rib|cc\d|manub|sternum|xiph|clav_|scap_)/.test(id)) return /cartilage|^cc\d/.test(id) ? 'cart' : 'bone';
    if (g === 'teeth') return 'teeth';
    if (/^joint_|^lig$/.test(g)) return /disc|meniscus|cartilage|labrum|symphysis/.test(id) ? 'cart' : 'lig';
    if (/^mus/.test(g)) return 'muscle';
    if (/^(art|aorta|pa|cor)/.test(g)) return 'blood';
    if (/^(vein|cava|pvein|pv|cvein)/.test(g)) return 'vein';
    if (/^(nerve|cond)/.test(g) || g === 'cns_cord' && /nerve|root/.test(id)) return 'nerve';
    if (/^lymph/.test(g)) return 'lymph';
    if (g === 'cns_vent') return 'csf';
    if (g === 'cns_deep') return 'deep';
    if (/^cns/.test(g)) return 'brain';
    if (g === 'lung') return 'lung';
    if (g === 'air' || g === 'cart') return /cart|cricoid|thycart/.test(id) ? 'cart' : 'lung';
    if (/^(wall|valve|pap|chord)$/.test(g)) return 'heart';
    if (/liver|segment_of_liver/.test(id)) return 'liver';
    if (/spleen/.test(id)) return 'spleen';
    if (/kidney|renal/.test(id)) return 'kidney';
    if (/bladder|gallbladder/.test(id)) return 'fluid';
    if (/stomach|duoden|jejun|ile|colon|caec|rectum|anal|eso|pharyn/.test(id)) return 'bowel';
    if (/^visc|^sense|abd|medi|peri/.test(g)) return /eyeball|vitreous|lens|cornea/.test(id) ? 'fluid' : 'gland';
    return 'gland';
  }
  function ctBasis() {
    var n = Scene.clipPlane.normal.clone(), axis = Clip.clip.axis, u, v;
    if (axis === 'y') { u = new THREE.Vector3(1, 0, 0); v = new THREE.Vector3(0, 0, -1); }
    else if (axis === 'z') { u = new THREE.Vector3(1, 0, 0); v = new THREE.Vector3(0, -1, 0); }
    else if (axis === 'x') { u = new THREE.Vector3(0, 0, -1); v = new THREE.Vector3(0, -1, 0); }
    else { u = new THREE.Vector3(0, 1, 0).cross(n); if (u.lengthSq() < 1e-4) u.set(1, 0, 0); u.normalize(); v = n.clone().cross(u).normalize().negate(); }
    return { n: n, u: u, v: v };
  }
  // cut every triangle of a part, chain the segments into closed loops (2D, image axes)
  function sliceLoops(geo, B, dPlane, quantKey) {
    var pos = geo.attributes.position.array, idx = geo.index.array, n = pos.length / 3, d = new Float32Array(n), N = B.n;
    var any = false, pos0 = false, neg0 = false;
    for (var i = 0; i < n; i++) { d[i] = pos[3 * i] * N.x + pos[3 * i + 1] * N.y + pos[3 * i + 2] * N.z + dPlane; if (d[i] > 0) pos0 = true; else neg0 = true; }
    if (!pos0 || !neg0) return null;
    var start = new Map(), segs = [];
    function pt(a, b) {
      var t = d[a] / (d[a] - d[b]), x = pos[3 * a] + (pos[3 * b] - pos[3 * a]) * t, y = pos[3 * a + 1] + (pos[3 * b + 1] - pos[3 * a + 1]) * t, z = pos[3 * a + 2] + (pos[3 * b + 2] - pos[3 * a + 2]) * t;
      var key = quantKey ? Math.round(x * 20) + ',' + Math.round(y * 20) + ',' + Math.round(z * 20) : (a < b ? a * 4194304 + b : b * 4194304 + a);
      return { k: key, x: x * B.u.x + y * B.u.y + z * B.u.z, y: x * B.v.x + y * B.v.y + z * B.v.z };
    }
    for (var f = 0; f < idx.length; f += 3) {
      var a = idx[f], b = idx[f + 1], c = idx[f + 2], sa = d[a] > 0, sb = d[b] > 0, sc = d[c] > 0;
      if (sa === sb && sb === sc) continue;
      var P, Q;
      // orient each segment consistently from the triangle winding
      if (sa === sb) { P = pt(b, c); Q = pt(c, a); if (!sc) { var t0 = P; P = Q; Q = t0; } }
      else if (sb === sc) { P = pt(c, a); Q = pt(a, b); if (!sa) { var t1 = P; P = Q; Q = t1; } }
      else { P = pt(a, b); Q = pt(b, c); if (!sb) { var t2 = P; P = Q; Q = t2; } }
      var sg = { P: P, Q: Q, used: false }; segs.push(sg); start.set(P.k, sg);
    }
    var loops = [];
    segs.forEach(function (s0) {
      if (s0.used) return;
      var L = [s0.P], s1 = s0, guard = 0;
      while (s1 && !s1.used && guard++ < 200000) { s1.used = true; L.push(s1.Q); s1 = start.get(s1.Q.k); }
      if (L.length > 2) loops.push(L);
    });
    return loops;
  }
  function loopArea(L) { var a = 0; for (var i = 0; i < L.length - 1; i++) a += L[i].x * L[i + 1].y - L[i + 1].x * L[i].y; return a / 2; }
  function ctRender() {
    if (!ct.on) return;
    var W = cv.width, Hh = cv.height, B = ctBasis(), dPlane = Scene.clipPlane.constant;
    var mi = { ct: 0, ctb: 1, t1: 2, t2: 3 }[ct.mode];
    var items = [], skin = [];
    var N0 = B.n, ax = Math.abs(N0.x), ay = Math.abs(N0.y), az = Math.abs(N0.z);
    Specimen.order.forEach(function (id) {
      var p = Specimen.parts[id];
      if (p.tis === undefined) p.tis = tissueOf(p);
      var t = p.tis; if (!t) return;
      var geo = p.geoLo || p.front.geometry;
      var bb = geo.boundingBox;
      if (bb && !AV.ask('hold', id)) {
        var cxb = (bb.min.x + bb.max.x) / 2, cyb = (bb.min.y + bb.max.y) / 2, czb = (bb.min.z + bb.max.z) / 2;
        var dc = cxb * N0.x + cyb * N0.y + czb * N0.z + dPlane, rr = ((bb.max.x - bb.min.x) * ax + (bb.max.y - bb.min.y) * ay + (bb.max.z - bb.min.z) * az) / 2 + 0.01;
        if (dc - rr > 0 || dc + rr <= 0) return;
      }
      if (t === 'skin') { var Ls = sliceLoops(geo, B, dPlane, true); if (Ls) skin.push.apply(skin, Ls); return; }
      var L = sliceLoops(geo, B, dPlane, false); if (!L || !L.length) return;
      items.push({ id: id, t: t, L: L });
    });
    // stitch the skin patches together across their shared borders
    var bodyLoops = [];
    if (skin.length) {
      var byStart = new Map(); skin.forEach(function (L) { byStart.set(L[0].k, L); });
      var used = new Set();
      skin.forEach(function (L) {
        if (used.has(L)) return;
        var out = [], cur = L, guard = 0;
        while (cur && !used.has(cur) && guard++ < 5000) { used.add(cur); out = out.concat(cur); cur = byStart.get(cur[cur.length - 1].k); }
        if (out.length > 3) bodyLoops.push(out);
      });
    }
    // frame: everything that was cut, with a margin
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    function ext(L) { L.forEach(function (q) { if (q.x < x0) x0 = q.x; if (q.x > x1) x1 = q.x; if (q.y < y0) y0 = q.y; if (q.y > y1) y1 = q.y; }); }
    bodyLoops.forEach(ext); if (!bodyLoops.length) items.forEach(function (it) { it.L.forEach(ext); });
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#000'; g.fillRect(0, 0, W, Hh);
    ct.paths = [];
    if (x1 < x0) {
      view.drawImage(base, 0, 0);
      $('ct-name').textContent = '这个切面上没有已加载的结构。'; $('ct-orient').textContent = ''; return;
    }
    var span = Math.max(x1 - x0, y1 - y0) * 1.08, sc = W / span, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    function path(Ls) { var P2 = new Path2D(); Ls.forEach(function (L) { L.forEach(function (q, i) { var X = (q.x - cx) * sc + W / 2, Y = (q.y - cy) * sc + Hh / 2; if (i) P2.lineTo(X, Y); else P2.moveTo(X, Y); }); P2.closePath(); }); return P2; }
    function grey(v) { return 'rgb(' + v + ',' + v + ',' + v + ')'; }
    // orientation of solid loops: the sign of the largest loop of each part, majority vote
    var votes = 0;
    items.forEach(function (it) { var best = 0; it.L.forEach(function (L) { var a = loopArea(L); if (Math.abs(a) > Math.abs(best)) best = a; }); it.area = Math.abs(best); votes += best > 0 ? 1 : -1; });
    var outer = votes >= 0 ? 1 : -1;
    if (bodyLoops.length) { g.fillStyle = grey(TIS.fat[mi]); g.fill(path(bodyLoops), 'nonzero'); }
    items.sort(function (a, b) { return (RANK[a.t] || 5) - (RANK[b.t] || 5) || b.area - a.area; });
    items.forEach(function (it) {
      var P2 = path(it.L), v = TIS[it.t][mi];
      g.fillStyle = grey(v); g.fill(P2, 'nonzero');
      var holes = it.L.filter(function (L) { return loopArea(L) * outer < 0; });
      if (holes.length && /bowel|heart|fluid/.test(it.t)) { g.fillStyle = grey(it.t === 'heart' ? TIS.blood[mi] : it.t === 'fluid' ? TIS.fluid[mi] : TIS.lumen[mi]); g.fill(path(holes), 'nonzero'); }
      if (it.t === 'bone' && (mi >= 2)) { g.strokeStyle = grey(TIS.cortex[mi]); g.lineWidth = Math.max(1.5, sc * 1.6); g.stroke(P2); }
      if (it.t === 'bone' && mi < 2) { g.strokeStyle = '#fff'; g.lineWidth = Math.max(1, sc * 1.2); g.stroke(P2); }
      ct.paths.push({ id: it.id, P: P2 });
    });
    // mild blur and noise so it reads as an image rather than a diagram
    try {
      var im = g.getImageData(0, 0, W, Hh), dd = im.data, seed = 12345;
      for (var i = 0; i < dd.length; i += 4) { seed = (seed * 1103515245 + 12345) & 0x7fffffff; var nz = ((seed >> 16) % 13) - 6; var vv = Math.max(0, Math.min(255, dd[i] + nz)); dd[i] = dd[i + 1] = dd[i + 2] = vv; }
      g.putImageData(im, 0, 0);
      g.filter = 'blur(0.6px)'; g.drawImage(base, 0, 0); g.filter = 'none';
    } catch (e) {}
    var ori = { y: '横断面，从足侧向头侧看：图左是身体右侧，图上是前方。', z: '冠状面，从前方看：图左是身体右侧，图上是上方。', x: '矢状面，从右侧看：图左是前方，图上是上方。' }[Clip.clip.axis] || '斜切面。';
    $('ct-orient').textContent = ori + ' 视野宽约 ' + Math.round(span / 10) + ' cm。';
    ctMark(State.selected);
  }
  function ctMark(id) {
    if (!ct.on || ct.timer) return;
    view.drawImage(base, 0, 0);
    var path = id && ct.paths.find(function (it) { return it.id === id; });
    if (AV.ask('quiz') === 'open') ct.caption = '请先在标本上完成自测。';
    else if (path) {
      var style = window.getComputedStyle(cv);
      view.lineJoin = 'round';
      view.strokeStyle = style.getPropertyValue('--s-ring'); view.lineWidth = 4; view.stroke(path.P);
      view.strokeStyle = style.getPropertyValue('--s-dot'); view.lineWidth = 2.4; view.stroke(path.P);
      ct.caption = Specimen.meta(id).zh;
    } else ct.caption = id ? '此层没有显示所选结构。' : ctHint;
    $('ct-name').textContent = ct.caption;
  }
  function ctBox() {
    var e = $('ct');
    ct.box = ct.on && e.offsetTop < Scene.stage.clientHeight && e.offsetLeft < Scene.stage.clientWidth ? { l: e.offsetLeft, t: e.offsetTop } : null;
  }
  function ctSchedule() {
    if (!ct.on) return;
    clearTimeout(ct.timer);
    ct.paths = [];
    $('ct-name').textContent = '正在生成示意影像…'; $('ct-orient').textContent = '';
    ct.timer = setTimeout(function () { ct.timer = 0; ctRender(); ctBox(); AV.redraw(); }, 140);
  }
  function ctOpen(on) {
    ct.on = on; $('ct').hidden = !on; $('ct-on').setAttribute('aria-pressed', String(on));
    if (on && !Clip.clip.on) { Clip.clip.on = true; Clip.clip.axis = 'y'; Clip.clip.pos = 0; Clip.applyClip(); }
    if (on) {
      view.clearRect(0, 0, cv.width, cv.height);
      ctSchedule();
    } else { clearTimeout(ct.timer); ct.timer = 0; ct.paths = []; }
    ctBox(); AV.redraw();
  }
  $('ct-on').onclick = function () { ctOpen(!ct.on); };
  $('ct-close').onclick = function () { ctOpen(false); };
  $('ct-mode').onchange = function (e) { ct.mode = e.target.value; clearTimeout(ct.timer); ct.timer = 0; ctRender(); };
  function ctHit(ev) {
    var r = cv.getBoundingClientRect(), x = (ev.clientX - r.left) * cv.width / r.width, y = (ev.clientY - r.top) * cv.height / r.height;
    for (var i = ct.paths.length - 1; i >= 0; i--) if (g.isPointInPath(ct.paths[i].P, x, y, 'nonzero')) return ct.paths[i].id;
    return null;
  }
  function ctName(ev) {
    if (!ct.paths.length || AV.ask('quiz') === 'open') return null;
    var id = ctHit(ev);
    $('ct-name').textContent = id ? Specimen.meta(id).zh : '这里没有可选的结构。';
    return id;
  }
  cv.addEventListener('mousemove', ctName);
  cv.addEventListener('mouseleave', function () { if (ct.paths.length) $('ct-name').textContent = ct.caption; });
  cv.addEventListener('click', function (ev) { var id = ctName(ev); if (id && Specimen.parts[id]) { if (Specimen.parts[id].state === 'h') State.setState(id, 's'); State.select(id, true); } });

  AV.on('pick', ctMark);
  AV.on('avoid', function () { return ct.on ? ct.box : null; });
  function closeIfOpen() { if (ct.on) ctOpen(false); }
  AV.on('clip', function () { if (Clip.clip.on) ctSchedule(); else closeIfOpen(); });
  AV.on('resize', ctBox);
  AV.on('leave', closeIfOpen);
  AV.on('step', function (s, ready) { if (s.ct) ready.then(function (ok) { if (ok) ctOpen(true); }); });
});
