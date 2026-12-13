AV.module('chunks', function (Chunks) {
  // ---------- 分块加载：先全身骨骼，其余按部位在需要时下载 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Scene = AV.use('scene'), Data = AV.use('data'), Specimen = AV.use('specimen'), Lod = AV.use('lod'), State = AV.use('state'), Tree = AV.use('tree'), Steps = AV.use('steps');
  Chunks.init = init; Chunks.loadChunk = loadChunk; Chunks.needChunks = needChunks; Chunks.whenReady = whenReady; Chunks.stateFor = stateFor; Chunks.regionSteps = regionSteps;
  var CHUNKS = __CHUNKS__, REGIONS = __REGIONS__; Chunks.CHUNKS = CHUNKS; Chunks.REGIONS = REGIONS;
  var chunkState = {}, chunkWait = {}; Chunks.region = ''; var FOCUS = Scene.HEART.clone(); Chunks.chunkState = chunkState; Chunks.FOCUS = FOCUS;
  function init(sp) {
    Specimen.spec = sp; Specimen.man = sp.man || {}; Specimen.parts = {}; Specimen.order = []; Specimen.fronts = []; State.selected = null; Specimen.PINS = {}; Specimen.SCHEM = {};
    Specimen.AXIS.fromArray(Specimen.man.axis || [0.659, -0.518, 0.546]).normalize();
    Lod.buildHiIndex(sp);
    Steps.steps = Structures.STEPS;
    $('spec-sub').textContent = sp.sub;
    $('missing').innerHTML = '';
    sp.missing.forEach(function (t) { var li = document.createElement('li'); li.textContent = t; $('missing').appendChild(li); });
  }
  function mbOf(ks) { return ks.reduce(function (a, k) { return a + (CHUNKS[k].mb || 0); }, 0); }
  var chunkProg = {}, loadT = 0;
  function loadText(busy) {
    var mb = mbOf(busy), got = busy.reduce(function (a, k) { return a + (CHUNKS[k].mb || 0) * (chunkProg[k] || 0); }, 0);
    return '正在加载' + busy.map(function (k) { return CHUNKS[k].label; }).join('、') + '（约 ' + Math.max(1, Math.round(mb)) + ' MB' + (got > 0 ? '，' + Math.round(got / mb * 100) + '%' : '') + '）…';
  }
  function loadProg(k, f) {
    chunkProg[k] = f;
    var now = performance.now(); if (f < 1 && now - loadT < 100) return;
    loadT = now; showLoad();
  }
  function showLoad() {
    var box = $('xload'), ks = $('boot').hidden ? (pending ? pending.keys : []) : Object.keys(chunkState);
    var busy = ks.filter(function (k) { return chunkState[k] === 'loading'; }), bad = ks.filter(function (k) { return chunkState[k] === 'fail'; });
    if (!$('boot').hidden) {
      box.hidden = true;
      if (busy.length && !$('boot').classList.contains('bad')) $('boot').textContent = loadText(busy);
    } else if (busy.length) {
      box.hidden = false; box.classList.remove('bad');
      box.textContent = loadText(busy);
    } else if (bad.length) {
      box.hidden = false; box.classList.add('bad'); box.textContent = CHUNKS[bad[0]].label + '没有加载出来，点这里重试。';
    } else box.hidden = true;
  }
  var treeTimer = 0;
  function scheduleTree() {
    if (!$('boot').hidden) return;
    clearTimeout(treeTimer); treeTimer = setTimeout(Tree.buildTree, 60);
  }
  function loadChunk(k) {
    if (!CHUNKS[k] || chunkState[k] === 'done') return Promise.resolve([]);
    if (chunkWait[k]) return chunkWait[k];
    chunkState[k] = 'loading'; chunkProg[k] = 0; showLoad();
    var pr = Data.DATA[k] ? Promise.resolve(Data.DATA[k]) : Data.fetchChunk(CHUNKS[k].file, function (f) { loadProg(k, f); }).then(function (d) { Data.DATA[k] = d; return d; });
    chunkWait[k] = pr.then(function (d) {
      d.key = k; var added = Lod.addChunk(d); chunkState[k] = 'done'; delete chunkWait[k]; AV.emit('rebatch');
      if (k === 'z' && d.m.lvc) { Specimen.man = d.m; Specimen.AXIS.fromArray(Specimen.man.axis).normalize(); }
      var s = Steps.steps[Steps.stepIndex];
      var show = s && !AV.ask('quiz') && !State.inspecting;
      added.forEach(function (id) { Specimen.parts[id].state = show ? stateFor(s, Specimen.parts[id]) : 'h'; State.paint(id); });
      $('count').textContent = Specimen.order.length; AV.emit('content'); scheduleTree(); showLoad(); AV.redraw();
      return added;
    }).catch(function (e) { chunkState[k] = 'fail'; delete chunkWait[k]; showLoad(); throw e; });
    return chunkWait[k];
  }
  function needChunks(ks) { return Promise.all((ks || []).map(function (k) { return loadChunk(k).catch(function () { return []; }); })); }
  var pending = null;
  function cancelWait() {
    if (!pending) return;
    pending.resolve(false); pending = null; showLoad();
  }
  function checkWait() {
    if (!pending || !pending.keys.every(function (k) { return chunkState[k] === 'done'; })) return;
    pending.resolve(true); pending = null;
  }
  function whenReady(ks, forStep) {
    cancelWait();
    if (!ks || !ks.length) return Promise.resolve(true);
    if (ks.some(function (k) { return !CHUNKS[k]; })) return Promise.resolve(false);
    return new Promise(function (resolve) {
      pending = { keys: ks, forStep: forStep, resolve: resolve };
      needChunks(ks).then(checkWait);
      showLoad();
    });
  }
  function cancelPick() { if (pending && !pending.forStep) { cancelWait(); return true; } }
  AV.on('pick', cancelPick);
  AV.on('inspect', cancelWait);
  AV.on('quizstart', cancelWait);
  AV.on('escape', cancelPick);
  $('xload').onclick = function () {
    if (pending) needChunks(pending.keys.filter(function (k) { return chunkState[k] === 'fail'; })).then(checkWait);
  };
  function stateFor(s, p) { return s.states[p.id] || s.states[p.sub] || s.states[p.group] || (s.region !== 'thorax' || Structures.CTX[p.group] ? 'h' : 's'); }
  // 部位
  REGIONS.forEach(function (r) {
    var b = document.createElement('button'); b.type = 'button'; b.dataset.region = r.key; b.setAttribute('aria-pressed', 'false');
    b.innerHTML = '<b>' + r.name + '</b><span>' + r.title + '</span>';
    b.onclick = function () { goRegion(r.key); };
    $('specs').appendChild(b);
    var opt = document.createElement('option'); opt.value = r.key; opt.textContent = r.name;
    $('region-pick').appendChild(opt);
  });
  $('region-pick').onchange = function () { goRegion(this.value); };
  var RNAME = {}; Chunks.RNAME = RNAME; REGIONS.forEach(function (r) { RNAME[r.key] = r.name; });
  if ($('intro-n')) $('intro-n').textContent = REGIONS.length + ' 个部位、' + Structures.STEPS.length + ' 个解剖步骤，';
  function regionSteps(key) { var a = []; Steps.steps.forEach(function (s, i) { if (s.region === key) a.push(i); }); return a; }
  function goRegion(key) { var a = regionSteps(key); if (a.length) Steps.goStep(a[0]); }

});
