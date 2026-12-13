AV.module('pick', function (Pick) {
  // ---------- 点选 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), State = AV.use('state'), Clip = AV.use('clip'), Vis = AV.use('vis');
  Pick.cast = cast; Pick.pick = pick;
  var ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), down = null, tip = $('tip'); Pick.ray = ray; Pick.ndc = ndc;
  function cast(ev) {
    var r = Scene.renderer.domElement.getBoundingClientRect();
    ndc.set((ev.clientX - r.left) / r.width * 2 - 1, -(ev.clientY - r.top) / r.height * 2 + 1);
    ray.setFromCamera(ndc, Scene.camera);
    var hits = ray.intersectObjects(Specimen.fronts.filter(function (f) { return Specimen.parts[f.userData.id].state !== 'h'; }), false);
    return hits.filter(function (h) { return !Clip.clip.on || Scene.clipPlane.distanceToPoint(h.point) >= 0; });
  }
  function pick(ev) {
    if (Vis.vis.ok && !Vis.visDirty && Vis.visSig === Vis.sigNow()) {
      var rr = Scene.renderer.domElement.getBoundingClientRect(), hit = Vis.idAt(ev.clientX - rr.left, ev.clientY - rr.top);
      if (hit) return hit;
    }
    var hits = cast(ev), ghost = null;
    for (var i = 0; i < hits.length; i++) {
      var id = hits[i].object.userData.id;
      if (Specimen.parts[id].state === 's') return id;
      if (!ghost) ghost = id;
    }
    return ghost;
  }
  Scene.renderer.domElement.addEventListener('pointerdown', function (e) { down = { x: e.clientX, y: e.clientY }; });
  Scene.renderer.domElement.addEventListener('pointerup', function (e) {
    if (!down) return; var moved = Math.abs(e.clientX - down.x) + Math.abs(e.clientY - down.y); down = null;
    if (moved > 6) return;
    if (AV.ask('click', e)) return;
    State.select(pick(e), true);
  });
  var hoverTimer = 0, lastEv = null;
  function hover() {
    hoverTimer = 0; var e = lastEv; if (!e) return;
    var id = pick(e), r = Scene.stage.getBoundingClientRect();
    if (!id) { tip.style.display = 'none'; Scene.renderer.domElement.style.cursor = 'grab'; return; }
    tip.textContent = Specimen.meta(id).zh; tip.style.display = 'block';
    var tx = e.clientX - r.left, ty = e.clientY - r.top, tw = tip.offsetWidth, th = tip.offsetHeight;
    tip.style.left = (tx + 12 + tw > r.width - 4 ? Math.max(0, tx - tw - 24) : tx) + 'px';
    tip.style.top = (ty + 12 + th > r.height - 4 ? Math.max(0, ty - th - 24) : ty) + 'px';
    Scene.renderer.domElement.style.cursor = 'pointer';
  }
  Scene.renderer.domElement.addEventListener('pointermove', function (e) {
    if (e.pointerType !== 'mouse' || e.buttons || AV.ask('pointer')) { tip.style.display = 'none'; return; }
    lastEv = { clientX: e.clientX, clientY: e.clientY };
    if (hoverTimer) clearTimeout(hoverTimer);
    hoverTimer = setTimeout(hover, 90);
  });
  Scene.renderer.domElement.addEventListener('pointerleave', function () { if (hoverTimer) clearTimeout(hoverTimer); hoverTimer = 0; lastEv = null; tip.style.display = 'none'; });

});
