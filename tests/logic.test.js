'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load, THREE } = require('./load.js');

test('structures: fine groups fold into the groups shown in the tree', () => {
  const S = load(['structures']).structures;
  assert.equal(S.coarseOf('aorta'), 'great');
  assert.equal(S.coarseOf('mus_ul_arm'), 'mus_ul');
  assert.equal(S.coarseOf('mus_hd_face'), 'mus_head');
  assert.equal(S.coarseOf('cns_cortex'), 'cns');
  assert.equal(S.coarseOf('lymph_ax'), 'lymph');
  assert.equal(S.coarseOf('bone_ll'), 'bone_ll');
});

test('structures: tissue kind follows the group, with cartilage and named exceptions', () => {
  const S = load(['structures']).structures;
  assert.equal(S.kindOf('b_femur_r', 'bone_ll'), 9);
  assert.equal(S.kindOf('b_costal_cartilage_r', 'bone_tr'), 8);
  assert.equal(S.kindOf('b_biceps_brachii_muscle_r', 'mus_ul_arm'), 16);
  assert.equal(S.kindOf('b_radial_artery_r', 'art_ul'), 4);
  assert.equal(S.kindOf('b_cephalic_vein_r', 'vein_ul'), 5);
  assert.equal(S.kindOf('b_median_nerve_r', 'nerve_ul'), 12);
  assert.equal(S.kindOf('lv', 'wall'), 1);
  assert.equal(S.kindOf('lung_rs', 'lung'), 6);
  assert.equal(S.kindOf('diaph', 'medi'), 13);
  assert.equal(S.kindOf('derm_c5_r', 'derm'), 15);
});

test('structures: teaching colours separate origins from insertions and pair left with right', () => {
  const S = load(['structures'], { fixtures: { META: { a_o: { att: 'o' }, a_i: { att: 'i' } } }, expose: { structures: ['hashId'] } }).structures;
  assert.equal(S.teachColor('a_o', 'att_ul'), 0xd2453a);
  assert.equal(S.teachColor('a_i', 'att_ul'), 0x3a6fd2);
  assert.equal(S.teachColor('lv', 'wall'), 0x9c4840);
  assert.equal(S.teachColor('b_deltoid_muscle_r', 'mus_ul_sh'), S.teachColor('b_deltoid_muscle_l', 'mus_ul_sh'));
  assert.equal(S.hashId('abc'), S.hashId('abc'));
  assert.ok(S.hashId('abc') >= 0 && S.hashId('abc') !== S.hashId('abd'));
});

const META = {
  kid_l: { zh: '肾（左）', en: 'Kidney, left', c: 'b_abd' },
  kid_r: { zh: '肾（右）', en: 'Kidney, right', c: 'b_abd' },
  supra: { zh: '肾上腺（左）', en: 'Suprarenal gland, left', c: 'b_abd' },
  rvein: { zh: '左肾静脉', en: 'Left renal vein', c: 'b_abd' },
  'lm:Hilum': { zh: '肾门', en: 'Hilum of kidney', c: 'b_abd' },
  uvula: { zh: '腭垂', en: 'Uvula', c: 'b_head', a: '悬雍垂' },
  nochunk: { zh: '肾小体', en: 'Renal corpuscle' }
};

test('search: text is normalised before matching', () => {
  const Q = load(['structures', 'search'], { fixtures: { META }, expose: { search: ['qNorm', 'qSearch'] } }).search;
  assert.equal(Q.qNorm(' 肾（左） '), '肾左');
  assert.equal(Q.qNorm('Radial-Artery'), 'radialartery');
  assert.deepEqual(Q.qSearch('   '), []);
});

test('search: prefix matches come first, landmarks later, unloaded-only entries are left out', () => {
  const Q = load(['structures', 'search'], { fixtures: { META }, expose: { search: ['qSearch'] } }).search;
  const hits = Q.qSearch('肾');
  assert.deepEqual(hits.slice(0, 2).sort(), ['kid_l', 'kid_r']);
  assert.ok(hits.indexOf('supra') < hits.indexOf('rvein'), 'a name starting with the query beats one that only contains it');
  assert.ok(hits.indexOf('lm:Hilum') > hits.indexOf('supra'), 'landmarks rank after structures of the same kind of match');
  assert.ok(hits.indexOf('nochunk') < 0);
});

test('search: English names and aliases are searched too', () => {
  const Q = load(['structures', 'search'], { fixtures: { META }, expose: { search: ['qSearch'] } }).search;
  assert.deepEqual(Q.qSearch('kidney').slice(0, 2).sort(), ['kid_l', 'kid_r']);
  assert.deepEqual(Q.qSearch('悬雍垂'), ['uvula']);
  assert.deepEqual(Q.qSearch('没有这个词'), []);
});

test('trace: levels follow the parent links and stop on a loop', () => {
  const meta = { a: { zh: '桡动脉（左）', tp: ['b'] }, b: { zh: '肱动脉（左）', tp: ['c', 'd'] }, c: { zh: '腋动脉', tp: ['a'] }, d: { zh: '示例', tp: [] } };
  const T = load(['structures', 'trace'], { fixtures: { META: meta }, expose: { trace: ['traceLevels', 'traceName', 'esc'] } }).trace;
  assert.deepEqual(T.traceLevels('a'), [['a'], ['b'], ['c', 'd']]);
  assert.deepEqual(T.traceLevels('d'), [['d']]);
  assert.equal(T.traceName('a'), '桡动脉');
  assert.equal(T.traceName('unknown_id'), 'unknown_id');
  assert.equal(T.esc('<b a="1">&'), '&lt;b a=&quot;1&quot;&gt;&amp;');
});

