'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs'), path = require('path');
const { load } = require('./load.js');

const ROOT = path.join(__dirname, '..'), KEY = 'b_back';
const built = path.join(ROOT, 'dist', 'web', 'data', KEY), source = path.join(ROOT, 'data', 'meshes', KEY);
const missing = !fs.existsSync(built + '.wasm') && '先运行 python dev.py build';

test('a built chunk decodes to the meshes it was packed from', { skip: missing }, async () => {
  const D = load(['data'], { expose: { data: ['gunzip', 'unfilter', 'meshData'] } }).data;
  const m = JSON.parse(fs.readFileSync(built + '.m.json', 'utf8')), wasm = fs.readFileSync(built + '.wasm');
  assert.equal(m.gz, 1);
  const buf = D.unfilter(m, await D.gunzip(wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength)));
  const g = D.meshData(m, buf);
  assert.equal(g.P.length, 3 * m.parts.reduce((a, p) => a + p.nv, 0));
  const sm = JSON.parse(fs.readFileSync(source + '.manifest.json', 'utf8')), sbuf = fs.readFileSync(source + '.bin');
  const src = {}; sm.parts.forEach(p => { src[p.id] = p; });
  let off = 0, compared = 0;
  m.parts.forEach((p, j) => {
    const idx = p.big ? new Uint32Array(buf, p.io, p.ni) : new Uint16Array(buf, p.io, p.ni);
    for (let i = 0; i < idx.length; i++) assert.ok(idx[i] < p.nv, p.id + ': index out of range');
    const P = g.P.subarray(off * 3, (off + p.nv) * 3), N = g.N.subarray(off * 3, (off + p.nv) * 3), B = g.B.subarray(j * 13, j * 13 + 13);
    for (let i = 0; i < P.length; i++) assert.ok(P[i] >= m.min[i % 3] - 1e-3 && P[i] <= m.min[i % 3] + m.ext + 1e-3, p.id + ': vertex outside the chunk');
    for (let i = 0; i < N.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]); assert.ok(Math.abs(l - 1) < 1e-4 || l === 0, p.id + ': normal length ' + l); }
    const s = src[p.id];
    if (s && !p.hol) {
      assert.equal(p.nv, s.nv, p.id + ': vertex count'); assert.equal(p.ni, s.ni, p.id + ': index count');
      const q = new Uint16Array(sbuf.buffer, sbuf.byteOffset + s.vo, s.nv * 3), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
      for (let i = 0; i < q.length; i++) { const v = q[i] / 65535 * sm.ext + sm.min[i % 3]; if (v < lo[i % 3]) lo[i % 3] = v; if (v > hi[i % 3]) hi[i % 3] = v; }
      for (let k = 0; k < 3; k++) { assert.ok(Math.abs(B[k] - lo[k]) < 0.2, p.id + ': bounds'); assert.ok(Math.abs(B[3 + k] - hi[k]) < 0.2, p.id + ': bounds'); }
      compared++;
    }
    off += p.nv;
  });
  assert.ok(compared > 10, 'compared ' + compared + ' parts with the source');
});
