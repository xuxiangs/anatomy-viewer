'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load, THREE } = require('./load.js');
const { fakeScene } = require('./shapes.js');

function modules() {
  return load(['structures', 'shaders', 'batch', 'prewarm'], { stubs: { scene: fakeScene() }, expose: { prewarm: ['clipChunk', 'clipVariant'], batch: ['patchBatchId', 'patchBatchDepth'] } });
}
function patched(fn, lib, userData) {
  const shader = { uniforms: {}, vertexShader: THREE.ShaderLib[lib].vertexShader, fragmentShader: THREE.ShaderLib[lib].fragmentShader };
  fn.call({ userData: userData || {}, isMeshPhysicalMaterial: lib === 'physical' }, shader);
  return shader;
}

test('three.js: the vendored build is the release the patches were written for', () => {
  assert.equal(THREE.REVISION, '128');
});

test('three.js: every place the tissue shader hooks into the physical material is still there', () => {
  const AV = modules(), s = patched(AV.batch.patchBatch, 'physical', { pid: { value: 0 } });
  ['attribute float aPid', 'vObj = position', 'bHide > 0.5'].forEach(m => assert.ok(s.vertexShader.includes(m), 'vertex: ' + m));
  ['uniform float uGhost', 'void tissue(', 'tissue(vObj', 'roughnessFactor = mix(roughnessFactor, tR', 'tBump(-vViewPosition', 'diffuseColor.a *= mix(1.0',
    'material.clearcoat = saturate(mix(', 'uScatter * diffuseColor.rgb', 'uShadowLive > 0.5', 'wrapNL'].forEach(m => assert.ok(s.fragmentShader.includes(m), 'fragment: ' + m));
  ['uTex', 'uOct', 'uShadowLive', 'uPar', 'uParH', 'uPid', 'uBatch', 'uGhost'].forEach(u => assert.ok(s.uniforms[u], 'uniform ' + u));
});

test('three.js: the cut-face, id and shadow-depth patches find their hooks too', () => {
  const AV = modules();
  const cut = patched(AV.batch.patchBatchCut, 'basic', { pid: { value: 0 } });
  assert.ok(cut.fragmentShader.includes('tcut(vObj') && cut.vertexShader.includes('vPartCol = q4.gba'));
  const id = patched(AV.batch.patchBatchId, 'basic', { bid: { value: 1 } });
  assert.ok(id.fragmentShader.includes('diffuseColor.rgb = vIdc') && id.vertexShader.includes('attribute float aOrd') && id.vertexShader.includes('bHide > 0.5'));
  const depth = patched(AV.batch.patchBatchDepth, 'depth', { bid: { value: 1 } });
  assert.ok(depth.vertexShader.includes('bHide > 0.5'));
  const single = patched(AV.shaders.patchPhysical, 'physical', { u: {} });
  assert.ok(single.fragmentShader.includes('tissue(vObj') && single.fragmentShader.includes('diffuseColor.a *= mix(1.0'));
});

test('three.js: the light chunks were patched, not silently left alone', () => {
  const S = modules().shaders;
  assert.equal(S.SSS_OK, true);
  assert.ok(S.LIGHTS_SSS.includes('uScatter') && S.LIGHTS_SSS.includes('wrapNL'));
  assert.ok(S.LIGHTS_BEGIN.includes('uShadowLive > 0.5'));
  assert.notEqual(S.LIGHTS_BEGIN, THREE.ShaderChunk.lights_fragment_begin);
});

test('three.js: the cut-plane variant of a shader can be derived and derived back', () => {
  const R = modules().prewarm;
  const vs = n => R.clipChunk('clipping_planes_pars_vertex', n) + '\nvoid main() {\n' + R.clipChunk('clipping_planes_vertex', n) + '\n}';
  const fs = n => R.clipChunk('clipping_planes_pars_fragment', n) + '\nvoid main() {\n' + R.clipChunk('clipping_planes_fragment', n) + '\n}';
  assert.notEqual(fs(0), fs(1));
  assert.ok(!/unroll_loop|UNROLLED_LOOP_INDEX|NUM_CLIPPING_PLANES/.test(fs(1)), 'loops are unrolled and the count is filled in');
  assert.deepEqual(R.clipVariant(vs(0), fs(0)), [vs(1), fs(1)]);
  assert.deepEqual(R.clipVariant(vs(1), fs(1)), [vs(0), fs(0)]);
  assert.equal(R.clipVariant('void main() {}', 'void main() {}'), null);
});
