'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load, THREE } = require('./load.js');
const { boxChunk, fakeScene } = require('./shapes.js');

const IDS = ['box0', 'box1', 'box2', 'box3', 'box4', 'box5'];

function engine() {
  const META = {};
  IDS.forEach(id => { META[id] = { zh: id, en: id, d: '', c: 'tb' }; });
  const AV = load(['structures', 'shaders', 'data', 'specimen', 'lod', 'state', 'batch', 'trace'], {
    fixtures: { META, BODYG: [{ id: 'bone_ll', name: '下肢骨', color: '#dcd0b4' }] },
    stubs: { scene: fakeScene(), clip: { clip: { on: false } } },
    expose: { data: ['unfilter', 'meshData', 'attachMesh'] } });
  AV.specimen.spec = { open: {} };
  const { m, buf } = boxChunk(IDS, 'bone_ll', 40);
  AV.data.unfilter(m, buf);
  AV.data.attachMesh(m, AV.data.meshData(m, buf));
  AV.lod.addChunk({ m, buf, key: 'tb' });
  IDS.forEach(id => AV.state.paint(id));
  AV.batch.batchBuild();
  return AV;
}
const groups = AV => Object.keys(AV.batch.BAT.groups).map(k => AV.batch.BAT.groups[k]);
const owner = (AV, p) => Math.floor(AV.batch.PAR.data[p.pi * 20 + 3] / 32) - 1;

test('batch: structures of one chunk are merged into one mesh that owns them', () => {
  const AV = engine(), parts = AV.specimen.parts, gs = groups(AV);
  assert.deepEqual(AV.specimen.order, IDS);
  assert.equal(gs.length, 1);
  assert.deepEqual(gs[0].ids, IDS);
  assert.equal(gs[0].geo.attributes.position.count, 6 * 8);
  assert.equal(gs[0].geo.index.count, 6 * 36);
  IDS.forEach(id => {
    assert.equal(parts[id].bid, gs[0].bid);
    assert.equal(parts[id].front.visible, false, 'drawn by the batch, not on its own');
    assert.equal(owner(AV, parts[id]), gs[0].bid);
    assert.equal(AV.batch.PAR.data[parts[id].pi * 20 + 3] % 32, parts[id].u.uKind.value, 'tissue kind survives next to the owner');
  });
  assert.deepEqual(Object.keys(AV.batch.BAT.dirty), []);
});

test('batch: merged vertices keep their positions and point at their structure', () => {
  const AV = engine(), g = groups(AV)[0].geo, p3 = AV.specimen.parts.box3;
  const pos = g.attributes.position.array, pid = g.attributes.aPid.array, src = p3.front.geometry.attributes.position.array;
  assert.deepEqual(Array.from(pos.slice(3 * 24, 3 * 32)), Array.from(src));
  for (let i = 24; i < 32; i++) assert.equal(pid[i], p3.pi);
  const idx = g.index.array, own = p3.front.geometry.index.array;
  for (let i = 0; i < 36; i++) assert.equal(idx[3 * 36 + i], own[i] + 24);
});

test('batch: selecting a structure takes effect at once, without rebuilding the batch', () => {
  const AV = engine(), p = AV.specimen.parts.box2, bid = groups(AV)[0].bid;
  AV.state.select('box2');
  assert.equal(p.front.visible, true);
  assert.equal(owner(AV, p), -1, 'the batch no longer draws it');
  assert.equal(p.bid, bid, 'but it stays a member');
  assert.deepEqual(Object.keys(AV.batch.BAT.dirty), []);
  AV.state.select(null);
  assert.equal(p.front.visible, false);
  assert.equal(owner(AV, p), bid);
});

test('batch: hiding a structure removes it and the batch is rebuilt without it', () => {
  const AV = engine(), p = AV.specimen.parts.box3;
  AV.state.setState('box3', 'h');
  assert.equal(p.g.visible, false);
  assert.equal(owner(AV, p), -1);
  assert.ok(Object.keys(AV.batch.BAT.dirty).length > 0);
  AV.batch.batchBuild();
  assert.deepEqual(groups(AV)[0].ids, IDS.filter(id => id !== 'box3'));
  assert.equal(p.bid, -1);
});

test('batch: another module can keep a structure out by answering "loose"', () => {
  const AV = engine();
  AV.on('loose', p => p.id === 'box0');
  AV.state.paint('box0');
  AV.batch.batchBuild();
  assert.deepEqual(groups(AV)[0].ids, IDS.slice(1));
  assert.equal(AV.specimen.parts.box0.front.visible, true);
});

test('batch: fewer than four structures are not worth a batch', () => {
  const AV = engine();
  ['box0', 'box1', 'box2'].forEach(id => AV.state.setState(id, 'h'));
  AV.batch.batchBuild();
  assert.equal(groups(AV).length, 0);
  ['box3', 'box4', 'box5'].forEach(id => assert.equal(AV.specimen.parts[id].front.visible, true));
});

