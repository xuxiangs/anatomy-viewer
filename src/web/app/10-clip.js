AV.module('clip', function (Clip) {
  // ---------- 切面与分解 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), Chunks = AV.use('chunks');
  Clip.clipFrame = clipFrame; Clip.clipRegion = clipRegion; Clip.applyClip = applyClip; Clip.applyExplode = applyExplode;
  var AXES = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] };
  var clip = { on: false, axis: 'short', pos: 0, flip: false }; Clip.clip = clip;
  function clipFrame(axis) {
    if (axis === 'short') {
      var c = new THREE.Vector3().fromArray(Specimen.man.lvc || [0, 0, 0]);
      return { n: Specimen.AXIS.clone(), c: c.dot(Specimen.AXIS), r: (Specimen.man.lvr || 55) * 1.15 };
    }
    var n = new THREE.Vector3().fromArray(AXES[axis]), lo = Infinity, hi = -Infinity;
    Specimen.order.forEach(function (id) {
      var p = Specimen.parts[id]; if (p.state === 'h') return;
      var bb = p.front.geometry.boundingBox;
      var a = bb.min.dot(n), b = bb.max.dot(n);
      lo = Math.min(lo, a, b); hi = Math.max(hi, a, b);
    });
    if (!isFinite(lo)) { lo = -60; hi = 60; }
    return { n: n, c: (lo + hi) / 2, r: Math.max(20, (hi - lo) / 2) };
  }
  function clipRegion() {
    var th = Chunks.region === 'thorax', o = $('clip-axis').querySelector('option[value="short"]');
    o.hidden = !th; o.disabled = !th;
    if (!th && clip.axis === 'short') clip.axis = 'y';
  }
  var clipWas = null;
  function applyClip() {
    $('clip-on').setAttribute('aria-pressed', String(clip.on));
    $('clip-flip').setAttribute('aria-pressed', String(clip.flip));
    $('clip-axis').value = clip.axis; $('clip-pos').value = clip.pos;
    if (clip.on !== clipWas) {
      clipWas = clip.on;
      Specimen.order.forEach(function (id) { var p = Specimen.parts[id]; if (p.back) p.back.visible = p.state === 's' && (clip.on || p.open); });
      AV.emit('rebatch');
    }
    AV.redraw();
    if (!clip.on) { Scene.renderer.clippingPlanes = []; AV.emit('clip'); return; }
    var f = clipFrame(clip.axis), d = f.c + clip.pos * f.r;
    if (clip.flip) Scene.clipPlane.set(f.n.clone().negate(), d); else Scene.clipPlane.set(f.n, -d);
    Scene.renderer.clippingPlanes = [Scene.clipPlane];
    AV.emit('clip');
  }
  $('clip-on').onclick = function () { clip.on = !clip.on; AV.emit('clipedit'); applyClip(); };
  $('clip-flip').onclick = function () { clip.flip = !clip.flip; AV.emit('clipedit'); applyClip(); };
  $('clip-axis').onchange = function (e) { clip.axis = e.target.value; clip.on = true; AV.emit('clipedit'); applyClip(); };
  $('clip-pos').oninput = function (e) { clip.pos = Number(e.target.value); clip.on = true; AV.emit('clipedit'); applyClip(); };
  var explodeK = 0;
  function applyExplode(k) {
    $('explode').value = k;
    if (!k && !explodeK) return;
    explodeK = k;
    Specimen.order.forEach(function (id) { var p = Specimen.parts[id]; p.g.position.copy(p.center).sub(Chunks.FOCUS).multiplyScalar(k * 1.1); });
    AV.emit('rebatch'); AV.redraw();
  }
  $('explode').oninput = function (e) { AV.emit('clipedit'); applyExplode(Number(e.target.value)); };

});
