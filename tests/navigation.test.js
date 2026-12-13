'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load, THREE } = require('./load.js');
const { fakeScene } = require('./shapes.js');

function search() {
  const META = {
    b_radial_artery_r: { zh: '桡动脉（右）', en: 'Radial artery, right', c: 'b_ul' },
    b_radial_artery_l: { zh: '桡动脉（左）', en: 'Radial artery, left', c: 'b_ul' },
    branch: { zh: '桡动脉腕掌支（左）', en: 'Palmar carpal branch of radial artery, left', c: 'b_ul' },
    rv: { zh: '右心室', en: 'Right ventricle', c: 'z' },
    sup: { zh: '肾上腺（右）', en: 'Suprarenal gland, right', c: 'b_abd' },
    vein: { zh: '右肾静脉', en: 'Right renal vein', c: 'b_abd' },
    kidney: { zh: '肾（右）', en: 'Kidney, right', c: 'b_abd' },
    joint: { zh: '肘关节囊（右）', en: 'Articular capsule of elbow joint, right', c: 'b_ul' },
    'lm:Pterygoid process ': { zh: '翼突', en: 'Pterygoid process', c: 'b0', pin: 1 },
    missing: { zh: '桡动脉（左）', en: 'Radial artery, left' }
  };
  const STEPS = [{ region: 'ul', title: '肘关节' }, { region: 'body', title: '全身骨骼' }];
  return load(['structures', 'search'], { fixtures: { META, STEPS }, expose: { search: ['qSearch', 'qNext'] } }).search;
}

test('search: written sides and stored sides match in both languages, on the correct side only', () => {
  const { qSearch } = search();
  for (const text of ['左桡动脉', '左侧桡动脉', '桡动脉（左）', '桡动脉左侧', 'Left radial artery', 'radial-artery, left']) {
    const hits = qSearch(text);
    assert.equal(hits[0], 'b_radial_artery_l', text);
    assert.ok(!hits.includes('b_radial_artery_r'), text);
    assert.ok(!hits.includes('missing'));
  }
  for (const text of ['右心室', '心室（右）', 'Ventricle, right', 'right ventricle']) assert.equal(qSearch(text)[0], 'rv');
  assert.deepEqual(qSearch('左桡'), ['b_radial_artery_l', 'branch']);
  assert.equal(qSearch('右肾')[0], 'kidney');
  assert.ok(qSearch('肾').indexOf('sup') < qSearch('肾').indexOf('vein'));
});

test('search: exact IDs and step titles work before their data is loaded', () => {
  const { qSearch } = search();
  assert.deepEqual(qSearch(' B_RADIAL_ARTERY_L '), ['b_radial_artery_l']);
  assert.deepEqual(qSearch('lm:Pterygoid process'), ['lm:Pterygoid process ']);
  assert.deepEqual(qSearch('肘关节'), [0, 'joint']);
  assert.deepEqual(qSearch('骨骼'), [1]);
  assert.deepEqual(qSearch('  （）'), []);
});

test('search: up from no selection starts at the last option and wraps both ways', () => {
  const { qNext } = search();
  assert.equal(qNext(-1, false, 60), 59);
  assert.equal(qNext(-1, true, 60), 0);
  assert.equal(qNext(0, false, 60), 59);
  assert.equal(qNext(59, true, 60), 0);
  assert.equal(qNext(-1, false, 1), 0);
});

test('search: only the latest uncancelled choice is applied after startup', async () => {
  for (const cancel of ['escape', 'leave', null]) {
    const preload = [], picked = [];
    const AV = load(['structures', 'search'], {
      fixtures: { META: { a: { zh: '甲', c: 'one' }, b: { zh: '乙', c: 'two' } } },
      stubs: {
        chunks: { needChunks: ks => preload.push(...ks), whenReady: async () => true },
        state: { inspect: k => picked.push(k) }, zoom: { focusOn() {} }
      },
      expose: { search: ['qPick'] }
    });
    AV.search.qPick('a'); AV.search.qPick('b');
    assert.deepEqual(preload, ['one', 'two']);
    assert.deepEqual(picked, []);
    if (cancel === 'escape') assert.equal(AV.ask('escape'), true);
    if (cancel === 'leave') AV.emit('leave');
    AV.$('boot').hidden = true;
    AV.emit('leave'); AV.emit('started');
    await Promise.resolve();
    assert.deepEqual(picked, cancel ? [] : ['b']);
  }
});

test('ct: a changing plane drops obsolete hit areas and an open quiz hides answers', () => {
  const AV = load(['ct'], { expose: { ct: ['ct', 'ctSchedule', 'ctMark', 'ctName'] } });
  const { ct, ctSchedule, ctMark, ctName } = AV.ct;
  ct.on = true;
  ct.paths = [{ id: 'a' }];
  AV.on('quiz', () => 'open');
  ctMark('a');
  assert.match(AV.elements['ct-name'].textContent, /自测/);
  assert.equal(ctName({}), null);
  ctSchedule();
  assert.deepEqual(ct.paths, []);
  assert.equal(AV.elements['ct-orient'].textContent, '');
});

function loading() {
  const requests = [];
  const data = { DATA: {}, fetchChunk(file) { return new Promise((resolve, reject) => requests.push({ file, resolve, reject })); } };
  const CHUNKS = { a: { file: 'a', mb: 1 }, b: { file: 'b', mb: 1 } };
  const AV = load(['structures', 'specimen', 'chunks'], {
    fixtures: { CHUNKS },
    stubs: { data, scene: fakeScene(), lod: { addChunk: () => [] }, steps: { steps: [] } }
  });
  return { AV, requests };
}