test('batch: a "rebatch" request marks every group for rebuilding', () => {
  const AV = engine();
  AV.emit('rebatch');
  assert.ok(Object.keys(AV.batch.BAT.dirty).length > 0);
});

test('state: a "content" notice bumps the version the id map is keyed on', () => {
  const AV = engine(), v = AV.state.stateVer;
  AV.emit('content');
  assert.equal(AV.state.stateVer, v + 1);
});

test('state: search leaves hidden structures hidden, isolation draws only the target', () => {
  const AV = engine(), { parts } = AV.specimen, revealed = [];
  AV.tree.reveal = id => revealed.push(id);
  AV.clip.applyClip = () => {};
  AV.clip.applyExplode = k => assert.equal(k, 0);
  AV.clip.clip.on = true;
  AV.state.setState('box0', 'h');
  AV.state.setState('box1', 'h');
  AV.state.inspect('box1', false);
  assert.equal(AV.clip.clip.on, false);
  assert.equal(AV.state.selected, 'box1');
  assert.deepEqual(IDS.map(id => parts[id].state), ['h', 's', 'g', 'g', 'g', 'g']);
  AV.batch.batchBuild();
  AV.state.inspect('box1', true);
  assert.deepEqual(IDS.map(id => parts[id].g.visible), [false, true, false, false, false, false]);
  assert.ok(IDS.every(id => owner(AV, parts[id]) === -1));
  AV.batch.batchBuild();
  assert.equal(groups(AV).length, 0);
  assert.deepEqual(revealed, ['box1', 'box1']);
});

function refinement() {
  const AV = engine(), jobs = [];
  AV.data.wk = () => ({ postMessage: job => jobs.push(job) });
  AV.vis.vis = { ok: true, W: 600, H: 400, w: 300, h: 200, info: {} };
  AV.vis.pxPerMm = () => 100;
  AV.vis.partAnchor = () => null;
  const finish = job => {
    const { id, P, I, A, F, lv } = job;
    AV.data.WK.cb[id]({ P, N: P, I: new Uint32Array(I.length * 4 ** lv), A, F, B: [0, 0, 0, 4, 2, 1, 2, 1, 0.5, 3] });
    delete AV.data.WK.cb[id];
  };
  return { AV, jobs, finish };
}

test('lod: concurrent refinement jobs count towards the triangle cap before they finish', () => {
  const { AV, jobs, finish } = refinement(), rf = AV.lod.RF;
  rf.cap = 384;
  IDS.forEach(id => { AV.vis.vis.info[id] = { n: 3000 }; });
  AV.lod.lodPass();
  assert.equal(jobs.length, 2, 'only two 192-triangle meshes fit');
  assert.equal(rf.reserved, 384);
  finish(jobs[0]);
  assert.equal(rf.tris + rf.reserved, 384);
  AV.data.WK.cb[jobs[1].id]({ error: 'worker unavailable' });
  assert.equal(rf.reserved, 0);
  assert.equal(rf.busy, 0);
  assert.equal(rf.tris, 192);
});

test('lod: a mesh limited to one level never queues the identical job again', () => {
  const { AV, jobs, finish } = refinement();
  const p = AV.specimen.parts.box0;
  p.geoLo.setIndex(new THREE.BufferAttribute(new Uint32Array(50000 * 3), 1));
  p.geoLo.userData.ae = 2;
  AV.vis.vis.info.box0 = { n: 6000 };
  AV.lod.lodPass();
  assert.equal(jobs[0].lv, 1);
  finish(jobs[0]);
  AV.lod.lodPass();
  assert.equal(jobs.length, 1);
  assert.equal(AV.lod.RF.busy, 0);
  assert.equal(p.useSub, true);
});

test('camera: a flight ends exactly at the requested direction, distance and target', () => {
  const scene = fakeScene(), AV = load(['structures', 'specimen', 'camera'], { stubs: { scene } });
  AV.camera.flyTo([0, 0, 1], 300, new THREE.Vector3(1, 2, 3));
  assert.ok(AV.camera.fly);
  AV.camera.stepFly(performance.now() + 5000);
  assert.equal(AV.camera.fly, null);
  assert.deepEqual(scene.controls.target.toArray(), [1, 2, 3]);
  assert.deepEqual(scene.camera.position.toArray().map(v => +v.toFixed(6)), [1, 2, 303]);
  AV.camera.updateZoomRead();
  assert.equal(AV.elements.zread.textContent, '视野宽约 26 cm');
});

test('camera: halfway through, the camera is between start and end', () => {
  const scene = fakeScene(), AV = load(['structures', 'specimen', 'camera'], { stubs: { scene } });
  const d0 = scene.camera.position.distanceTo(scene.controls.target);
  AV.camera.flyTo([1, 0, 0], 100, scene.controls.target.clone());
  AV.camera.stepFly(AV.camera.fly.t0 + AV.camera.fly.dur / 2);
  const d = scene.camera.position.distanceTo(scene.controls.target);
  assert.ok(d < d0 && d > 100, 'distance ' + d.toFixed(1));
  assert.ok(AV.camera.fly);
});
