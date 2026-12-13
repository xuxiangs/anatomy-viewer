AV.module('labels', function (Labels) {
  // ---------- 引线标注 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), Lod = AV.use('lod'), Chunks = AV.use('chunks'), State = AV.use('state'), Camera = AV.use('camera'), Clip = AV.use('clip'), Steps = AV.use('steps'), Layout = AV.use('layout'), Vis = AV.use('vis');
  Labels.chooseLabels = chooseLabels; Labels.updateLabels = updateLabels; Labels.hideHint = hideHint; Labels.refreshNow = refreshNow;
  function refreshNow() { return Vis.sync(updateLabels); }
  // 每次镜头停下，离屏渲染一遍"结构编号图"：每个像素记下最前面的结构。
  // 由此知道每个结构在屏幕上露出多少、露在哪里，标注就按露出的大小由大到小排，离得越近，细小的分支越会露出来被标上。
  var labelMode = 'auto', LBL = $('labels'), SVGL = $('leaders'), NS = 'http://www.w3.org/2000/svg';
  var lblPool = {}, displayed = {}, linePool = [], dotPool = [];
  $('lbl-mode').onchange = function (e) { labelMode = e.target.value; Vis.touch(); };
  var tmpV = new THREE.Vector3(), camDir = new THREE.Vector3();
  function getEl(pool, i, tag, parent) {
    if (!pool[i]) { pool[i] = document.createElementNS(NS, tag); parent.appendChild(pool[i]); }
    pool[i].style.display = ''; return pool[i];
  }
  // 标注点所在的结构不算遮挡（口在血管断端里，窝和嵴在透明的心壁上）
  var HOST = { o_svc: ['svc', 'ra'], o_ivc: ['ivc', 'ra'], o_cs: ['cs', 'ra', 'ivc', 'tv', 'tv_inf', 'tv_sep'], o_tv: ['tv', 'tv_inf', 'tv_sep', 'ra', 'rv'], o_mv: ['mv', 'mv_post', 'la', 'lv'],
    o_pv: ['pt', 'pv', 'pv_ant', 'pv_l', 'pv_r', 'rv'], o_av: ['asc', 'av', 'av_l', 'av_r', 'av_n', 'lv'], o_lca: ['lca', 'asc'], o_rca: ['rca', 'asc'],
    o_lspv: ['lspv', 'la'], o_lipv: ['lipv', 'la'], o_rspv: ['rspv', 'la'], o_ripv: ['ripv', 'la'], fossa: ['ra', 'la'], crista: ['ra'], pectinate: ['ra'],
    sinus_ven: ['ra'], conus: ['rv'], crest: ['rv'], vestib: ['lv'], sinus_t: ['peri'], sinus_o: ['peri', 'la'] };
  function hostShown(id) { return Specimen.parts[id] && Specimen.parts[id].state !== 'h'; }
  function pinContext(k, listed) {
    var host = Specimen.PINS[k].host;
    if (host) return !!hostShown(host);
    if (!listed && Chunks.region !== 'thorax') return false;
    if (HOST[k]) return HOST[k].some(hostShown);
    return !!listed && !State.inspecting;
  }
  function pinVisible(k) {
    var q = Specimen.PINS[k];
    if (Number($('explode').value) > 0.02) return false;
    camDir.copy(Scene.camera.position).sub(q.p).normalize();
    if (q.src === 'data' && q.n.dot(camDir) < -0.12) return false;
    if (Clip.clip.on && Scene.clipPlane.distanceToPoint(q.p) < 0) return false;
    var v = q.p.clone().project(Scene.camera); if (v.z > 1) return false;
    var W = Scene.stage.clientWidth, H = Scene.stage.clientHeight, px = (v.x + 1) / 2 * W, py = (1 - v.y) / 2 * H;
    var front = Vis.idAt(px, py);
    if (front === null) return false;
    if (q.host && front === q.host) return true;
    if (front === '') return q.host ? true : Chunks.region === 'thorax';
    if (HOST[k] && HOST[k].indexOf(front) >= 0) return true;
    var hp = Vis.visPointAt(px, py);
    if (hp) return hp.distanceTo(Scene.camera.position) > Scene.camera.position.distanceTo(q.p) - 3;
    var h = Vis.hitPart(front, px, py); if (!h) return true;
    return h.distance > Scene.camera.position.distanceTo(q.p) - 3;
  }
  function fallbackAnchor(k) {
    var p = Specimen.parts[k], best = null, bd = -9;
    p.la.forEach(function (a) {
      tmpV.copy(a.p).add(p.g.position);
      if (Clip.clip.on && Scene.clipPlane.distanceToPoint(tmpV) < 0) return;
      camDir.copy(Scene.camera.position).sub(tmpV).normalize();
      var d = a.n.dot(camDir); if (d > bd) { bd = d; best = tmpV.clone(); }
    });
    return best;
  }
  // 当前要标的结构：本步重点在前，其余按露出大小
  Labels.current = []; var ghostLbl = {};
  function chooseLabels() {
    Labels.current = []; ghostLbl = {};
    var open = AV.ask('quiz') === 'open';
    if (labelMode === 'off' || open) { if (State.selected && !open) Labels.current.push(State.selected); return; }
    var W = Scene.stage.clientWidth, H = Scene.stage.clientHeight, cap = Math.max(8, Math.min(32, Math.floor((H - 130) / 21) * 2));
    var s = Steps.steps[Steps.stepIndex] || {}, seen = {};
    function add(k, prio) { if (seen[k]) return; seen[k] = 1; Labels.current.push(k); }
    if (State.selected) add(State.selected);
    var forced = AV.ask('labels');
    if (forced) forced.forEach(function (k) { if (Specimen.parts[k] && Specimen.parts[k].state === 's' && (Vis.vis.info[k] || Specimen.parts[k].r * Vis.pxPerMm(Specimen.parts[k].center) < 4)) { add(k); if (!Vis.vis.info[k]) ghostLbl[k] = 1; } });
    (forced ? [] : (s.labels || [])).forEach(function (k) {
      if (Specimen.PINS[k]) { if (pinContext(k, true) && pinVisible(k)) add(k); }
      else if (Specimen.parts[k] && Specimen.parts[k].state === 's' && Vis.vis.info[k] && Vis.vis.info[k].n > 3) add(k);
      else if (Specimen.parts[k] && Specimen.parts[k].state === 'g') { add(k); ghostLbl[k] = 1; }
      // 远看时很小、编号图里没露出像素的结构（如淋巴结），按结构自身位置标注
      else if (Specimen.parts[k] && Specimen.parts[k].state === 's' && !Vis.vis.info[k] && Specimen.parts[k].r * Vis.pxPerMm(Specimen.parts[k].center) < 4) { add(k); ghostLbl[k] = 1; }
    });
    if (labelMode !== 'auto' || forced) return;
    if (W < 600) cap = Math.min(cap, Math.max(8, Math.floor(W / 32)));
    if (s.labels && s.labels.length && !State.selected) cap = Math.min(cap, Math.max(20, s.labels.length + 8));
    var minArea = 90;
    var cand = [];
    var quiet = {}; (s.quiet || []).forEach(function (g) { quiet[g] = 1; });
    Object.keys(Vis.vis.info).forEach(function (k) { var it = Vis.vis.info[k]; if (it.n >= minArea / 4 && !(Specimen.parts[k] && quiet[Specimen.parts[k].group])) cand.push({ k: k, sz: Math.sqrt(it.n * 4) }); });
    // 数据标志点和推算标志点：放大到一定程度才出现
    if (Number($('explode').value) < 0.02) Object.keys(Specimen.PINS).forEach(function (k) {
      if (seen[k] || !pinContext(k, false)) return;
      var q = Specimen.PINS[k], sz = 9 * Vis.pxPerMm(q.p);
      if (sz < 26) return;
      var v = q.p.clone().project(Scene.camera);
      if (v.z > 1 || Math.abs(v.x) > 0.92 || Math.abs(v.y) > 0.92) return;
      if (pinVisible(k)) cand.push({ k: k, sz: sz });
    });
    cand.sort(function (a, b) { return b.sz - a.sz; });
    for (var i = 0; i < cand.length && Labels.current.length < cap; i++) add(cand[i].k);
  }
  function anchorOf(k) {
    if (Specimen.PINS[k]) return { p: Specimen.PINS[k].p, calc: Specimen.PINS[k].src !== 'data' };
    var a = Vis.partAnchor(k) || ((k === State.selected || ghostLbl[k]) ? fallbackAnchor(k) : null);
    return a ? { p: a, calc: !!Specimen.SCHEM[k] } : null;
  }
  function updateLabels() {
    var W = Scene.stage.clientWidth, H = Scene.stage.clientHeight;
    if (Vis.tick(performance.now())) { chooseLabels(); Lod.lodPass(); }
    var items = [], box = AV.ask('avoid');
    var cx = tmpV.copy(Scene.controls.target).project(Scene.camera).x;
    cx = (cx + 1) / 2 * W;
    Labels.current.forEach(function (k, rank) {
      if (!Specimen.PINS[k] && (!Specimen.parts[k] || Specimen.parts[k].state === 'h')) return;
      var a = anchorOf(k); if (!a) return;
      var v = a.p.clone().project(Scene.camera);
      if (v.z > 1 || v.x < -1.05 || v.x > 1.05 || v.y < -1.05 || v.y > 1.05) return;
      items.push({ k: k, x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, calc: a.calc, rank: rank, len: Specimen.meta(k).zh.length });
    });
    var g = Layout.place(items, { W: W, H: H, cx: cx, box: box, topL: hintOn ? Labels.hintH + 22 : 14, topR: 118, chw: window.innerWidth <= 600 ? 11.2 : 12.5 });
    var L = g.L, R = g.R, colL = g.colL, colR = g.colR;
    var seen = {}, li = 0;
    function draw(it, left) {
      seen[it.k] = 1;
      var el = lblPool[it.k];
      if (!el) {
        el = document.createElement('button'); el.type = 'button'; el.className = 'lbl';
        var name = Specimen.meta(it.k).zh, side = /（[左右]）$/.exec(name), caption = document.createElement('span');
        el.title = name; el.setAttribute('aria-label', name);
        caption.textContent = side ? name.slice(0, -3) : name; el.appendChild(caption);
        if (side) el.appendChild(document.createTextNode(side[0]));
        el.onclick = (function (k) { return function () { if (AV.ask('quiz') === 'open') return; State.select(k, true); }; })(it.k);
        LBL.appendChild(el); lblPool[it.k] = el;
      }
      el.style.display = '';
      el.classList.toggle('calc', it.calc); el.classList.toggle('sel', State.selected === it.k);
      if (left) { el.style.left = ''; el.style.right = (W - colL) + 'px'; } else { el.style.right = ''; el.style.left = colR + 'px'; }
      el.style.maxWidth = Math.max(0, (left ? colL : W - colR) - 4) + 'px';
      el.style.top = it.ly + 'px';
      var ln = getEl(linePool, li, 'line', SVGL), dt = getEl(dotPool, li, 'circle', SVGL); li++;
      ln.setAttribute('x1', it.x); ln.setAttribute('y1', it.y); ln.setAttribute('x2', left ? colL - 2 : colR + 2); ln.setAttribute('y2', it.ly);
      ln.setAttribute('class', it.calc ? 'calc' : '');
      dt.setAttribute('cx', it.x); dt.setAttribute('cy', it.y); dt.setAttribute('r', Specimen.PINS[it.k] ? 3.6 : 2.6); dt.setAttribute('class', it.calc ? 'calc' : '');
    }
    L.forEach(function (it) { draw(it, true); }); R.forEach(function (it) { draw(it, false); });
    Object.keys(displayed).forEach(function (k) { if (!seen[k]) lblPool[k].style.display = 'none'; });
    displayed = seen;
    for (var i = li; i < linePool.length; i++) { linePool[i].style.display = 'none'; dotPool[i].style.display = 'none'; }
    Camera.updateZoomRead();
  }

  var hintOn = true; Labels.hintH = 50;
  function hideHint() { if (!hintOn) return; hintOn = false; $('hint').classList.add('gone'); }
  AV.on('inspect', hideHint);
  Scene.renderer.domElement.addEventListener('pointerdown', hideHint);
  setTimeout(hideHint, 12000);
  Scene.renderer.domElement.addEventListener('wheel', hideHint, { passive: true });

});
