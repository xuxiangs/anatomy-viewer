AV.module('tree', function (Tree) {
  // ---------- 目录 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Specimen = AV.use('specimen'), State = AV.use('state');
  Tree.reveal = reveal; Tree.buildTree = buildTree;
  var tree = $('tree'), boxes = {}, waiting = null;
  tree.style.display = 'flex'; tree.style.flexDirection = 'column'; tree.style.gap = '12px';
  function setFold(box, fold) {
    box.classList.toggle('collapsed', fold);
    var b = box.querySelector('.fold'); if (b) b.setAttribute('aria-expanded', String(!fold));
  }
  function reveal(id) {
    var row = State.ROWS[id];
    waiting = row ? null : id;
    if (!row) return;
    row.parentNode.touched = true; setFold(row.parentNode, false);
    var side = row.closest('.side');
    if (!side || side.scrollHeight <= side.clientHeight + 1) return;
    var r = row.getBoundingClientRect(), b = side.getBoundingClientRect();
    if (r.top < b.top + 8) side.scrollTop += r.top - b.top - 8;
    else if (r.bottom > b.bottom - 8) side.scrollTop += r.bottom - b.bottom + 8;
  }
  function makeGroup(gr, next) {
    var box = document.createElement('div'); box.className = 'group';
    box.innerHTML = '<div class="group-head"><button type="button" class="fold" aria-expanded="true" aria-label="展开或收起' + gr.name + '">▾</button><span class="swatch" style="background:' + gr.color + '"></span><span class="name">' + gr.name + ' <span class="cnt"></span></span>' +
      '<span class="seg" role="group" aria-label="' + gr.name + '整组"><button type="button" data-g="' + gr.id + '" data-st="s">显</button><button type="button" data-g="' + gr.id + '" data-st="g">透</button><button type="button" data-g="' + gr.id + '" data-st="h">隐</button></span></div>';
    tree.insertBefore(box, next);
    boxes[gr.id] = box;
    return box;
  }
  function buildTree() {
    var by = {}, next = null;
    Specimen.order.forEach(function (id) {
      if (State.ROWS[id]) return;
      var g = Specimen.parts[id].group; (by[g] || (by[g] = [])).push(id);
    });
    Structures.GROUPS.slice().reverse().forEach(function (gr) {
      var ids = by[gr.id], box = boxes[gr.id];
      if (!ids && !box) return;
      if (!box) box = makeGroup(gr, next);
      next = box;
      if (!ids) return;
      var first = box.children.length, html = [];
      ids.forEach(function (id) {
        html.push('<div class="item" data-id="' + id + '"><button type="button" class="pick"><span class="swatch" style="background:' + Specimen.hex(Specimen.parts[id].base) + '"></span><span>' + Specimen.meta(id).zh + (Specimen.SCHEM[id] && gr.id !== 'cond' ? '（示意）' : '') + '</span></button><button type="button" class="vis"></button></div>');
      });
      box.insertAdjacentHTML('beforeend', html.join(''));
      var count = box.children.length - 1;
      box.querySelector('.cnt').textContent = count;
      if (!box.touched) setFold(box, count > 12);
      ids.forEach(function (id, i) { State.ROWS[id] = box.children[first + i]; State.paintRow(id); });
    });
    if (waiting && waiting === State.selected) reveal(waiting);
    else waiting = null;
  }
  tree.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.classList.contains('fold')) { var box = b.closest('.group'); box.touched = true; setFold(box, !box.classList.contains('collapsed')); return; }
    if (b.dataset.g) { Specimen.order.forEach(function (id) { if (Specimen.parts[id].group === b.dataset.g) State.setState(id, b.dataset.st); }); State.renderSel(); return; }
    var id = b.closest('.item').dataset.id;
    if (b.classList.contains('vis')) { State.setState(id, { s: 'g', g: 'h', h: 's' }[Specimen.parts[id].state]); State.renderSel(); }
    else { if (AV.ask('quiz')) return; if (Specimen.parts[id].state === 'h') State.setState(id, 's'); State.select(id); }
  });
  $('all-solid').onclick = function () { State.setAll('s'); State.renderSel(); };
  $('all-ghost').onclick = function () { State.setAll('g'); State.renderSel(); };

});
