AV.module('ao', function (Ao) {
  'use strict';
  var Scene = AV.use('scene'), Vis = AV.use('vis');
  Ao.compute = aoCompute; Ao.composite = aoComposite; Ao.state = state; Ao.drop = drop;
  function state() { return ao === false ? 'off' : (ao && ao.ok) ? 'ready' : 'wait'; }
  function drop() { if (ao) ao.ok = false; }
  // 环境光遮蔽：复用编号图那一遍的深度，在半分辨率上算，再用乘法叠到画面上
  var ao = null;
  function aoInit() {
    if (ao !== null) return ao;
    if (!(Scene.renderer.capabilities.isWebGL2 || Scene.renderer.extensions.get('WEBGL_depth_texture'))) { ao = false; return ao; }
    var quadGeo = new THREE.PlaneBufferGeometry(2, 2);
    var aoMat = new THREE.ShaderMaterial({
      uniforms: { tDepth: { value: null }, uNear: { value: 1 }, uFar: { value: 1000 }, uProjInv: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() }, uRadius: { value: 7 }, uTexel: { value: new THREE.Vector2() }, uSeed: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: [
        'uniform sampler2D tDepth; uniform float uNear; uniform float uFar; uniform mat4 uProjInv; uniform mat4 uProj; uniform float uRadius; uniform vec2 uTexel; uniform float uSeed; varying vec2 vUv;',
        'vec3 viewPos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 c = vec4(uv*2.0-1.0, d*2.0-1.0, 1.0); vec4 v = uProjInv*c; return v.xyz/v.w; }',
        'void main(){',
        '  float d0 = texture2D(tDepth, vUv).x; if (d0 >= 1.0) { gl_FragColor = vec4(1.0); return; }',
        '  vec3 p = viewPos(vUv);',
        '  vec3 px = viewPos(vUv + vec2(uTexel.x, 0.0)) - p, py = viewPos(vUv + vec2(0.0, uTexel.y)) - p;',
        '  vec3 n = normalize(cross(px, py));',
        '  vec4 pr = uProj*vec4(p + vec3(uRadius, 0.0, 0.0), 1.0); vec4 pc = uProj*vec4(p, 1.0);',
        '  float rs = clamp(abs(pr.x/pr.w - pc.x/pc.w)*0.5, 2.0*uTexel.x, 0.12);',
        '  float occ = 0.0; float ang = fract(sin(dot(vUv, vec2(12.9898, 78.233)))*43758.5453 + uSeed*0.618034)*6.2831;',
        '  for (int i = 0; i < 16; i++) {',
        '    float t = (float(i) + fract(0.5 + uSeed*0.754878))/16.0; float a = ang + float(i)*2.39996;',
        '    vec2 uv = vUv + vec2(cos(a), sin(a))*rs*t*vec2(1.0, uTexel.y/uTexel.x);',
        '    if (texture2D(tDepth, uv).x >= 1.0) continue;',
        '    vec3 v = viewPos(uv) - p; float vv = dot(v, v);',
        '    occ += max(0.0, dot(v, n) - 0.0015*length(p))/(vv + 0.02*uRadius*uRadius) * smoothstep(4.0*uRadius*uRadius, 0.0, vv);',
        '  }',
        '  float a0 = clamp(1.0 - occ*uRadius*1.6/16.0, 0.0, 1.0);',
        '  gl_FragColor = vec4(vec3(a0), 1.0);',
        '}'].join('\n'),
      depthTest: false, depthWrite: false
    });
    aoMat.extensions = { derivatives: true };
    var compMat = new THREE.ShaderMaterial({
      uniforms: { tAO: { value: null }, uTexel: { value: new THREE.Vector2() }, uK: { value: 1 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: [
        'uniform sampler2D tAO; uniform vec2 uTexel; uniform float uK; varying vec2 vUv;',
        'void main(){ float s = 0.0;',
        '  for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) s += texture2D(tAO, vUv + vec2(float(x), float(y))*uTexel).x;',
        '  float a = mix(1.0, s/25.0, 0.78*uK); gl_FragColor = vec4(vec3(a), 1.0); }'].join('\n'),
      depthTest: false, depthWrite: false, transparent: true,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor
    });
    var q = new THREE.Mesh(quadGeo, aoMat); q.frustumCulled = false;
    var qs = new THREE.Scene(); qs.add(q);
    var oc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    ao = { mat: aoMat, comp: compMat, quad: q, scene: qs, cam: oc, rt: null, ok: false };
    return ao;
  }
  function aoCompute(seed) {
    if (!aoInit() || !Vis.vis.rt || !Vis.vis.rt.depthTexture) return;
    if (!ao.rt || ao.rt.width !== Vis.vis.w || ao.rt.height !== Vis.vis.h) { if (ao.rt) ao.rt.dispose(); ao.rt = new THREE.WebGLRenderTarget(Vis.vis.w, Vis.vis.h); }
    var u = ao.mat.uniforms;
    u.tDepth.value = Vis.vis.rt.depthTexture; u.uProjInv.value.copy(Scene.camera.projectionMatrixInverse); u.uProj.value.copy(Scene.camera.projectionMatrix);
    u.uTexel.value.set(1 / Vis.vis.w, 1 / Vis.vis.h);
    u.uRadius.value = Math.max(2.5, Math.min(14, Scene.camera.position.distanceTo(Scene.controls.target) * 0.018)); u.uSeed.value = seed || 0;
    var clipSave = Scene.renderer.clippingPlanes; Scene.renderer.clippingPlanes = [];
    ao.quad.material = ao.mat;
    Scene.renderer.setRenderTarget(ao.rt); Scene.renderer.render(ao.scene, ao.cam); Scene.renderer.setRenderTarget(null);
    Scene.renderer.clippingPlanes = clipSave;
    ao.ok = true;
  }
  function aoComposite(k, spread) {
    if (!ao || !ao.ok) return;
    var clipSave = Scene.renderer.clippingPlanes; Scene.renderer.clippingPlanes = [];
    ao.comp.uniforms.tAO.value = ao.rt.texture; ao.comp.uniforms.uTexel.value.set((spread || 1) / ao.rt.width, (spread || 1) / ao.rt.height); ao.comp.uniforms.uK.value = k;
    ao.quad.material = ao.comp;
    var ac = Scene.renderer.autoClear; Scene.renderer.autoClear = false;
    Scene.renderer.render(ao.scene, ao.cam);
    Scene.renderer.autoClear = ac; Scene.renderer.clippingPlanes = clipSave;
  }
});
