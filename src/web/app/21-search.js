AV.module('search', function (Search) {
  // ---------- 搜索结构和解剖步骤 ----------
  'use strict';
  var $ = AV.$, Structures = AV.use('structures'), Chunks = AV.use('chunks'), State = AV.use('state'), Steps = AV.use('steps'), Zoom = AV.use('zoom');
  Search.focusSearch = focusSearch;
  var qBox = $('q'), qRes = $('q-res'), qIdx = null, qHits = [], qCur = -1;
  var started = false, queued = null;
  function focusSearch() { qBox.focus(); qBox.select(); }
  function qNorm(t) { return String(t || '').toLowerCase().replace(/[\s（）()，,、·\-–_'’：:]/g, ''); }
  function qSide(t) {
    var m = /^(.+)（([左右])）$/.exec(t) || /^(.+),\s*(left|right)$/i.exec(t);
    if (m) return qNorm(m[2] + m[1]);
    m = /^([左右])(.+)$/.exec(t) || /^(left|right)\s+(.+)$/i.exec(t);
    return m ? qNorm(m[2] + m[1]) : '';
  }
  function qIndex() {
    if (qIdx) return qIdx;
    qIdx = [];
    Object.keys(Structures.META).forEach(function (k) {
      var m = Structures.META[k]; if (!m.c) return;
      qIdx.push({ k: k, z: qNorm(m.zh), e: qNorm(m.en), a: qNorm(m.a), zs: qSide(m.zh), es: qSide(m.en),
        id: k.trim().toLowerCase(), penalty: m.zh.length + (m.pin || /^lm:/.test(k) ? 50 : 0) });
    });
    Structures.STEPS.forEach(function (s, i) {
      qIdx.push({ k: i, z: qNorm(s.title), penalty: 30 + s.title.length });
    });
    return qIdx;
  }
  function qScore(it, q, raw) {
    if (it.id === raw) return -1;
    if (it.z === q || it.zs === q || it.e === q || it.es === q) return 0;
    if (it.z.indexOf(q) === 0 || (it.zs && /^[左右]/.test(q) && it.zs.indexOf(q) === 0)) return 1;
    if (it.z.indexOf(q) > 0 || (it.a && it.a.indexOf(q) >= 0)) return 2;
    if (it.e && (it.e.indexOf(q) === 0 || (/^(left|right)/.test(q) && it.es.indexOf(q) === 0))) return 3;
    if (it.e && it.e.indexOf(q) > 0) return 4;
    return null;
  }
  function qSearch(t) {
    var raw = t.trim().toLowerCase(), q = qNorm(t);
    if (!q) return [];
    var side = qShortSide(q);
    var out = [];
    qIndex().forEach(function (it) {
      var sc = qScore(it, q, raw);
      if (side !== q) {
        var alt = qScore(it, side, raw);
        if (alt !== null && (sc === null || alt < sc)) sc = alt;
      }
      if (sc !== null) out.push({ k: it.k, sc: sc * 100 + Math.min(99, it.penalty) });
    });
    out.sort(function (a, b) { return a.sc - b.sc; });
    return out.slice(0, 60).map(function (o) { return o.k; });
  }
  function qShortSide(q) { return q.replace(/^([左右])侧(.+)/, '$1$2').replace(/([左右])侧$/, '$1'); }
  function qClose() {
    qRes.hidden = true; qCur = -1;
    qBox.setAttribute('aria-expanded', 'false'); qBox.removeAttribute('aria-activedescendant');
  }
  function qMark(el, text, q) {
    var i = text.toLowerCase().indexOf(q.toLowerCase());
    var normal = qShortSide(qNorm(q));
    if (i < 0 && (qSide(text).indexOf(normal) === 0 || qNorm(text) === normal)) { i = 0; q = text; }
    if (i < 0) { el.textContent = text; return; }
    var mk = document.createElement('mark'); mk.textContent = text.slice(i, i + q.length);
    el.appendChild(document.createTextNode(text.slice(0, i))); el.appendChild(mk); el.appendChild(document.createTextNode(text.slice(i + q.length)));
  }
  function qOption(k, i, text) {
    var b = document.createElement('button'); b.type = 'button'; b.tabIndex = -1; b.dataset.i = i; b.id = 'q-opt-' + i;
    b.setAttribute('role', 'option'); b.setAttribute('aria-selected', 'false');
    b.innerHTML = '<span class="zh"></span><span class="g"></span>';
    if (typeof k === 'number') {
      var s = Structures.STEPS[k], n = Chunks.regionSteps(s.region).indexOf(k) + 1;
      b.dataset.gi = k; b.className = 'q-step';
      qMark(b.children[0], s.title, text);
      b.children[1].textContent = Chunks.RNAME[s.region] + ' · 第 ' + n + ' 步';
    } else {
      var m = Structures.META[k];
      b.dataset.k = k; qMark(b.children[0], m.zh, text);
      if (m.pin) b.children[0].appendChild(document.createTextNode('（标志点）'));
      else if (m.sch) b.children[0].appendChild(document.createTextNode('（示意）'));
      b.children[1].textContent = Chunks.CHUNKS[m.c] ? Chunks.CHUNKS[m.c].label : '';
      if (m.en) {
        var en = document.createElement('span'); en.className = 'en'; en.lang = 'en';
        qMark(en, m.en, text); b.appendChild(en);
      }
    }
    return b;
  }
  function qShow() {
    var text = qBox.value.trim();
    qClose(); qHits = qSearch(text); qRes.textContent = '';
    if (!text) return;
    if (!qHits.length) qRes.innerHTML = '<p>没有找到。试试“左桡动脉”、radial 或“肘关节”。</p>';
    qHits.forEach(function (k, i) { qRes.appendChild(qOption(k, i, text)); });
    qRes.hidden = false; qRes.scrollTop = 0; qBox.setAttribute('aria-expanded', 'true');
  }
  function qNext(cur, down, n) { return cur < 0 ? (down ? 0 : n - 1) : (cur + (down ? 1 : -1) + n) % n; }
  function qMove(down) {
    if (qCur >= 0) qRes.children[qCur].setAttribute('aria-selected', 'false');
    qCur = qNext(qCur, down, qHits.length);
    var b = qRes.children[qCur];
    b.setAttribute('aria-selected', 'true'); qBox.setAttribute('aria-activedescendant', b.id);
    if (b.offsetTop < qRes.scrollTop) qRes.scrollTop = b.offsetTop;
    else if (b.offsetTop + b.offsetHeight > qRes.scrollTop + qRes.clientHeight) qRes.scrollTop = b.offsetTop + b.offsetHeight - qRes.clientHeight;
  }
  qBox.addEventListener('focus', function () { if (qBox.value) qShow(); });
  qBox.addEventListener('input', function () { queued = null; qShow(); });
  qBox.addEventListener('keydown', function (e) {
    if (e.isComposing || e.keyCode === 229) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      if (qRes.hidden) qShow();
      if (qHits.length) { e.preventDefault(); qMove(e.key === 'ArrowDown'); }
    } else if (e.key === 'Enter' && !qRes.hidden && qHits.length) {
      e.preventDefault(); qPick(qHits[Math.max(0, qCur)]);
    } else if (e.key === 'Escape' && !qRes.hidden) {
      e.preventDefault(); qClose();
    } else if (e.key === 'Tab') qClose();
  });
  qRes.addEventListener('mousedown', function (e) { e.preventDefault(); });
  qRes.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) qPick(qHits[Number(b.dataset.i)]); });
  document.addEventListener('click', function (e) { if (!e.target.closest('.search')) qClose(); });
  AV.on('leave', function () {
    if (!started && $('boot').hidden) return;
    queued = null; qClose(); qBox.value = '';
  });
  AV.on('started', function () {
    started = true;
    if (queued) { var k = queued; queued = null; qPick(k); }
  });
  AV.on('escape', function () { if (queued) { queued = null; return true; } });
  function qPick(k) {
    qClose(); qBox.blur();
    if (typeof k === 'number') { Steps.goStep(k); return; }
    if (window.scrollY > 0 && window.innerWidth <= 860) window.scrollTo(0, 0);
    var m = Structures.META[k]; qBox.value = m.zh;
    if (!started) { queued = k; Chunks.needChunks([m.c]); return; }
    Chunks.whenReady([m.c]).then(function (ok) {
      if (!ok) return;
      State.inspect(k, false); Zoom.focusOn(k, true);
    });
  }
});
