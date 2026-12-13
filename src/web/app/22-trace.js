AV.module('trace', function () {
  // ---------- 追溯来源：动脉追到心，静脉沿回流途径到心，神经追到脊髓节段或脑干 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Scene = AV.use('scene'), Specimen = AV.use('specimen'), Chunks = AV.use('chunks'), State = AV.use('state'), Camera = AV.use('camera');
  var trace = null;
  function traceKind(id) {
    var g = Specimen.parts[id] ? Specimen.parts[id].sub : '';
    if (/^(vein|cava|pvein|pv2|cvein)/.test(g)) return 'V';
    if (/^(nerve|cond)/.test(g)) return 'N';
    return 'A';
  }
  function traceLevels(k) {
    var lv = [[k]], seen = {}; seen[k] = 1;
    for (var n = 0; n < 40; n++) {
      var nx = [];
      lv[lv.length - 1].forEach(function (x) { ((Structures.META[x] || {}).tp || []).forEach(function (p) { if (!seen[p]) { seen[p] = 1; nx.push(p); } }); });
      if (!nx.length) break;
      lv.push(nx);
    }
    return lv;
  }
  function traceName(k) {
    var m = Structures.META[k] || {}, z = (m.zh || k).replace(/（[左右]）$/, '');
    return z;
  }
  function traceRender(lv, kind) {
    var box = $('trace-out'), arrow = kind === 'V' ? '→' : '←', html = [], roots = [], notes = [];
    lv.forEach(function (level, i) {
      var names = [], seenN = {};
      level.forEach(function (k) {
        var nm = traceName(k); if (seenN[nm]) return; seenN[nm] = 1;
        var seg = Structures.META[k].ts ? '<span class="seg">（' + Structures.META[k].ts + '）</span>' : '';
        names.push((i === 0 ? '<b>' + esc(nm) + '</b>' : esc(nm)) + seg);
        if (Structures.META[k].tr && roots.indexOf(Structures.META[k].tr) < 0) roots.push(Structures.META[k].tr);
        if (Structures.META[k].tn && notes.length < 8) notes.push(esc(nm) + '：' + esc(Structures.META[k].tn));
      });
      html.push(names.join(' + '));
    });
    var chain = html.join(' <span class="arrow">' + arrow + '</span> ');
    if (roots.length) chain += ' <span class="arrow">' + arrow + '</span> ' + roots.map(esc).join('；');
    var head = kind === 'V' ? '回流途径' : kind === 'N' ? '神经来源（括号内为脊髓节段）' : '血液来源';
    box.innerHTML = '<span class="lvl">' + head + '：</span>' + chain + notes.map(function (t) { return '<span class="tn">' + t + '</span>'; }).join('') +
      '<button type="button" class="btn" id="trace-end">退出追溯</button>';
    box.hidden = false;
  }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function startTrace(k) {
    var kind = traceKind(k), lv = traceLevels(k), ids = [].concat.apply([], lv), set = {};
    ids.forEach(function (x) { set[x] = 1; });
    var chs = {}; ids.forEach(function (x) { if (Structures.META[x] && Structures.META[x].c) chs[Structures.META[x].c] = 1; });
    Chunks.whenReady(Object.keys(chs)).then(function (ok) {
      if (!ok) return;
      var saved = {}; Specimen.order.forEach(function (id) { saved[id] = Specimen.parts[id].state; });
      trace = { root: k, ids: ids.filter(function (x) { return Specimen.parts[x]; }), set: set, saved: saved, kind: kind };
      Specimen.order.forEach(function (id) { var p = Specimen.parts[id]; p.state = set[id] ? 's' : (/^bone/.test(p.group) || p.group === 'chest' || p.group === 'teeth') ? 'g' : 'h'; });
      Specimen.order.forEach(State.paint); AV.emit('content');
      traceRender(lv, kind); State.renderSel();
      var bb = new THREE.Box3();
      trace.ids.forEach(function (x) { var p = Specimen.parts[x]; bb.expandByPoint(p.center.clone().sub(p.size.clone().multiplyScalar(0.5))); bb.expandByPoint(p.center.clone().add(p.size.clone().multiplyScalar(0.5))); });
      var c = bb.getCenter(new THREE.Vector3()), r = Math.max(30, bb.getSize(new THREE.Vector3()).length() / 2);
      var d = Math.min(Scene.controls.maxDistance, Math.max(Scene.controls.minDistance + 4, r / Math.sin(THREE.MathUtils.degToRad(Scene.camera.fov / 2)) * 0.9));
      Camera.flyTo(Scene.camera.position.clone().sub(Scene.controls.target).toArray(), d, c);
    });
  }
  function endTrace(keep) {
    if (!trace) return;
    var sv = trace.saved; trace = null; $('trace-out').hidden = true;
    if (!keep) Specimen.order.forEach(function (id) { if (sv[id]) Specimen.parts[id].state = sv[id]; });
    Specimen.order.forEach(State.paint); AV.emit('content'); State.renderSel();
  }
  $('act-trace').onclick = function () { if (!State.selected) return; if (trace && trace.root === State.selected) endTrace(); else { if (trace) endTrace(true); startTrace(State.selected); } };
  $('trace-out').addEventListener('click', function (e) { if (e.target.id === 'trace-end') endTrace(); });

  AV.on('glow', function (id) { return !!(trace && trace.set[id]); });
  AV.on('labels', function () { return trace ? trace.ids : null; });
  AV.on('escape', function () { if (!trace) return false; endTrace(); return true; });
  AV.on('endtrace', function (keep) { if (trace) endTrace(keep); });
  AV.on('quizstart', function () { if (trace) endTrace(); });
  AV.on('selected', function (id) {
    var mt = Structures.META[id] || {};
    $('act-trace').hidden = !(mt.tp || mt.tr) && !(trace && trace.root === id);
    $('act-trace').textContent = trace && trace.root === id ? '退出追溯' : traceKind(id) === 'V' ? '回流途径' : '追溯来源';
  });
  AV.on('loose', function (p) { return !!(trace && trace.set[p.id]); });
  AV.on('leave', function () { if (trace) { trace = null; $('trace-out').hidden = true; } });
});
