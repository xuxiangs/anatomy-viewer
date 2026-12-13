'use strict';
const { element, THREE } = require('./load.js');

function pack(parts) {
  let size = 0;
  const lay = parts.map(p => {
    const nv = p.q.length / 3, ni = p.idx.length, w = p.big ? 4 : 2;
    const vo = size; size += nv * 6; size += (4 - size % 4) % 4;
    const io = size; size += ni * w; size += (4 - size % 4) % 4;
    return Object.assign({ nv, ni, vo, io, big: !!p.big, id: p.id || 'p' }, p.extra);
  });
  const buf = new ArrayBuffer(size), u8 = new Uint8Array(buf);
  parts.forEach((p, j) => {
    const { nv, ni, vo, io, big } = lay[j], prev = [0, 0, 0];
    for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) {
      const d = (p.q[3 * i + k] - prev[k]) & 0xffff; prev[k] = p.q[3 * i + k];
      u8[vo + 2 * k * nv + i] = d & 255; u8[vo + (2 * k + 1) * nv + i] = d >> 8;
    }
    let last = 0;
    for (let i = 0; i < ni; i++) {
      const d = big ? (p.idx[i] - last) >>> 0 : (p.idx[i] - last) & 0xffff; last = p.idx[i];
      for (let b = 0; b < (big ? 4 : 2); b++) u8[io + b * ni + i] = (d >>> (8 * b)) & 255;
    }
  });
  return { m: { parts: lay }, buf };
}

const BOX = { size: [4, 2, 1],
  pos: [0, 0, 0, 4, 0, 0, 4, 2, 0, 0, 2, 0, 0, 0, 1, 4, 0, 1, 4, 2, 1, 0, 2, 1],
  idx: [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7] };

function icosahedron() {
  const t = (1 + Math.sqrt(5)) / 2, v = [-1, t, 0, 1, t, 0, -1, -t, 0, 1, -t, 0, 0, -1, t, 0, 1, t, 0, -1, -t, 0, 1, -t, t, 0, -1, t, 0, 1, -t, 0, -1, -t, 0, 1];
  const P = new Float32Array(36);
  for (let i = 0; i < 36; i += 3) { const l = Math.hypot(v[i], v[i + 1], v[i + 2]); P[i] = v[i] / l; P[i + 1] = v[i + 1] / l; P[i + 2] = v[i + 2] / l; }
  const I = new Uint32Array([0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1]);
  return { P, I };
}

function edgeUse(I) {
  const m = new Map();
  for (let i = 0; i < I.length; i += 3) for (let k = 0; k < 3; k++) { const a = I[i + k], b = I[i + (k + 1) % 3], key = a < b ? a + ',' + b : b + ',' + a; m.set(key, (m.get(key) || 0) + 1); }
  const h = {}; for (const c of m.values()) h[c] = (h[c] || 0) + 1;
  return h;
}

function boxChunk(ids, group, ext) {
  const parts = ids.map((id, n) => ({ id, idx: BOX.idx, extra: { group },
    q: Uint16Array.from(BOX.pos.map((v, i) => Math.round((v + (i % 3 === 0 ? n * 6 : 0)) / ext * 65535))) }));
  const { m, buf } = pack(parts);
  m.min = [0, 0, 0]; m.ext = ext;
  const out = new ArrayBuffer(buf.byteLength), q = new Uint8Array(out); q.set(new Uint8Array(buf));
  return { m, buf: out };
}

function fakeScene() {
  const dom = element(), stage = element();
  stage.clientWidth = 1200; stage.clientHeight = 800;
  dom.width = 1200; dom.height = 800;
  const renderer = { capabilities: { isWebGL2: true, floatVertexTextures: true, maxVertexTextures: 16 }, extensions: { has: () => true, get: () => null },
    domElement: dom, info: { programs: [], render: { calls: 0, triangles: 0 } }, clippingPlanes: [], shadowMap: {}, autoClear: true,
    render() {}, setPixelRatio() {}, getPixelRatio: () => 1, setSize() {}, setRenderTarget() {}, clear() {}, getContext: () => ({}) };
  const camera = new THREE.PerspectiveCamera(32, 1.5, 1.5, 9000);
  camera.position.set(40, 40, 470);
  const controls = { target: new THREE.Vector3(4, 14, -6), update: () => false, addEventListener() {}, minDistance: 14, maxDistance: 5200 };
  const scene = new THREE.Scene(), root = new THREE.Group();
  scene.add(root);
  return { renderer, camera, controls, scene, root, stage, DPR: 1, HIDPI: false, GPU: { name: '', soft: false },
    TARGET: new THREE.Vector3(4, 14, -6), HEART: new THREE.Vector3(8, 0, -8), key: new THREE.DirectionalLight(0xffffff, 1),
    clipPlane: new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), placeLights() {}, keepPrograms() {}, scatterOf: () => [0.3, [1, 0.7, 0.6]] };
}

module.exports = { pack, BOX, icosahedron, edgeUse, boxChunk, fakeScene };
