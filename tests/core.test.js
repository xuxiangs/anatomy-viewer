'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs'), path = require('path');
const { load, source, ORDER, WEB } = require('./load.js');

test('core: listeners run in the order they were added and get the arguments', () => {
  const AV = load([]), seen = [];
  AV.on('x', (a, b) => seen.push(['first', a, b]));
  AV.on('x', (a, b) => seen.push(['second', a, b]));
  AV.emit('x', 1, 2);
  AV.emit('nobody listens');
  assert.deepEqual(seen, [['first', 1, 2], ['second', 1, 2]]);
});

test('core: ask returns the first answer that is not empty', () => {
  const AV = load([]), calls = [];
  assert.equal(AV.ask('q', 1), null);
  AV.on('q', v => { calls.push('a'); return v > 5 ? 'big' : null; });
  AV.on('q', v => { calls.push('b'); return v > 2 ? 'medium' : 0; });
  assert.equal(AV.ask('q', 9), 'big');
  assert.equal(AV.ask('q', 3), 'medium');
  assert.equal(AV.ask('q', 1), null);
  assert.deepEqual(calls, ['a', 'a', 'b', 'a', 'b']);
});

test('core: modules get one shared namespace each, and nothing runs after a failure', () => {
  const AV = load([]), ran = [];
  AV.module('one', ns => { ns.value = 1; ran.push('one'); });
  assert.equal(AV.use('one').value, 1);
  assert.equal(AV.use('later'), AV.use('later'));
  AV.fail();
  AV.module('two', () => ran.push('two'));
  assert.deepEqual(ran, ['one']);
  assert.equal(AV.elements.fail.style.display, 'flex');
});

test('core: a page without three.js stops before any module runs', () => {
  const AV = load([], { window: { THREE: undefined } });
  assert.equal(AV.halted, true);
});

test('events: every notice that is sent has a listener, every listener has a sender, and the docs list them all', () => {
  const sent = new Set(), heard = new Set();
  ORDER.forEach(m => {
    const t = source(m);
    [...t.matchAll(/AV\.(?:emit|ask)\('([\w:]+)'/g)].forEach(x => sent.add(x[1]));
    [...t.matchAll(/AV\.on\('([\w:]+)'/g)].forEach(x => heard.add(x[1]));
  });
  assert.deepEqual([...sent].sort(), [...heard].sort());
  const doc = fs.readFileSync(path.join(WEB, '..', '..', 'docs', 'architecture.md'), 'utf8');
  const sec = doc.slice(doc.indexOf('### 模块之间的通知'), doc.indexOf('### 各模块的接口'));
  const listed = new Set([...sec.matchAll(/^\| `([\w:]+)` \|/gm)].map(x => x[1]));
  assert.deepEqual([...listed].sort(), [...sent].sort(), 'docs/architecture.md 里的通知表要和代码一致');
});

test('modules: the feature modules plug in through notices only, no module imports them', () => {
  ['look', 'measure', 'quiz', 'motion', 'ct', 'trace', 'prewarm'].forEach(name => {
    ORDER.forEach(m => assert.ok(!source(m).includes("AV.use('" + name + "')"), m + ' imports ' + name));
  });
});