test('loading: a new destination supersedes a slow one but shares the download and caches the result', async () => {
  const { AV, requests } = loading();
  const one = AV.chunks.whenReady(['a']);
  const two = AV.chunks.whenReady(['a', 'b']);
  const three = AV.chunks.whenReady(['a']);
  assert.deepEqual(await Promise.all([one, two]), [false, false]);
  assert.equal(requests.length, 2);
  requests[0].resolve({ m: {} });
  assert.equal(await three, true);
  requests[1].resolve({ m: {} });
  assert.equal(await AV.chunks.whenReady(['b']), true);
  assert.equal(requests.length, 2);
});

test('loading: a failed chunk cannot complete the operation, retry only downloads the missing one', async () => {
  const { AV, requests } = loading();
  let outcome;
  const ready = AV.chunks.whenReady(['a', 'b']).then(ok => { outcome = ok; });
  requests[0].resolve({ m: {} });
  requests[1].reject(new Error('temporary failure'));
  await new Promise(setImmediate);
  assert.equal(outcome, undefined);
  assert.equal(AV.chunks.chunkState.a, 'done');
  assert.equal(AV.chunks.chunkState.b, 'fail');
  AV.elements.xload.onclick();
  assert.deepEqual(requests.map(r => r.file), ['a', 'b', 'b']);
  requests[2].resolve({ m: {} });
  await ready;
  assert.equal(outcome, true);
});

test('loading: a click, a quiz or Escape cancels a pending selection', async () => {
  const { AV, requests } = loading();
  for (const event of ['pick', 'quizstart', 'escape']) {
    const ready = AV.chunks.whenReady(['a']);
    if (event === 'escape') assert.equal(AV.ask(event), true);
    else AV.emit(event);
    assert.equal(await ready, false);
  }
  assert.equal(AV.ask('escape'), null);
  requests[0].resolve({ m: {} });
  assert.equal(await AV.chunks.whenReady(['a']), true);
});

test('loading: highlighting a structure while jumping to a related step still starts the step', async () => {
  const { AV, requests } = loading();
  const ready = AV.chunks.whenReady(['a'], true);
  AV.emit('pick', 'box1');
  requests[0].resolve({ m: {} });
  assert.equal(await ready, true);
  assert.equal(await AV.chunks.whenReady(['absent']), false);
});

test('steps: related steps require an explicit matching label, including the side', () => {
  const AV = load(['steps'], { expose: { steps: ['relatedSteps'] } });
  AV.steps.steps = [
    { labels: ['bone_l', 'bone_r'] }, { states: { bone_l: 's' } }, { labels: ['bone_r'] }, { labels: ['bone_l'] }
  ];
  assert.deepEqual(AV.steps.relatedSteps('bone_l'), [0, 3]);
  assert.deepEqual(AV.steps.relatedSteps('bone_r'), [0, 2]);
  assert.deepEqual(AV.steps.relatedSteps('bone'), []);
});

test('labels: unrelated thorax landmarks are not added on top of an isolated structure', () => {
  const specimen = {
    PINS: { boneTip: { host: 'bone' }, fossa: {}, lungFissure: {} },
    parts: { bone: { state: 's' }, ra: { state: 'h' }, la: { state: 'h' } }
  };
  const AV = load(['labels'], { stubs: { specimen, scene: fakeScene(), chunks: { region: 'thorax' } }, expose: { labels: ['pinContext'] } });
  const check = AV.labels.pinContext;
  assert.equal(check('boneTip', false), true);
  specimen.parts.bone.state = 'h';
  assert.equal(check('boneTip', true), false);
  assert.equal(check('fossa', false), false);
  specimen.parts.ra.state = 'g';
  assert.equal(check('fossa', false), true);
  assert.equal(check('lungFissure', false), false);
  assert.equal(check('lungFissure', true), true);
  AV.state.inspecting = true;
  assert.equal(check('lungFissure', true), false);
});

test('quiz: no visible target leaves selection available and cannot grade an undefined target', () => {
  const AV = load(['quiz'], { stubs: { specimen: { order: [] }, vis: { vis: { ok: true, info: {} } } } });
  AV.elements['find-go'].onclick();
  assert.equal(AV.ask('quiz'), null);
  assert.equal(AV.ask('click', {}), null);
  assert.equal(AV.elements['find-go'].hidden, false);
  assert.match(AV.elements['quiz-q'].textContent, /没有能直接点到的结构/);
});

test('zoom: the entire search result fits portrait, landscape and oblique views', () => {
  const { fitDistance } = load(['zoom'], { stubs: { scene: fakeScene() }, expose: { zoom: ['fitDistance'] } }).zoom;
  for (const aspect of [0.55, 1, 1.7]) for (const dir of [[0, 0, 1], [1, 0.3, -1], [-1, -2, 1]]) {
    const camera = new THREE.PerspectiveCamera(32, aspect, 1, 9000);
    camera.position.fromArray(dir).normalize(); camera.lookAt(0, 0, 0);
    const size = new THREE.Vector3(280, 246, 40);
    camera.position.multiplyScalar(fitDistance(size, camera)); camera.updateMatrixWorld();
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) {
      const v = new THREE.Vector3(x, y, z).multiply(size).multiplyScalar(0.5).project(camera);
      assert.ok(Math.max(Math.abs(v.x), Math.abs(v.y)) < 0.88, JSON.stringify({ aspect, dir, v }));
      assert.ok(v.z > -1 && v.z < 1);
    }
  }
});
