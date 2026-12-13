'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const zlib = require('zlib');
const { load } = require('./load.js');

const D = load(['data'], { expose: { data: ['decode', 'gunzip', 'unfilter', 'meshData', 'refine'] } }).data;

const { pack, BOX, icosahedron, edgeUse } = require('./shapes.js');

test('decode turns base64 into bytes and ignores line breaks', () => {
  const bytes = Uint8Array.from([0, 1, 2, 250, 255, 128]), b64 = Buffer.from(bytes).toString('base64');
  assert.deepEqual(new Uint8Array(D.decode(b64)), bytes);
  assert.deepEqual(new Uint8Array(D.decode(b64.slice(0, 3) + '\n ' + b64.slice(3))), bytes);
});

test('gunzip restores gzip data', async () => {
  const raw = Buffer.from(Array.from({ length: 5000 }, (_, i) => (i * 7) % 251));
  const gz = zlib.gzipSync(raw), ab = gz.buffer.slice(gz.byteOffset, gz.byteOffset + gz.byteLength);
  assert.deepEqual(Buffer.from(await D.gunzip(ab)), raw);
});

test('unfilter undoes the delta and byte-plane packing, 16-bit indices', () => {
  const q = Uint16Array.from([0, 65535, 3, 40000, 2, 1, 39999, 65535, 0, 12, 13, 14]), idx = [0, 1, 2, 2, 1, 3, 3, 0, 2];
  const { m, buf } = pack([{ q, idx }]);
  D.unfilter(m, buf);
  assert.deepEqual(new Uint16Array(buf, m.parts[0].vo, 12), q);
  assert.deepEqual(Array.from(new Uint16Array(buf, m.parts[0].io, 9)), idx);
});

test('unfilter handles 32-bit indices and several parts in one buffer', () => {
  const a = { q: Uint16Array.from([5, 6, 7, 8, 9, 10, 1, 2, 3]), idx: [2, 0, 1], big: true };
  const b = { q: Uint16Array.from([100, 200, 300, 65535, 0, 65535, 7, 7, 7]), idx: [0, 1, 2, 2, 1, 0] };
  const { m, buf } = pack([a, b]);
  D.unfilter(m, buf);
  assert.deepEqual(Array.from(new Uint32Array(buf, m.parts[0].io, 3)), a.idx);
  assert.deepEqual(new Uint16Array(buf, m.parts[1].vo, 9), b.q);
  assert.deepEqual(Array.from(new Uint16Array(buf, m.parts[1].io, 6)), b.idx);
});

test('meshData gives positions, outward unit normals, bounds and the long axis', () => {
  const ext = 4, q = Uint16Array.from(BOX.pos.map(v => Math.round(v / ext * 65535)));
  const buf = new ArrayBuffer(48 + 72), m = { min: [0, 0, 0], ext, parts: [{ nv: 8, ni: 36, vo: 0, io: 48, big: false }] };
  new Uint16Array(buf, 0, 24).set(q); new Uint16Array(buf, 48, 36).set(BOX.idx);
  const g = D.meshData(m, buf), B = Array.from(g.B);
  BOX.pos.forEach((v, i) => assert.ok(Math.abs(g.P[i] - v) < 1e-3));
  assert.deepEqual(B.slice(0, 6).map(v => +v.toFixed(3)), [0, 0, 0, 4, 2, 1]);
  assert.deepEqual(B.slice(6, 9).map(v => +v.toFixed(3)), [2, 1, 0.5]);
  assert.ok(Math.abs(B[9] - Math.hypot(2, 1, 0.5)) < 1e-3);
  assert.ok(Math.abs(B[10]) > 0.95, 'long axis should follow x');
  for (let i = 0; i < 24; i += 3) {
    assert.ok(Math.abs(Math.hypot(g.N[i], g.N[i + 1], g.N[i + 2]) - 1) < 1e-5);
    assert.ok(g.N[i] * (g.P[i] - 2) + g.N[i + 1] * (g.P[i + 1] - 1) + g.N[i + 2] * (g.P[i + 2] - 0.5) > 0, 'normal should point outward');
  }
});

test('refine keeps every original vertex and stays watertight', () => {
  const { P, I } = icosahedron(), A = new Uint8Array(12).fill(255), F = new Uint8Array(12);
  const r1 = D.refine(P, I, A, F, 1), r2 = D.refine(P, I, A, F, 2);
  assert.equal(r1.I.length / 3, 80); assert.equal(r1.P.length / 3, 42);
  assert.equal(r2.I.length / 3, 320); assert.equal(r2.P.length / 3, 162);
  assert.deepEqual(Array.from(r1.P.slice(0, 36)), Array.from(P));
  assert.deepEqual(Array.from(r2.P.slice(0, 36)), Array.from(P));
  assert.deepEqual(edgeUse(r1.I), { 2: 120 });
  assert.deepEqual(edgeUse(r2.I), { 2: 480 });
});

test('refine pushes new vertices out towards the curved surface', () => {
  const { P, I } = icosahedron(), r = D.refine(P, I, new Uint8Array(12), new Uint8Array(12), 1);
  for (let i = 36; i < r.P.length; i += 3) {
    const rad = Math.hypot(r.P[i], r.P[i + 1], r.P[i + 2]);
    assert.ok(rad > 0.95 && rad < 1.03, 'a flat midpoint would sit at 0.851, got ' + rad.toFixed(3));
    assert.ok((r.N[i] * r.P[i] + r.N[i + 1] * r.P[i + 1] + r.N[i + 2] * r.P[i + 2]) / rad > 0.97);
  }
  assert.ok(r.B[9] < 1.03 && r.B[9] >= 1 - 1e-6);
});

test('refine handles an open mesh and averages the per-vertex attributes', () => {
  const P = Float32Array.from([0, 0, 0, 2, 0, 0, 0, 2, 0]), I = Uint32Array.from([0, 1, 2]);
  const r = D.refine(P, I, Uint8Array.from([0, 255, 100]), Uint8Array.from([10, 20, 30]), 1);
  assert.equal(r.I.length / 3, 4);
  assert.deepEqual(edgeUse(r.I), { 1: 6, 2: 3 });
  assert.deepEqual(Array.from(r.A), [0, 255, 100, 128, 178, 50]);
  assert.deepEqual(Array.from(r.F), [10, 20, 30, 15, 25, 20]);
  for (let i = 2; i < r.P.length; i += 3) assert.equal(r.P[i], 0, 'a flat triangle stays flat');
});
