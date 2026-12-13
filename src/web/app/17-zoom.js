AV.module('zoom', function (Zoom) {
  // ---------- 缩放 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), State = AV.use('state'), Camera = AV.use('camera'), Pick = AV.use('pick'), Vis = AV.use('vis'), Labels = AV.use('labels'), Search = AV.use('search');
  Zoom.zoomBy = zoomBy; Zoom.focusOn = focusOn;
  function zoomBy(f) {
    var off = Scene.camera.position.clone().sub(Scene.controls.target), d = off.length();
    var to = Math.max(Scene.controls.minDistance, Math.min(Scene.controls.maxDistance, d * f));
    Camera.flyTo(off.toArray(), to, Scene.controls.target.clone());
  }
  $('zin').onclick = function () { Labels.hideHint(); zoomBy(0.62); };
  $('zout').onclick = function () { Labels.hideHint(); zoomBy(1.6); };
  document.addEventListener('keydown', function (e) {
    var t = e.target && e.target.tagName; if (t === 'INPUT' || t === 'SELECT' || t === 'TEXTAREA' || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === '+' || e.key === '=') { zoomBy(0.62); e.preventDefault(); }
    else if (e.key === '-' || e.key === '_') { zoomBy(1.6); e.preventDefault(); }
    else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      var b = $(e.key === 'ArrowRight' ? 'next' : 'prev');
      if (!AV.ask('quiz') && !b.disabled) { b.click(); e.preventDefault(); }
    }
    else if (e.key === '/') { Search.focusSearch(); e.preventDefault(); }
    else if (e.key === 'f' || e.key === 'F') { if (State.selected && AV.ask('quiz') !== 'open') focusOn(State.selected); }
    else if (e.key === 'Escape') {
      if (!AV.ask('escape') && State.selected && !AV.ask('quiz')) State.select(null);
    }
  });
  // 放大到某个结构：按它的大小定距离
  function fitDistance(size, camera, aspect) {
    aspect = aspect || camera.aspect;
    var right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
    var up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion);
    var back = new THREE.Vector3(0, 0, 1).applyQuaternion(camera.quaternion);
    var slope = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), d = 0;
    var v = new THREE.Vector3();
    for (var i = 0; i < 8; i++) {
      v.set(size.x * (i & 1 ? 0.5 : -0.5), size.y * (i & 2 ? 0.5 : -0.5), size.z * (i & 4 ? 0.5 : -0.5));
      var span = Math.max(Math.abs(v.dot(right)) / aspect, Math.abs(v.dot(up)));
      d = Math.max(d, v.dot(back) + 1.15 * span / slope);
    }
    return d;
  }
  function focusOn(k, fit) {
    if (Specimen.PINS[k]) {
      var pin = Specimen.PINS[k], dir = fit && pin.n.lengthSq() ? pin.n : Scene.camera.position.clone().sub(Scene.controls.target);
      Camera.flyTo(dir.toArray(), 110, pin.p.clone()); return;
    }
    var p = Specimen.parts[k]; if (!p) return;
    if (p.state === 'h') { State.setState(k, 's'); State.renderSel(); }
    var c = p.center.clone().add(p.g.position), r = Math.max(10, Math.max(p.size.x, p.size.y, p.size.z) / 2);
    var a = !fit && r > 60 && Vis.partAnchor(k);
    if (a) c = a.clone();
    var d = fit ? fitDistance(p.size, Scene.camera, Scene.stage.clientWidth / Scene.stage.clientHeight) : r / Math.sin(THREE.MathUtils.degToRad(Scene.camera.fov / 2)) * (r > 60 ? 0.7 : 1.15);
    d = Math.min(Scene.controls.maxDistance, Math.max(Scene.controls.minDistance + 4, d));
    Camera.flyTo(Scene.camera.position.clone().sub(Scene.controls.target).toArray(), d, c);
  }
  $('act-zoom').onclick = function () { if (State.selected) focusOn(State.selected); };
  Scene.renderer.domElement.addEventListener('dblclick', function (ev) {
    if (AV.ask('pointer')) return;
    var id = Pick.pick(ev);
    if (id) { State.select(id); focusOn(id); }
  });

});
