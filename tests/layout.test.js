'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load } = require('./load.js');

const place = load(['layout']).layout.place;
const O = (extra) => Object.assign({ W: 1000, H: 700, cx: 500, box: null, topL: 60, topR: 118, chw: 12.5 }, extra);
const item = (k, x, y, rank, len) => ({ k, x, y, rank: rank === undefined ? 0 : rank, len: len || 3, calc: false });
const gaps = arr => arr.slice(1).map((it, i) => it.ly - arr[i].ly);

test('layout: labels go to the side their structure is on, outside the specimen', () => {
  const g = place([item('a', 300, 200, 0), item('b', 700, 300, 1), item('c', 420, 400, 2)], O());
  assert.deepEqual(g.L.map(i => i.k), ['a', 'c']);
  assert.deepEqual(g.R.map(i => i.k), ['b']);
  assert.ok(g.colL < 300 && g.colR > 700, 'columns ' + g.colL + ' / ' + g.colR);
});

test('layout: a label that has room stays level with its structure', () => {
  const g = place([item('a', 300, 200), item('b', 320, 400), item('c', 700, 300)], O());
  assert.deepEqual(g.L.map(i => i.ly), [200, 400]);
  assert.equal(g.R[0].ly, 300);
});

test('layout: crowded labels are spread at least one line apart and keep their vertical order', () => {
  const items = [0, 1, 2, 3, 4, 5].map(n => item('k' + n, 300, 300 + n * 3, n));
  const g = place(items, O());
  assert.deepEqual(g.L.map(i => i.k), ['k0', 'k1', 'k2', 'k3', 'k4', 'k5']);
  gaps(g.L).forEach(d => assert.ok(d >= 20, 'gap ' + d));
  assert.equal(g.L[0].ly, 300);
});

test('layout: labels never leave the stage, top or bottom', () => {
  const low = [0, 1, 2, 3].map(n => item('k' + n, 300, 690 + n, n)), high = [0, 1, 2].map(n => item('h' + n, 700, 10 + n, n));
  const g = place(low.concat(high), O());
  assert.equal(g.L[g.L.length - 1].ly, 700 - 12);
  gaps(g.L).forEach(d => assert.equal(d, 20));
  assert.equal(g.R[0].ly, 118, 'the right column starts below the zoom buttons');
  assert.equal(g.L.filter(i => i.ly < 60).length, 0, 'the left column starts below the hint');
});

test('layout: when a column is full, the least important labels are dropped', () => {
  const O2 = O({ H: 300 }), per = Math.max(4, Math.floor((300 - 12 - 118) / 20));
  const items = Array.from({ length: 30 }, (_, n) => item('k' + n, 700, 100 + n * 5, 29 - n));
  const g = place(items, O2);
  assert.equal(g.R.length, per);
  assert.deepEqual(g.R.map(i => i.rank).sort((a, b) => a - b), Array.from({ length: per }, (_, n) => n));
});

test('layout: long names widen the column up to a share of the stage', () => {
  const short = place([item('a', 300, 200, 0, 2)], O()), long = place([item('a', 300, 200, 0, 80)], O());
  assert.ok(long.colL >= short.colL);
  assert.ok(long.colL <= 1000 * 0.36 + 6 + 1e-9, 'column edge ' + long.colL);
  assert.ok(long.colL <= 500 - 20);
});

test('layout: structures under the CT panel are not labelled and the right column stops above it', () => {
  const box = { l: 634, t: 280 };
  const items = [item('under', 800, 500, 0), item('a', 700, 150, 1), item('b', 720, 260, 2), item('c', 650, 270, 3), item('left', 200, 500, 4)];
  const g = place(items, O({ box }));
  assert.ok(!g.R.some(i => i.k === 'under'));
  assert.deepEqual(g.L.map(i => i.k), ['left']);
  g.R.forEach(i => assert.ok(i.ly <= box.t - 12, i.k + ' at ' + i.ly));
  gaps(g.R).forEach(d => assert.ok(d >= 20));
});

test('layout: no labels is fine', () => {
  const g = place([], O());
  assert.deepEqual([g.L, g.R], [[], []]);
  assert.ok(g.colL < 500 && g.colR > 500);
});

test('layout: a panel reaching the middle or near the top cannot cover either column', () => {
  const box = { l: 115, t: 128 };
  const items = Array.from({ length: 16 }, (_, i) => item('k' + i, i % 2 ? 80 : 235, 70, i, 12));
  const g = place(items, O({ W: 320, H: 340, cx: 160, box }));
  assert.equal(g.R.length, 0);
  assert.deepEqual(g.L.map(i => i.rank), [1, 3, 5]);
  assert.ok(g.L.every(i => i.ly >= 60 && i.ly <= 116));
});
