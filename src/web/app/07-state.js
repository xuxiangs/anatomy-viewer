AV.module('state', function (State) {
  // ---------- 状态 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Specimen = AV.use('specimen'), Tree = AV.use('tree'), Clip = AV.use('clip'), Batch = AV.use('batch');
  State.paint = paint; State.paintRow = paintRow; State.setState = setState; State.setAll = setAll; State.select = select;
  State.renderSel = renderSel; State.inspect = inspect;
  State.selected = null; State.inspecting = false;
  State.stateVer = 0;
  AV.on('content', function () { State.stateVer++; });
  function paint(id) {
    State.stateVer++;
    var p = Specimen.parts[id], m = p.front.material, st = p.state, sel = State.selected === id;
    p.g.visible = st !== 'h';
    var ghost = st === 'g', veil = st === 's' && (p.group === 'space' || id === 'x_peritoneum' || id === 'x_arachnoid_mater');
    if (m.transparent !== (ghost || veil)) { m.transparent = ghost || veil; m.needsUpdate = true; }
    m.opacity = ghost ? (sel ? 0.5 : 0.13) : veil ? (sel ? 0.6 : 0.4) : 1; m.depthWrite = !(ghost || veil);
    p.front.renderOrder = ghost || veil ? 2 : 0; p.front.castShadow = st === 's' && !veil;
    if (p.back) p.back.visible = !ghost && (Clip.clip.on || p.open);
    var hl = !sel && st === 's' && State.HL[p.group || ''] ;
    var tr = !sel && st === 's' && AV.ask('glow', id);
    m.emissive.setHex(sel ? 0xa86a00 : hl ? 0x3d9a12 : tr ? 0x1d63b8 : 0x000000); m.emissiveIntensity = sel ? 0.75 : hl ? 0.9 : tr ? 0.55 : 1;
    m.userData.gh.value = ghost && !sel ? 1 : 0;
    Batch.batchSync(p);
    AV.redraw();
    paintRow(id);
  }
  State.ROWS = {}; State.HL = {};
  function paintRow(id) {
    var p = Specimen.parts[id], st = p.state, sel = State.selected === id, row = State.ROWS[id];
    if (row && (row.st !== st || row.sel !== sel)) {
      row.st = st; row.sel = sel;
      row.dataset.state = st;
      var v = row.querySelector('.vis');
      v.textContent = st === 's' ? '●' : st === 'g' ? '◐' : '○';
      v.setAttribute('aria-label', Specimen.meta(id).zh + '：' + (st === 's' ? '显示中，点按改为透明' : st === 'g' ? '透明，点按改为移除' : '已移除，点按改为显示'));
      row.querySelector('.pick').setAttribute('aria-current', sel ? 'true' : 'false');
    }
  }
  function setState(id, st) {
    if (Specimen.parts[id].state === st) return;
    Specimen.parts[id].state = st; paint(id);
  }
  function setAll(st) { Specimen.order.forEach(function (id) { setState(id, st); }); }
  function inspect(id, alone) {
    var pin = Specimen.PINS[id], target = pin ? pin.host : id;
    if (!pin && !Specimen.parts[id]) return;
    AV.emit('endquiz');
    AV.emit('endtrace', true);
    AV.emit('inspect', id);
    State.inspecting = true;
    Clip.clip.on = false; Clip.applyClip(); Clip.applyExplode(0);
    if (target && Specimen.parts[target]) {
      Specimen.order.forEach(function (k) {
        if (k === target) setState(k, 's');
        else if (alone) setState(k, 'h');
        else if (Specimen.parts[k].state === 's') setState(k, 'g');
      });
    }
    select(id, true);
  }
  function select(id, reveal) {
    AV.emit('pick', id);
    var prev = State.selected; State.selected = id;
    if (prev && Specimen.parts[prev]) paint(prev);
    if (id && prev !== id && Specimen.parts[id]) paint(id);
    if (Specimen.PINS[id] || Specimen.PINS[prev]) { AV.emit('content'); AV.redraw(); }
    if (id && reveal && Specimen.parts[id]) Tree.reveal(id);
    renderSel();
    if (!AV.ask('quiz')) $('info').scrollTop = 0;
  }
  $('sel-clear').onclick = function () { select(null); };
  function renderSel() {
    var quizzing = AV.ask('quiz'), hasSel = !!State.selected && quizzing !== 'open';
    $('info').classList.toggle('has-selection', hasSel && !quizzing);
    $('sel-clear').hidden = !hasSel || !!quizzing;
    $('sel-actions').hidden = !hasSel;
    if (!hasSel) {
      $('sel-name').textContent = quizzing ? '自测进行中' : '还没有选中结构';
      $('sel-en').textContent = ''; $('sel-chips').innerHTML = '';
      $('sel-desc').textContent = quizzing ? '答题后这里会显示该结构的说明。' : '点选标本上的结构或名称，也可以在目录里选择。';
      return;
    }
    if (Specimen.PINS[State.selected]) {
      var q = Specimen.PINS[State.selected], mq = Specimen.meta(State.selected);
      $('sel-name').textContent = mq.zh; $('sel-en').textContent = mq.en;
      $('sel-chips').innerHTML = '<span class="chip">' + (q.src === 'data' ? '标注点：来自标本数据' : '标注点：按周围结构推算（示意）') + '</span>';
      $('sel-desc').textContent = mq.d;
      $('act-iso').hidden = true; $('act-ghost').hidden = true; $('act-hide').hidden = true; $('act-trace').hidden = true;
      AV.emit('selected', State.selected);
      return;
    }
    $('act-iso').hidden = false; $('act-ghost').hidden = false; $('act-hide').hidden = false;
    var p = Specimen.parts[State.selected], m = Specimen.meta(State.selected), gr = Structures.GROUPS.filter(function (g) { return g.id === p.group; })[0];
    $('sel-name').textContent = m.zh; $('sel-en').textContent = m.en;
    var dims = [p.size.x, p.size.y, p.size.z].map(function (v) { return Math.round(v); });
    $('sel-chips').innerHTML = '<span class="chip"><span class="swatch" style="background:' + Specimen.hex(p.base) + '"></span>' + gr.name + '</span>' + (Specimen.SCHEM[State.selected] ? '<span class="chip">按周围结构推算的示意结构，不是标本数据</span>' : '') +
      '<span class="chip">模型外形 ' + dims[0] + ' × ' + dims[1] + ' × ' + dims[2] + ' mm（左右 × 上下 × 前后）</span>';
    $('sel-desc').textContent = m.d;
    $('act-ghost').textContent = p.state === 'g' ? '恢复不透明' : '设为透明';
    $('act-hide').textContent = p.state === 'h' ? '放回' : '移除';
    AV.emit('selected', State.selected);
  }

});
