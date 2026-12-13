AV.module('steps', function (Steps) {
  // ---------- 解剖步骤 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), Chunks = AV.use('chunks'), State = AV.use('state'), Camera = AV.use('camera'), Clip = AV.use('clip');
  Steps.goStep = goStep; Steps.fromHash = fromHash;
  Steps.steps = []; Steps.stepIndex = 0;
  var dots = $('step-dots'), clipEdited = false;
  AV.on('clipedit', function () { clipEdited = true; });
  function relatedSteps(id) {
    var hits = [];
    Steps.steps.forEach(function (s, i) { if (s.labels && s.labels.indexOf(id) >= 0) hits.push(i); });
    return hits;
  }
  var related = $('sel-related');
  AV.on('selected', function (id) {
    var hits = relatedSteps(id);
    related.hidden = !hits.length || !!AV.ask('quiz');
    if (related.hidden) return;
    related.textContent = '';
    function option(value, label) {
      var opt = document.createElement('option'); opt.value = value; opt.textContent = label; related.appendChild(opt);
    }
    option('', '查看相关步骤（' + hits.length + '）');
    hits.forEach(function (gi) {
      var s = Steps.steps[gi], n = Chunks.regionSteps(s.region).indexOf(gi) + 1;
      option(gi, Chunks.RNAME[s.region] + ' · 第 ' + n + ' 步　' + s.title);
    });
  });
  related.onchange = function () {
    if (related.value === '' || !State.selected) return;
    var id = State.selected;
    goStep(Number(related.value));
    State.select(id, true);
  };
  AV.on('inspect', function (id) {
    var pin = Specimen.PINS[id]; if (!pin || pin.host) return;
    var context = Steps.steps[relatedSteps(id)[0]], chunk = Specimen.meta(id).c;
    Specimen.order.forEach(function (k) {
      var p = Specimen.parts[k];
      if (p.ck === chunk) State.setState(k, context ? Chunks.stateFor(context, p) : 'g');
      else if (p.state === 's') State.setState(k, 'g');
    });
  });
  function buildDots() {
    dots.innerHTML = '';
    Chunks.regionSteps(Chunks.region).forEach(function (gi, i) {
      var s = Steps.steps[gi], li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.textContent = i + 1; b.dataset.gi = gi; b.title = s.title; b.setAttribute('aria-label', '第 ' + (i + 1) + ' 步：' + s.title);
      b.onclick = function () { goStep(gi); };
      li.appendChild(b); dots.appendChild(li);
    });
  }
  function applyStepClip(s) {
    Clip.clip.on = !!s.clip;
    if (s.clip) {
      Clip.clip.axis = s.clip.axis; Clip.clip.flip = !!s.clip.flip; Clip.clip.pos = s.clip.pos || 0;
      if (s.clip.at !== undefined) { var cf = Clip.clipFrame(Clip.clip.axis); Clip.clip.pos = Math.max(-1, Math.min(1, (s.clip.at - cf.c) / cf.r)); }
    }
    Clip.applyClip();
  }
  function goStep(i, quiet) {
    AV.emit('endquiz');
    Steps.stepIndex = Math.max(0, Math.min(Steps.steps.length - 1, i));
    var s = Steps.steps[Steps.stepIndex];
    if (s.region !== Chunks.region) {
      Chunks.region = s.region; buildDots(); Clip.clipRegion();
      $('region-pick').value = Chunks.region;
      var rg = Chunks.REGIONS.filter(function (r) { return r.key === Chunks.region; })[0];
      Array.prototype.forEach.call($('specs').children, function (b) { b.setAttribute('aria-pressed', String(b.dataset.region === Chunks.region)); });
      if (rg) $('spec-msg').hidden = true;
    }
    var incomplete = (s.chunks || []).some(function (k) { return Chunks.chunkState[k] !== 'done'; });
    var ready = Chunks.whenReady(s.chunks, true);
    AV.emit('leave', s, ready);
    State.inspecting = false;
    $('mo-row').hidden = true;
    State.HL = {}; (s.hl || []).forEach(function (g) { State.HL[g] = 1; });
    Specimen.order.forEach(function (id) { Specimen.parts[id].state = Chunks.stateFor(s, Specimen.parts[id]); });
    State.selected = null; Specimen.order.forEach(State.paint); State.renderSel();
    Clip.applyExplode(0);
    clipEdited = false; applyStepClip(s);
    if (incomplete && s.clip) ready.then(function (ok) { if (ok && !clipEdited) applyStepClip(s); });
    AV.emit('step', s, ready);
    var tg = s.target ? new THREE.Vector3().fromArray(s.target) : Scene.TARGET.clone();
    Chunks.FOCUS.copy(tg);
    Camera.flyTo(s.cam, s.dist || 470, tg);
    var loc = Chunks.regionSteps(Chunks.region), k = loc.indexOf(Steps.stepIndex);
    $('step-count').textContent = (k + 1) + ' / ' + loc.length;
    $('step-title').textContent = s.title; $('step-text').textContent = s.text;
    document.title = s.title + ' · ' + (Chunks.RNAME[Chunks.region] || '') + ' · 人体逐层解剖';
    var note = (Specimen.spec.notes && Specimen.spec.notes[s.id]) || s.note || '';
    $('step-note').textContent = note; $('step-note').hidden = !note;
    Array.prototype.forEach.call(dots.querySelectorAll('button'), function (b) { if (Number(b.dataset.gi) === Steps.stepIndex) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
    $('prev').disabled = k <= 0; $('next').disabled = k >= loc.length - 1;
    $('info').scrollTop = 0;
    if (window.scrollY > 0 && window.innerWidth <= 860) window.scrollTo(0, 0);
    if (!quiet) { try { location.hash = Chunks.region + '-' + (k + 1); } catch (e) {} }
  }
  $('prev').onclick = function () { goStep(Steps.stepIndex - 1); };
  $('next').onclick = function () { goStep(Steps.stepIndex + 1); };
  $('step-reset').onclick = function () { goStep(Steps.stepIndex, true); };
  function fromHash() {
    var h = location.hash || '', m = /^#step-(\d+)$/.exec(h), a;
    if (m) { a = Chunks.regionSteps('thorax'); return a[Math.min(a.length - 1, Number(m[1]) - 1)] || 0; }
    m = /^#([a-z]+)-(\d+)$/.exec(h);
    if (m) { a = Chunks.regionSteps(m[1]); if (a.length) return a[Math.max(0, Math.min(a.length - 1, Number(m[2]) - 1))]; }
    return 0;
  }
  window.addEventListener('hashchange', function () { var i = fromHash(); if (i !== Steps.stepIndex) goStep(i, true); });

});
