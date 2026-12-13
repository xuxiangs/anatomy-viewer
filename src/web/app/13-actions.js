AV.module('actions', function (Actions) {
  // ---------- 所选结构的操作 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Specimen = AV.use('specimen'), Chunks = AV.use('chunks'), State = AV.use('state'), Camera = AV.use('camera'), Zoom = AV.use('zoom');
  Actions.isCtx = isCtx; Actions.facing = facing;
  $('act-iso').onclick = function () {
    if (!State.selected) return;
    State.inspect(State.selected, true); Zoom.focusOn(State.selected, true);
  };
  $('act-ghost').onclick = function () { if (!State.selected) return; State.setState(State.selected, Specimen.parts[State.selected].state === 'g' ? 's' : 'g'); State.renderSel(); };
  $('act-hide').onclick = function () { if (!State.selected) return; State.setState(State.selected, Specimen.parts[State.selected].state === 'h' ? 's' : 'h'); State.renderSel(); };
  function isCtx(id) { return !!(Specimen.parts[id] && Structures.CTX[Specimen.parts[id].group]); }
  function facing(id) {
    if (Specimen.PINS[id]) { var n = Specimen.PINS[id].n; return [n.x, n.y, n.z]; }
    var d = Specimen.parts[id].center.clone().sub(Chunks.FOCUS);
    if (d.length() < 8) d.set(0.2, 0.2, 1);
    if (Chunks.region !== 'thorax') { d.y *= 0.3; if (d.length() < 8) d.set(0.2, 0.2, 1); }
    return [d.x, d.y, d.z];
  }
  $('act-face').onclick = function () {
    if (!State.selected) return;
    if (Specimen.PINS[State.selected]) { Camera.flyTo(facing(State.selected), 260, Specimen.PINS[State.selected].p); return; }
    var p = Specimen.parts[State.selected];
    Camera.flyTo(facing(State.selected), Math.max(260, Math.min(2400, p.r * 4.2)), p.center.clone());
  };

});
