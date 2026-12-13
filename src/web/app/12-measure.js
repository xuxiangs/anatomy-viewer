AV.module('measure', function () {
  // ---------- 测距 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Clip = AV.use('clip'), Pick = AV.use('pick');
  var measure = { on: false, pts: [], dots: [], line: null }, mlabel = $('mlabel');
  var dotGeo = new THREE.SphereGeometry(1.3, 12, 8), dotMat = new THREE.MeshBasicMaterial({ color: 0xffb000, depthTest: false });
  function clearMeasure() {
    measure.dots.forEach(function (d) { Scene.scene.remove(d); }); measure.dots = []; measure.pts = [];
    if (measure.line) { Scene.scene.remove(measure.line); measure.line.geometry.dispose(); measure.line = null; }
    mlabel.style.display = 'none';
    $('measure-out').textContent = measure.on ? (Clip.clip.on ? '在切面上点两个点' : '在结构表面点两个点') : '';
  }
  function measurePoint(ev) {
    var pt = null;
    if (Clip.clip.on) {
      var r = Scene.renderer.domElement.getBoundingClientRect();
      Pick.ndc.set((ev.clientX - r.left) / r.width * 2 - 1, -(ev.clientY - r.top) / r.height * 2 + 1);
      Pick.ray.setFromCamera(Pick.ndc, Scene.camera);
      pt = Pick.ray.ray.intersectPlane(Scene.clipPlane, new THREE.Vector3());
    } else {
      var hits = Pick.cast(ev); if (hits.length) pt = hits[0].point.clone();
    }
    if (!pt) return;
    if (measure.pts.length === 2) clearMeasure();
    measure.pts.push(pt);
    var d = new THREE.Mesh(dotGeo, dotMat); d.position.copy(pt); d.renderOrder = 10; Scene.scene.add(d); measure.dots.push(d);
    if (measure.pts.length === 2) {
      var g = new THREE.BufferGeometry().setFromPoints(measure.pts);
      measure.line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: 0xffb000, depthTest: false })); measure.line.renderOrder = 10; Scene.scene.add(measure.line);
      var mm = measure.pts[0].distanceTo(measure.pts[1]).toFixed(1);
      mlabel.textContent = mm + ' mm'; $('measure-out').textContent = '模型上两点相距 ' + mm + ' mm';
    } else { $('measure-out').textContent = '再点第二个点'; }
  }
  function placeLabel() {
    if (measure.pts.length !== 2) return;
    var mid = measure.pts[0].clone().add(measure.pts[1]).multiplyScalar(0.5).project(Scene.camera);
    mlabel.style.display = 'block';
    mlabel.style.left = ((mid.x + 1) / 2 * Scene.stage.clientWidth) + 'px'; mlabel.style.top = ((1 - mid.y) / 2 * Scene.stage.clientHeight) + 'px';
  }
  $('measure').onclick = function () {
    measure.on = !measure.on; $('measure').setAttribute('aria-pressed', String(measure.on));
    clearMeasure(); Scene.renderer.domElement.style.cursor = measure.on ? 'crosshair' : 'grab'; $('tip').style.display = 'none';
  };

  AV.on('drawn', placeLabel);
  AV.on('step', clearMeasure);
  AV.on('clipedit', clearMeasure);
  AV.on('click', function (e) { if (!measure.on) return false; measurePoint(e); return true; });
  AV.on('pointer', function () { return measure.on; });
  AV.on('escape', function () { if (!measure.on) return false; $('measure').onclick(); return true; });
  function stopMeasure() { if (measure.on) $('measure').onclick(); }
  AV.on('quizstart', stopMeasure);
  AV.on('inspect', stopMeasure);
});
