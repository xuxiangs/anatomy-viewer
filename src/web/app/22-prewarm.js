AV.module('prewarm', function () {
  'use strict';
  var $ = AV.$, Scene = AV.use('scene');
  var PW = { ext: undefined, jobs: [], n: 0, t: 0 };
  function clipChunk(name, n) {
    return THREE.ShaderChunk[name].replace(/NUM_CLIPPING_PLANES/g, n).replace(/UNION_CLIPPING_PLANES/g, n)
      .replace(/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g, function (m, a, b, body) {
        var r = ''; for (var i = parseInt(a); i < parseInt(b); i++) r += body.replace(/\[\s*i\s*\]/g, '[ ' + i + ' ]').replace(/UNROLLED_LOOP_INDEX/g, i); return r;
      });
  }
  function clipSwap(src, names, from, to) {
    for (var i = 0; i < names.length; i++) {
      var a = clipChunk(names[i], from); if (src.indexOf(a) < 0) return null;
      src = src.split(a).join(clipChunk(names[i], to));
    }
    return src;
  }
  function clipVariant(vs, fs) {
    var V = ['clipping_planes_pars_vertex', 'clipping_planes_vertex'], F = ['clipping_planes_pars_fragment', 'clipping_planes_fragment'];
    for (var from = 0; from < 2; from++) {
      var v = clipSwap(vs, V, from, 1 - from), f = v && clipSwap(fs, F, from, 1 - from);
      if (f) return [v, f];
    }
    return null;
  }
  function prewarm() {
    var gl = Scene.renderer.getContext(), ps = Scene.renderer.info.programs;
    if (PW.ext === undefined) { try { PW.ext = gl.getExtension('KHR_parallel_shader_compile'); } catch (e) { PW.ext = null; } }
    PW.n = ps.length;
    if (!PW.ext) return;
    var have = {};
    ps.forEach(function (P) { have[gl.getShaderSource(P.fragmentShader)] = 1; });
    ps.forEach(function (P) {
      if (P.warmed || P.name === 'ShaderMaterial') return;
      P.warmed = true;
      var s = clipVariant(gl.getShaderSource(P.vertexShader), gl.getShaderSource(P.fragmentShader));
      if (!s || have[s[1]]) return;
      have[s[1]] = 1;
      var v = gl.createShader(gl.VERTEX_SHADER), f = gl.createShader(gl.FRAGMENT_SHADER), p = gl.createProgram();
      gl.shaderSource(v, s[0]); gl.compileShader(v); gl.shaderSource(f, s[1]); gl.compileShader(f);
      gl.attachShader(p, v); gl.attachShader(p, f);
      if (/,batch(cut)?$/.test(P.cacheKey)) gl.bindAttribLocation(p, 0, 'position');
      gl.linkProgram(p);
      PW.jobs.push({ p: p, v: v, f: f });
    });
  }
  function prewarmPoll() {
    var gl = Scene.renderer.getContext();
    PW.jobs = PW.jobs.filter(function (j) {
      if (!gl.getProgramParameter(j.p, PW.ext.COMPLETION_STATUS_KHR)) return true;
      gl.deleteProgram(j.p); gl.deleteShader(j.v); gl.deleteShader(j.f); return false;
    });
  }
  AV.on('frameend', function (now, idle) {
    if (PW.jobs.length) prewarmPoll();
    else if (idle > 1500 && now - PW.t > 1000 && Scene.renderer.info.programs.length !== PW.n) { PW.t = now; prewarm(); }
  });
});
