AV.module('render', function (Render) {
  // ---------- 渲染：只在画面变化时重画；转动时降分辨率，停下后补一帧高质量画面和环境光遮蔽 ----------
  'use strict';
  var $ = AV.$, Shaders = AV.use('shaders'), Scene = AV.use('scene'), Specimen = AV.use('specimen'), Lod = AV.use('lod'), State = AV.use('state'), Camera = AV.use('camera'), Vis = AV.use('vis'), Labels = AV.use('labels'), Batch = AV.use('batch'), Ao = AV.use('ao');
  Render.setPR = setPR; Render.fitClip = fitClip;
  Render.setSmooth = setSmooth; Render.frame = frame;
  Render.resize = resize;
  Render.renderNow = renderNow;
  Render.setAO = setAO;
  Render.setShadow = setShadow;
  var hiDPR = false; try { hiDPR = localStorage.getItem('hi-dpr') === '1'; } catch (e) {}
  var gest = null; Render.smooth = false;
  try { var ms0 = parseFloat(localStorage.getItem('move-scale')); } catch (e) {}
  var stillScale = 1; try { var ss0 = parseFloat(localStorage.getItem('still-scale')); if (ss0 > 0.5 && ss0 <= 1) stillScale = ss0; } catch (e) {}
  $('hidpr-on').setAttribute('aria-pressed', String(hiDPR));
  $('hidpr-on').onclick = function () { hiDPR = !hiDPR; stillScale = 1; try { localStorage.setItem('hi-dpr', hiDPR ? '1' : '0'); localStorage.setItem('still-scale', '1'); } catch (e) {} $('hidpr-on').setAttribute('aria-pressed', String(hiDPR)); setPR(fullPR()); invalidate(); };
  function fullPR() { return Render.smooth ? Math.min(Scene.DPR, 1) : Math.max(0.75, Math.min(Scene.DPR, hiDPR ? 2 : 1.5) * stillScale); }
  function motionPR() { return fullPR() * moveScale; }
  var needs = 3, moving = false, lastMove = 0, lastT = 0, moveScale = (ms0 > 0.3 && ms0 <= 1) ? ms0 : (Scene.HIDPI ? 0.75 : 1), curPR = Scene.DPR, aoOn = true, aoFade = 0, shadowOn = true, shadowClear = false; Render.shadowSig = '';
  // 转动时阴影图清空（不画阴影，避免阴影跟着镜头滑动），停下后重算一次
  function clearShadow() {
    if (!Scene.key.shadow.map) return;
    var cc = Scene.renderer.getClearColor(new THREE.Color()).getHex(), ca = Scene.renderer.getClearAlpha();
    Scene.renderer.setRenderTarget(Scene.key.shadow.map); Scene.renderer.setClearColor(0xffffff, 1); Scene.renderer.clear(); Scene.renderer.setRenderTarget(null);
    Scene.renderer.setClearColor(cc, ca);
  }
  function invalidate(n) { needs = Math.max(needs, n || 2); }
  AV.redraw = invalidate;
  function resize() {
    var w = Scene.stage.clientWidth, h = Scene.stage.clientHeight; if (!w || !h) return;
    Scene.renderer.setSize(w, h, false); Scene.camera.aspect = w / h; Scene.camera.updateProjectionMatrix(); invalidate();
  }
  function renderNow() {
    Camera.stepFly(performance.now() + 1e6); Scene.controls.update(); moving = false; setPR(Scene.DPR); fitClip(); Scene.placeLights();
    Scene.renderer.shadowMap.needsUpdate = shadowOn; if (!shadowOn) clearShadow();
    Scene.renderer.render(Scene.scene, Scene.camera);
    AV.emit('drawn');
    if (Labels.refreshNow() && aoOn) Ao.compute();
    Scene.renderer.render(Scene.scene, Scene.camera); if (aoOn) Ao.composite(1);
  }
  // 转动时暂时不画在屏幕上不到 1–2 个像素的小结构（小淋巴结、细小分支等），停下后恢复
  var culled = [], tmpC = new THREE.Vector3();
  function cullSmall() {
    culled = [];
    var H = Scene.stage.clientHeight || 600, k = H / 2 / Math.tan(THREE.MathUtils.degToRad(Scene.camera.fov / 2)), lim = Render.smooth ? 2.2 : 1.3;
    for (var i = 0; i < Specimen.order.length; i++) {
      var p = Specimen.parts[Specimen.order[i]]; if (!p.g.visible || Specimen.order[i] === State.selected) continue;
      tmpC.copy(p.center).add(p.g.position);
      var d = tmpC.distanceTo(Scene.camera.position); if (d < 1) continue;
      if (p.r / d * k < lim) { p.g.visible = false; culled.push(p); }
    }
  }
  function uncull() { culled.forEach(function (p) { p.g.visible = p.state !== 'h'; }); culled = []; }
  Scene.controls.addEventListener('change', function () { invalidate(); });
  function onInput(e) {
    if (e.target.closest && e.target.closest('.search')) return;
    invalidate(3);
  }
  ['input', 'change', 'click', 'keydown', 'pointerup'].forEach(function (t) { document.addEventListener(t, onInput, true); });
  function setPR(pr) { if (Math.abs(pr - curPR) > 0.04) { curPR = pr; Scene.renderer.setPixelRatio(pr); resize(); Vis.visDirty = true; } }
  function fitClip() {
    var d = Scene.camera.position.distanceTo(Scene.controls.target);
    var n = Math.max(1, Math.min(40, d * 0.04)), f = d + 2400;
    if (Math.abs(Scene.camera.near - n) > 0.01 || Math.abs(Scene.camera.far - f) > 1) { Scene.camera.near = n; Scene.camera.far = f; Scene.camera.updateProjectionMatrix(); }
  }
  $('ao-on') && ($('ao-on').onclick = function () { setAO(!aoOn); });
  function setShadow(on) {
    shadowOn = on; Render.shadowSig = ''; shadowClear = false; Shaders.SHADOW_LIVE.value = on ? 1 : 0;
    if (!on) { clearShadow(); shadowClear = true; }
    $('shadow-on') && $('shadow-on').setAttribute('aria-pressed', String(on)); invalidate();
  }
  function setAO(on) { aoOn = on; $('ao-on') && $('ao-on').setAttribute('aria-pressed', String(on)); invalidate(); }
  $('shadow-on') && ($('shadow-on').onclick = function () { setShadow(!shadowOn); });
  // 流畅模式：像素密度 1、无投影和环境光遮蔽、噪声纹理简化、不加载高精度网格
  function setSmooth(on, save) {
    Render.smooth = on; $('smooth-on') && $('smooth-on').setAttribute('aria-pressed', String(on));
    if ($('soft-auto')) $('soft-auto').textContent = on ? '已打开流畅模式。' : '可以在“外观和标注”里打开流畅模式。';
    setShadow(!on); setAO(!on); Shaders.OCT.value = on ? 3 : 5; setPR(fullPR());
    if (on) Specimen.order.forEach(function (id) { var p = Specimen.parts[id]; if (p.useHi || p.useSub) { p.useHi = false; p.useSub = false; p.front.geometry = p.geoLo; if (p.back) p.back.geometry = p.geoLo; Batch.batchSync(p); } });
    if (save) { try { localStorage.setItem('smooth', on ? '1' : '0'); } catch (e) {} }
    invalidate();
  }
  $('smooth-on') && ($('smooth-on').onclick = function () { setSmooth(!Render.smooth, true); });
  var bgPref = null, bgMq = window.matchMedia ? matchMedia('(prefers-color-scheme: dark)') : null;
  try { bgPref = localStorage.getItem('bg-dark'); } catch (e) {}
  function setBg(on) { Scene.stage.classList.toggle('dark', on); $('bg-dark') && $('bg-dark').setAttribute('aria-pressed', String(on)); }
  function bgAuto(e) { if (bgPref === null) setBg(e.matches); }
  setBg(bgPref === null ? !!(bgMq && bgMq.matches) : bgPref === '1');
  $('bg-dark') && ($('bg-dark').onclick = function () { bgPref = Scene.stage.classList.contains('dark') ? '0' : '1'; setBg(bgPref === '1'); try { localStorage.setItem('bg-dark', bgPref); } catch (e) {} });
  if (bgMq && bgMq.addEventListener) bgMq.addEventListener('change', bgAuto); else if (bgMq && bgMq.addListener) bgMq.addListener(bgAuto);
  var stats = { frames: 0, renders: 0 }; Render.stats = stats;
  var stillProbe = 0, stillSlow = 0;
  var ACC = { on: false, n: 0, max: 16, slow: 0, cur: null, sum: null, jit: [], scene: new THREE.Scene(), cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad: null, add: null, show: null }; Render.ACC = ACC;
  (function () {
    function halton(i, b) { var f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }
    for (var i = 1; i <= 32; i++) ACC.jit.push([halton(i, 2) - 0.5, halton(i, 3) - 0.5, halton(i, 5) - 0.5, halton(i, 7) - 0.5]);
    var ok = Scene.renderer.capabilities.isWebGL2 && Scene.renderer.extensions.has('EXT_color_buffer_float');
    try { if (localStorage.getItem('acc') === '0') ok = false; } catch (e) {}
    if (!ok) return;
    var vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    ACC.add = new THREE.ShaderMaterial({ uniforms: { tMap: { value: null } }, vertexShader: vs, fragmentShader: 'uniform sampler2D tMap; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tMap, vUv); }',
      depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor });
    ACC.show = new THREE.ShaderMaterial({ uniforms: { tMap: { value: null }, uK: { value: 1 } }, vertexShader: vs, fragmentShader: 'uniform sampler2D tMap; uniform float uK; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tMap, vUv)*uK; }',
      depthTest: false, depthWrite: false, blending: THREE.NoBlending });
    ACC.quad = new THREE.Mesh(new THREE.PlaneBufferGeometry(2, 2), ACC.add); ACC.quad.frustumCulled = false; ACC.scene.add(ACC.quad);
    ACC.on = true;
  })();
  function accReady() {
    return ACC.on && ACC.n < ACC.max && !moving && !Camera.fly && !Render.smooth && needs <= 0 && !Vis.visDirty && !Vis.vis.pending && Vis.vis.ok && !Lod.hiBusy && !Lod.RF.busy && !AV.ask('busy') &&
      (!aoOn || Ao.state() !== 'wait');
  }
  function accStep(dt) {
    var W = Scene.renderer.domElement.width, H = Scene.renderer.domElement.height;
    if (!ACC.cur || ACC.cur.width !== W || ACC.cur.height !== H) {
      if (ACC.cur) { ACC.cur.dispose(); ACC.sum.dispose(); }
      ACC.cur = new THREE.WebGLRenderTarget(W, H); ACC.cur.texture.encoding = THREE.sRGBEncoding;
      ACC.sum = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
      ACC.n = 0;
    }
    if (ACC.n > 0 && dt > 80 && dt < 2000) {
      if (++ACC.slow >= 2) { ACC.slow = 0; ACC.max = Math.max(4, ACC.max >> 1); if (ACC.n >= ACC.max) { Scene.placeLights(); return; } }
    } else if (dt < 40) ACC.slow = 0;
    var i = ACC.n, j = ACC.jit[i % ACC.jit.length], aoUse = aoOn && Ao.state() === 'ready';
    if (aoUse) Ao.compute(i + 1);
    Scene.placeLights(j[2] * 0.05, j[3] * 0.05); if (shadowOn) Scene.renderer.shadowMap.needsUpdate = true;
    Scene.camera.setViewOffset(W, H, j[0], j[1], W, H);
    Scene.renderer.setRenderTarget(ACC.cur); Scene.renderer.render(Scene.scene, Scene.camera);
    if (aoUse) Ao.composite(1, 0.5);
    Scene.camera.clearViewOffset();
    var cs = Scene.renderer.clippingPlanes, ac = Scene.renderer.autoClear; Scene.renderer.clippingPlanes = [];
    ACC.quad.material = ACC.add; ACC.add.uniforms.tMap.value = ACC.cur.texture;
    Scene.renderer.setRenderTarget(ACC.sum); if (!i) Scene.renderer.clear(); Scene.renderer.autoClear = false; Scene.renderer.render(ACC.scene, ACC.cam);
    Scene.renderer.setRenderTarget(null); Scene.renderer.autoClear = true;
    if (i >= 3) { ACC.quad.material = ACC.show; ACC.show.uniforms.tMap.value = ACC.sum.texture; ACC.show.uniforms.uK.value = 1 / (i + 1); Scene.renderer.render(ACC.scene, ACC.cam); }
    Scene.renderer.autoClear = ac; Scene.renderer.clippingPlanes = cs;
    ACC.n = i + 1; Render.shadowSig = '';
    if (ACC.n >= ACC.max) Scene.placeLights();
  }
  var lost = false;
  Scene.renderer.domElement.addEventListener('webglcontextlost', function (e) { e.preventDefault(); lost = true; $('tip').style.display = 'none'; $('lost').hidden = false; });
  $('lost-reload').onclick = function () { location.reload(); };
  function frame(now) {
    if (lost) return;
    var dt = lastT ? now - lastT : 16; lastT = now;
    if (Vis.vis.pending && Vis.visPoll()) { var vj = Vis.vis.pending; Vis.vis.pending = null; Vis.visFinish(vj); Labels.chooseLabels(); Lod.lodPass(); needs = Math.max(needs, 1); }
    if (stillProbe && !moving) {
      // a full-quality frame that keeps the browser busy for more than ~90 ms makes the next drag feel sticky
      if (dt > 90 && dt < 2000) { if (++stillSlow >= 2 && stillScale > 0.62) { stillScale *= 0.85; stillSlow = 0; try { localStorage.setItem('still-scale', String(stillScale)); } catch (e) {} setPR(fullPR()); needs = Math.max(needs, 1); } }
      else if (dt < 40) stillSlow = Math.max(0, stillSlow - 1);
      stillProbe = 0;
    }
    var flying = !!Camera.fly;
    Camera.stepFly(now);
    AV.emit('frame', now);
    var changed = Scene.controls.update() || flying;
    stats.frames++;
    if (changed) {
      if (!moving) {
        // 开始转动：一次性切到转动用的分辨率，关掉阴影查找，噪声少算两层
        moving = true; Ao.drop(); aoFade = 0; gest = { n: 0, sum: 0, slow: 0 };
        cullSmall();
        Shaders.SHADOW_LIVE.value = 0; Shaders.OCT.value = Render.smooth ? 2 : 3;
        setPR(Math.max(0.6, motionPR()));
      } else if (dt < 200) {
        gest.n++; gest.sum += dt;
        // 转动中持续很卡时再降一档（只降一次，避免反复改画布尺寸）
        if (dt > 45) { if (++gest.slow === 5 && moveScale > 0.4) { moveScale *= 0.75; setPR(Math.max(0.6, motionPR())); } } else gest.slow = 0;
      }
      lastMove = now; needs = Math.max(needs, 1);
    } else if (moving && now - lastMove > 200) {
      moving = false;
      // 按这一次转动的平均帧时间，调整下一次转动用的分辨率
      if (gest && gest.n > 8) {
        var avg = gest.sum / gest.n;
        if (avg > 24) moveScale = Math.max(0.4, moveScale * 0.82); else if (avg < 13 && moveScale < 1) moveScale = Math.min(1, moveScale * 1.12);
        try { localStorage.setItem('move-scale', String(moveScale)); } catch (e) {}
      }
      Shaders.SHADOW_LIVE.value = shadowOn ? 1 : 0; Shaders.OCT.value = Render.smooth ? 3 : 5;
      uncull();
      setPR(fullPR()); needs = Math.max(needs, 1);
    }
    var rendered = false;
    if (needs > 0) {
      needs--; ACC.n = 0; Batch.batchBuild(Batch.BAT.first ? undefined : moving ? 4 : 16); fitClip(); Scene.placeLights();
      // 阴影图只在镜头停下、且画面内容变了时重算一次
      if (!moving && shadowOn) { var ss = Vis.sigNow(); if (ss !== Render.shadowSig) { Scene.renderer.shadowMap.needsUpdate = true; Render.shadowSig = ss; } shadowClear = false; }
      else if (!shadowClear) { clearShadow(); shadowClear = true; Render.shadowSig = ''; }
      Scene.renderer.render(Scene.scene, Scene.camera); rendered = true; stats.renders++;
      if (!moving && !Render.smooth) stillProbe = now;
      if (!moving && aoOn && Ao.state() === 'ready') { Ao.composite(aoFade < 1 ? aoFade : 1); }
      AV.emit('drawn');
      for (var dk in Batch.BAT.dirty) { needs = Math.max(needs, 1); break; }
    }
    if (rendered || Vis.visDirty) Labels.updateLabels();
    // 编号图刚更新（镜头停下），算一次环境光遮蔽并淡入
    if (!moving && Vis.visFresh) { Vis.visFresh = false; if (aoOn) { Ao.compute(); aoFade = 1; needs = Math.max(needs, 1); } }
    if (!rendered && accReady()) accStep(dt);
    AV.emit('frameend', now, (!moving && !Camera.fly) ? now - lastMove : 0);
  }

});