function cube() {
  const p = [0, 0, 0, 2, 0, 0, 2, 2, 0, 0, 2, 0, 0, 0, 2, 2, 0, 2, 2, 2, 2, 0, 2, 2];
  const i = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7];
  return { attributes: { position: { array: Float32Array.from(p) } }, index: { array: Uint16Array.from(i) } };
}

test('ct: cutting a cube gives one closed outline of the right area', () => {
  const C = load(['ct'], { expose: { ct: ['sliceLoops', 'loopArea'] } }).ct;
  const B = { n: new THREE.Vector3(0, 1, 0), u: new THREE.Vector3(1, 0, 0), v: new THREE.Vector3(0, 0, -1) };
  const loops = C.sliceLoops(cube(), B, -1, false);
  assert.equal(loops.length, 1);
  assert.ok(Math.abs(Math.abs(C.loopArea(loops[0])) - 4) < 1e-6);
  assert.equal(C.sliceLoops(cube(), B, -5, false), null);
  assert.equal(C.loopArea([{ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 1, y: 1 }, { x: 0, y: 1 }, { x: 0, y: 0 }]), 1);
});

test('ct: structures map to a tissue, and overlays map to none', () => {
  const C = load(['ct'], { expose: { ct: ['tissueOf', 'TIS', 'RANK'] } }).ct;
  assert.equal(C.tissueOf({ id: 'b_femur_r', sub: 'bone_ll', group: 'bone_ll' }), 'bone');
  assert.equal(C.tissueOf({ id: 'b_meniscus_r', sub: 'joint_ll', group: 'joint_ll' }), 'cart');
  assert.equal(C.tissueOf({ id: 'b_sartorius_r', sub: 'mus_ll_thigh', group: 'mus_ll' }), 'muscle');
  assert.equal(C.tissueOf({ id: 'liver', sub: 'abd', group: 'abd' }), 'liver');
  assert.equal(C.tissueOf({ id: 'derm_c5_r', sub: 'derm', group: 'derm' }), null);
  assert.equal(C.tissueOf({ id: 'x_peritoneum', sub: 'perit', group: 'perit' }), null);
  Object.keys(C.RANK).forEach(t => assert.ok(C.TIS[t], 'every ranked tissue has grey values: ' + t));
  Object.keys(C.TIS).forEach(t => assert.equal(C.TIS[t].length, 4));
});

const REGIONS = [{ key: 'body', name: '全身', title: '系统总览' }, { key: 'thorax', name: '胸', title: '胸壁到心腔' }, { key: 'abd', name: '腹', title: '腹壁和腹腔' }];
const CHUNKS = { b0: { file: 'data/b0', mb: 1.9, label: '全身骨骼' }, b_head: { file: 'data/b_head', mb: 1.6, label: '头颈部' } };
function withSteps(location) {
  const AV = load(['structures', 'chunks', 'steps'], { fixtures: { REGIONS, CHUNKS, BODYG: [{ id: 'bone_ll', name: '下肢骨', color: '#fff' }] }, location,
    stubs: { scene: { HEART: new THREE.Vector3(8, 0, -8), TARGET: new THREE.Vector3(4, 14, -6) } }, expose: { chunks: ['loadText', 'chunkProg', 'mbOf'] } });
  AV.steps.steps = [{ id: 'b1', region: 'body' }, { id: 't1', region: 'thorax' }, { id: 'a1', region: 'abd' }, { id: 't2', region: 'thorax' }, { id: 'a2', region: 'abd' }, { id: 't3', region: 'thorax' }];
  return AV;
}

test('chunks: a step decides each state by id, then fine group, then group', () => {
  const C = withSteps().chunks, part = { id: 'liver', sub: 'visc_abd', group: 'visc' };
  assert.equal(C.stateFor({ region: 'abd', states: { liver: 'g', visc_abd: 's', visc: 'h' } }, part), 'g');
  assert.equal(C.stateFor({ region: 'abd', states: { visc_abd: 's', visc: 'h' } }, part), 's');
  assert.equal(C.stateFor({ region: 'abd', states: { visc: 'g' } }, part), 'g');
  assert.equal(C.stateFor({ region: 'abd', states: {} }, part), 'h');
  assert.equal(C.stateFor({ region: 'thorax', states: {} }, { id: 'lv', sub: 'wall', group: 'wall' }), 's');
  assert.equal(C.stateFor({ region: 'thorax', states: {} }, { id: 'b_femur_r', sub: 'bone_ll', group: 'bone_ll' }), 'h');
});

test('chunks: steps are listed per region, and the loading text adds up sizes and progress', () => {
  const C = withSteps().chunks;
  assert.deepEqual(C.regionSteps('thorax'), [1, 3, 5]);
  assert.deepEqual(C.regionSteps('none'), []);
  assert.equal(C.loadText(['b0']), '正在加载全身骨骼（约 2 MB）…');
  C.chunkProg.b0 = 1; C.chunkProg.b_head = 0;
  assert.equal(C.loadText(['b0', 'b_head']), '正在加载全身骨骼、头颈部（约 4 MB，54%）…');
});

test('steps: the address picks the step, clamps the number and falls back to the first step', () => {
  const location = { hash: '#abd-2' }, S = withSteps(location).steps;
  assert.equal(S.fromHash(), 4);
  location.hash = '#thorax-9'; assert.equal(S.fromHash(), 5);
  location.hash = '#thorax-0'; assert.equal(S.fromHash(), 1);
  location.hash = '#step-2'; assert.equal(S.fromHash(), 3);
  location.hash = '#nowhere-1'; assert.equal(S.fromHash(), 0);
  location.hash = ''; assert.equal(S.fromHash(), 0);
});
