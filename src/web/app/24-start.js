AV.module('start', function () {
  // ---------- 启动 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Scene = AV.use('scene'), Chunks = AV.use('chunks'), Tree = AV.use('tree'), Camera = AV.use('camera'), Steps = AV.use('steps'), Labels = AV.use('labels'), Batch = AV.use('batch'), Render = AV.use('render');
  function measureUI() { Render.resize(); Labels.hintH = $('hint').offsetHeight || Labels.hintH; AV.emit('resize'); }
  if (window.ResizeObserver) new ResizeObserver(measureUI).observe(Scene.stage); else window.addEventListener('resize', measureUI);
  measureUI();
  var boot = $('boot');
  (function () {
    var g = $('gpu-name'); if (g) g.textContent = Scene.GPU.name ? '显卡：' + Scene.GPU.name.replace(/^ANGLE \((.*)\)$/, '$1') : '';
    var saved = null; try { saved = localStorage.getItem('smooth'); } catch (e) {}
    if (Scene.GPU.soft) {
      var w = $('soft-warn'); if (w) w.hidden = false;
      if ($('perf-more')) $('perf-more').open = true;
      if (saved !== '0') Render.setSmooth(true, false);
      else if ($('soft-auto')) $('soft-auto').textContent = '可以在“外观和标注”里打开流畅模式。';
    } else if (saved === '1') Render.setSmooth(true, false);
  })();
  $('soft-close') && ($('soft-close').onclick = function () { $('soft-warn').hidden = true; });
  function warmUp() {
    if (!Batch.PAR.on) return;
    var geo = new THREE.BufferGeometry(), g = new THREE.Group(), mats = [];
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(9), 3));
    geo.setAttribute('aOut', new THREE.BufferAttribute(new Uint8Array(3), 1, true));
    geo.setAttribute('aFat', new THREE.BufferAttribute(new Uint8Array(3), 1, true));
    [THREE.FrontSide, THREE.DoubleSide].forEach(function (side) {
      var m = new THREE.MeshPhysicalMaterial({ roughness: 0.6, metalness: 0, clearcoat: 0, clearcoatRoughness: 0.16, side: side });
      m.userData.pid = Batch.PID_BATCH; m.onBeforeCompile = Batch.patchBatch; m.customProgramCacheKey = Batch.keyBatch; m.index0AttributeName = 'position'; mats.push(m);
    });
    var c = new THREE.MeshBasicMaterial({ side: THREE.BackSide });
    c.userData.pid = Batch.PID_BATCH; c.onBeforeCompile = Batch.patchBatchCut; c.customProgramCacheKey = Batch.keyBatchCut; c.index0AttributeName = 'position'; mats.push(c);
    mats.forEach(function (m) { var o = new THREE.Mesh(geo, m); o.castShadow = true; o.receiveShadow = true; g.add(o); });
    Scene.scene.remove(Scene.root); Scene.scene.add(g);
    try { Scene.renderer.compile(Scene.scene, Scene.camera); Scene.keepPrograms(); } catch (e) {}
    Scene.scene.remove(g); Scene.scene.add(Scene.root);
    mats.forEach(function (m) { m.dispose(); }); geo.dispose();
  }
  Chunks.init(Structures.SPECS[0]);
  function start(tries) {
    var gi = Steps.fromHash(), first = Steps.steps[gi], boot0 = ['b0'];
    if (first.chunks) first.chunks.forEach(function (c) { if (boot0.indexOf(c) < 0) boot0.push(c); });
    var loading = Promise.all(boot0.map(function (k) { return Chunks.loadChunk(k); }));
    if (!tries) requestAnimationFrame(function () { setTimeout(warmUp, 0); });
    loading.then(function () {
      Tree.buildTree();
      boot.hidden = true;
      Steps.goStep(Steps.fromHash(), true);
      if (Camera.fly) { Camera.fly.dur = 1; }
      AV.emit('started');
      (function loop(now) { Render.frame(now || performance.now()); requestAnimationFrame(loop); })();
    }, function () {
      if (tries < 2) { Object.keys(Chunks.chunkState).forEach(function (k) { if (Chunks.chunkState[k] === 'fail') delete Chunks.chunkState[k]; }); setTimeout(function () { start(tries + 1); }, 1500); return; }
      boot.textContent = '数据没有加载出来。请检查网络后刷新页面。'; boot.classList.add('bad');
    });
  }
  start(0);
});
