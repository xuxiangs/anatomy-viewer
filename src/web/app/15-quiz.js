AV.module('quiz', function () {
  // ---------- 自测 ----------
  'use strict';
  var $ = AV.$, Scene = AV.use('scene'), Specimen = AV.use('specimen'), Chunks = AV.use('chunks'), State = AV.use('state'), Camera = AV.use('camera'), Clip = AV.use('clip'), Pick = AV.use('pick'), Actions = AV.use('actions'), Steps = AV.use('steps'), Vis = AV.use('vis'), Labels = AV.use('labels');
  var quiz = null;
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function ask() {
    if (!quiz.scope) { quiz.scope = Specimen.order.filter(function (id) { return Specimen.parts[id].state !== 'h'; }); if (quiz.scope.length < 4) quiz.scope = Specimen.order.slice(); }
    var scope = quiz.scope, inScope = {}; scope.forEach(function (x) { inScope[x] = 1; });
    var pool = scope.filter(function (id) { return id !== quiz.last; });
    var id = pool[Math.floor(Math.random() * pool.length)]; quiz.last = id; quiz.answered = false;
    var same = shuffle(scope.filter(function (x) { return x !== id && Specimen.parts[x].group === Specimen.parts[id].group && Specimen.meta(x).zh !== Specimen.meta(id).zh; }));
    var rest = shuffle(scope.filter(function (x) { return x !== id && Specimen.parts[x].group !== Specimen.parts[id].group && Specimen.meta(x).zh !== Specimen.meta(id).zh; }));
    var opts = shuffle([id].concat(same.concat(rest).slice(0, 3)));
    var ctx = Actions.isCtx(id);
    Specimen.order.forEach(function (x) { Specimen.parts[x].state = x === id ? 's' : (inScope[x] ? 'g' : 'h'); });
    State.selected = id; Specimen.order.forEach(State.paint); State.renderSel(); Labels.updateLabels();
    AV.emit('clipedit'); Clip.clip.on = false; Clip.applyClip(); Clip.applyExplode(0);
    Camera.flyTo(Actions.facing(id), Math.max(300, Math.min(2400, Specimen.parts[id].r * 4.5)), Chunks.region === 'thorax' ? Scene.TARGET : Specimen.parts[id].center.clone());
    $('quiz-q').textContent = '高亮的结构是什么？';
    $('quiz-fb').hidden = true; $('quiz-opts').innerHTML = '';
    opts.forEach(function (o) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'btn'; b.textContent = Specimen.meta(o).zh;
      b.onclick = function () {
        if (quiz.answered) return; quiz.answered = true; quiz.total++;
        var ok = o === id; if (ok) quiz.right++;
        Array.prototype.forEach.call($('quiz-opts').children, function (c) { c.disabled = true; if (c.textContent === Specimen.meta(id).zh) c.classList.add('ok'); });
        if (!ok) b.classList.add('no');
        $('quiz-fb').hidden = false; $('quiz-fb').textContent = '';
        var v = document.createElement('span'); v.className = 'verdict ' + (ok ? 'ok' : 'no'); v.textContent = ok ? '答对了。' : '不对，正确答案是' + Specimen.meta(id).zh + '。';
        $('quiz-fb').appendChild(v); $('quiz-fb').appendChild(document.createTextNode(' ' + Specimen.meta(id).d));
        $('quiz-score').textContent = '答对 ' + quiz.right + ' / ' + quiz.total;
        $('quiz-go').textContent = '下一题'; $('quiz-go').hidden = false;
        State.renderSel(); AV.emit('content'); AV.redraw();
      };
      $('quiz-opts').appendChild(b);
    });
    $('quiz-go').hidden = true; $('find-go').hidden = true; $('quiz-end').hidden = false;
  }
  function endQuiz() {
    quiz = null; $('quiz-opts').innerHTML = ''; $('quiz-fb').hidden = true; $('quiz-score').textContent = '';
    $('quiz-q').textContent = '两种练习：“四选一”，说出高亮结构的名称；“找结构”，按给出的名称在标本上把它点出来。';
    $('quiz-go').textContent = '四选一'; $('quiz-go').hidden = false; $('find-go').textContent = '找结构'; $('find-go').hidden = false; $('quiz-end').hidden = true;
  }
  $('quiz-go').onclick = function () {
    AV.emit('quizstart');
    if (!quiz || quiz.mode !== 'choice') { if (quiz) endQuiz(); quiz = { mode: 'choice', right: 0, total: 0, last: null }; }
    ask();
  };
  // 找结构：给出名称，在标本上点出
  function nextFind() {
    // 只从当前镜头下看得到、点得到的不透明结构里出题
    if (!Vis.vis.ok || Vis.visDirty) { Vis.visPass(true); Vis.visDirty = false; }
    var pool = shuffle(Specimen.order.filter(function (id) { return Specimen.parts[id].state === 's' && id !== quiz.last && Vis.vis.info[id] && Vis.vis.info[id].n >= 60; }));
    var id = pool.length ? pool[0] : null;
    if (!id) {
      var more = !!quiz.last;
      if (!more) endQuiz();
      $('quiz-q').textContent = (more ? '当前视角下没有其他能直接点到的结构。' : '当前视角下没有能直接点到的结构。') + '可以转动标本或还原本步后再试。';
      return;
    }
    quiz.target = id; quiz.last = id; quiz.answered = false;
    State.select(null); Labels.updateLabels();
    $('quiz-q').innerHTML = '在标本上点出：<b></b>';
    $('quiz-q').querySelector('b').textContent = Specimen.meta(id).zh;
    $('quiz-opts').innerHTML = ''; $('quiz-fb').hidden = true;
    $('quiz-go').hidden = true; $('find-go').hidden = true; $('quiz-end').hidden = false;
  }
  function findClick(e) {
    if (quiz.answered || !quiz.target) return;
    var hit = Pick.pick(e), id = quiz.target;
    quiz.answered = true; quiz.total++;
    var ok = hit === id; if (ok) quiz.right++;
    if (Specimen.parts[id].state === 'h') State.setState(id, 's');
    State.select(id);
    $('quiz-fb').hidden = false; $('quiz-fb').textContent = '';
    var v = document.createElement('span'); v.className = 'verdict ' + (ok ? 'ok' : 'no');
    v.textContent = ok ? '找对了。' : (hit ? '不对，你点的是' + Specimen.meta(hit).zh + '。' : '没有点中任何结构。') + (ok ? '' : '正确的结构已高亮。');
    $('quiz-fb').appendChild(v); $('quiz-fb').appendChild(document.createTextNode(' ' + Specimen.meta(id).d));
    $('quiz-score').textContent = '找对 ' + quiz.right + ' / ' + quiz.total;
    $('find-go').textContent = '下一题'; $('find-go').hidden = false;
  }
  $('find-go').onclick = function () {
    AV.emit('quizstart');
    if (!quiz || quiz.mode !== 'find') { if (quiz) endQuiz(); quiz = { mode: 'find', right: 0, total: 0, last: null }; }
    nextFind();
  };
  $('quiz-end').onclick = function () { endQuiz(); Steps.goStep(Steps.stepIndex, true); };

  AV.on('quiz', function () { return quiz ? (quiz.answered ? 'done' : 'open') : null; });
  AV.on('endquiz', function () { if (quiz) endQuiz(); });
  AV.on('click', function (e) { if (!quiz) return false; if (quiz.mode === 'find') findClick(e); return true; });
  AV.on('pointer', function () { return !!(quiz && !quiz.answered); });
});
