AV.module('camera', function (Camera) {
  // ---------- 相机 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen');
  Camera.flyTo = flyTo; Camera.stepFly = stepFly;
  Camera.fly = null; var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  Camera.updateZoomRead = updateZoomRead;
  var zreadLast = '';
  function updateZoomRead() {
    var d = Scene.camera.position.distanceTo(Scene.controls.target);
    var wmm = 2 * d * Math.tan(THREE.MathUtils.degToRad(Scene.camera.fov / 2)) * Scene.camera.aspect;
    var t = wmm >= 100 ? '视野宽约 ' + Math.round(wmm / 10) + ' cm' : '视野宽约 ' + Math.round(wmm) + ' mm';
    if (t !== zreadLast) { zreadLast = t; $('zread').textContent = t; }
  }
  function flyTo(dir, dist, target) {
    var d = new THREE.Vector3(dir[0], dir[1], dir[2]).normalize();
    var from = Scene.camera.position.clone().sub(Scene.controls.target);
    var f0 = from.clone().normalize(), ax = new THREE.Vector3().crossVectors(f0, d);
    if (ax.lengthSq() < 1e-8) { ax.crossVectors(f0, Math.abs(f0.y) < 0.9 ? Specimen.UP : new THREE.Vector3(1, 0, 0)); }
    Camera.fly = { t0: performance.now(), dur: reduce ? 1 : 650, fromDir: f0, toDir: d, axis: ax.normalize(), ang: Math.acos(Math.max(-1, Math.min(1, f0.dot(d)))),
      fromDist: from.length(), toDist: dist || from.length(), fromT: Scene.controls.target.clone(), toT: (target || Scene.TARGET).clone() };
  }
  function stepFly(now) {
    if (!Camera.fly) return;
    var k = Math.min(1, (now - Camera.fly.t0) / Camera.fly.dur), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    var dir = k >= 1 ? Camera.fly.toDir.clone() : Camera.fly.fromDir.clone().applyAxisAngle(Camera.fly.axis, Camera.fly.ang * e);
    Scene.controls.target.lerpVectors(Camera.fly.fromT, Camera.fly.toT, e);
    Scene.camera.position.copy(Scene.controls.target).addScaledVector(dir, Camera.fly.fromDist + (Camera.fly.toDist - Camera.fly.fromDist) * e);
    if (k >= 1) Camera.fly = null;
  }
  Scene.renderer.domElement.addEventListener('pointerdown', function () { Camera.fly = null; });
  Array.prototype.forEach.call(document.querySelectorAll('[data-view]'), function (b) {
    b.onclick = function () { flyTo(b.dataset.view.split(',').map(Number), Scene.camera.position.distanceTo(Scene.controls.target), Scene.controls.target.clone()); };
  });

});
