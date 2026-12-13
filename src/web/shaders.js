AV.module('shaders', function (Shaders) {
  // ---------- 组织纹理着色器（程序化示意纹理，单位：毫米） ----------
  'use strict';
  Shaders.patchPhysical = patchPhysical; Shaders.patchCut = patchCut;
  var TEX = { value: 1 }, OCT = { value: 5 }, SHADOW_LIVE = { value: 1 }; Shaders.TEX = TEX; Shaders.OCT = OCT; Shaders.SHADOW_LIVE = SHADOW_LIVE;
  var GLSL_COMMON = [
    'uniform float uTex; uniform float uOct; uniform float uKind; uniform vec3 uAxis; uniform vec3 uCtr; uniform float uAmp; uniform float uRing;',
    'varying vec3 vObj; varying float vOut; varying float vFat;',
    'float th13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }',
    'vec3 th33(vec3 p){ p = fract(p*vec3(0.1031,0.1030,0.0973)); p += dot(p, p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }',
    'float tvn(vec3 p){ vec3 i = floor(p); vec3 f = fract(p); f = f*f*(3.0-2.0*f);',
    '  return mix(mix(mix(th13(i), th13(i+vec3(1.0,0.0,0.0)), f.x), mix(th13(i+vec3(0.0,1.0,0.0)), th13(i+vec3(1.0,1.0,0.0)), f.x), f.y),',
    '             mix(mix(th13(i+vec3(0.0,0.0,1.0)), th13(i+vec3(1.0,0.0,1.0)), f.x), mix(th13(i+vec3(0.0,1.0,1.0)), th13(i+vec3(1.0,1.0,1.0)), f.x), f.y), f.z); }',
    'float tband(float fw){ return clamp(1.6 - fw*2.2, 0.0, 1.0); }',
    '#if __VERSION__ >= 300',
    'float tfbm(vec3 p, float fw){ float s = 0.0; float a = 0.5; float n = 0.0; int m = int(ceil(min(uOct, 5.0)));',
    '  for (int i = 0; i < m; i++) { s += a*tband(fw)*(tvn(p)-0.5); n += a; p = p*2.02 + vec3(17.1,9.3,5.7); a *= 0.5; fw *= 2.02; }',
    '  return 2.0*s/n; }',
    'vec2 twor(vec3 p, int lim){ vec3 i = floor(p); vec3 f = fract(p); float d1 = 9.0; float d2 = 9.0;',
    '  for (int x = -1; x <= lim; x++) for (int y = -1; y <= lim; y++) for (int z = -1; z <= lim; z++) {',
    '    vec3 g = vec3(float(x), float(y), float(z)); vec3 r = g + th33(i+g) - f; float d = dot(r, r);',
    '    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; } }',
    '  return sqrt(vec2(d1, d2)); }',
    '#else',
    'float tfbm(vec3 p, float fw){ float s = 0.0; float a = 0.5; float n = 0.0;',
    '  for (int i = 0; i < 5; i++) { if (float(i) >= uOct) break; s += a*tband(fw)*(tvn(p)-0.5); n += a; p = p*2.02 + vec3(17.1,9.3,5.7); a *= 0.5; fw *= 2.02; }',
    '  return 2.0*s/n; }',
    'vec2 twor(vec3 p, int lim){ vec3 i = floor(p); vec3 f = fract(p); float d1 = 9.0; float d2 = 9.0;',
    '  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {',
    '    vec3 g = vec3(float(x), float(y), float(z)); vec3 r = g + th33(i+g) - f; float d = dot(r, r);',
    '    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; } }',
    '  return sqrt(vec2(d1, d2)); }',
    '#endif',
    'vec3 tAniso(vec3 p, float across, float along){ float t = dot(p, uAxis); return (p - uAxis*t)*across + uAxis*(t*along); }',
    'float tRidge(float v){ float n = 1.0 - abs(2.0*v - 1.0); return n*n*n; }'
  ].join('\n'); Shaders.GLSL_COMMON = GLSL_COMMON;

  var GLSL_TISSUE = [
    'void tissue(vec3 p, vec3 base, float fw, out vec3 col, out float h, out float rough, out float coat){',
    '  col = base; h = 0.0; rough = 0.5; coat = 0.4;',
    '  if (uTex < 0.5) return;',
    '  float k = uKind; float o = smoothstep(0.3, 0.7, vOut);',
    '  bool b1 = false; bool b2 = false; bool b3 = false; bool b4 = false; bool c1 = false; bool c2 = false; bool c3 = false; bool bw = false; bool bwp = false;',
    '  vec3 q1 = p; vec3 q2 = p; vec3 q3 = p; vec3 q4 = p; float k1 = 1.0; float k2 = 1.0; float k3 = 1.0; float k4 = 1.0;',
    '  vec3 r1 = p; vec3 r2 = p; vec3 r3 = p; vec3 wq = p; vec3 wp = p; float wa = 0.0; float wo1 = 0.0; float wo2 = 0.0; float dr = 0.0; float da = 0.0;',
    '  if (k > 17.5) { b1 = true; q1 = p*0.1; k1 = 0.1; }',
    '  else if (k > 16.5) { b1 = true; q1 = p*0.08; k1 = 0.08; c1 = true; r1 = p*2.4; }',
    '  else if (k > 15.5) { b1 = true; q1 = p*0.05; k1 = 0.05; c1 = true; r1 = tAniso(p, 1.1, 0.05); c2 = true; r2 = tAniso(p, 3.4, 0.1); }',
    '  else if (k < 1.5) {',
    '    b1 = true; q1 = p*0.07; k1 = 0.07;',
    '    if (o > 0.01) {',
    '      b2 = true; q2 = p*0.1 + 3.7; k2 = 0.1; b3 = true; q3 = p*0.6; k3 = 0.6; c1 = true; r1 = tAniso(p, 0.8, 0.1);',
    '      if (vFat > 0.05) { bw = true; bwp = true; wq = p*0.55; wp = p*0.2; wa = 1.4; wo1 = 5.2; wo2 = 9.7; }',
    '    }',
    '    if (o < 0.99) { vec3 pe = tAniso(p, 0.34, 0.05); c2 = true; r2 = pe; c3 = true; r3 = pe*2.1 + 3.3; }',
    '  }',
    '  else if (k < 2.5) { b1 = true; q1 = tAniso(p, 0.9, 0.2); k1 = 0.9; }',
    '  else if (k < 3.5) { c1 = true; r1 = tAniso(p, 1.2, 0.1); }',
    '  else if (k < 5.5) { b1 = true; q1 = p*0.2; k1 = 0.2; b2 = true; q2 = p*0.8; k2 = 0.8; }',
    '  else if (k < 6.5) {',
    '    b1 = true; q1 = p*0.045; k1 = 0.045; b2 = true; q2 = p*0.16 + 11.0; k2 = 0.16; b3 = true; q3 = p*0.022 + 7.0; k3 = 0.022; b4 = true; q4 = p*0.9; k4 = 0.9;',
    '    bw = true; bwp = true; wq = p/10.0; wp = p*0.06; wa = 0.45; wo1 = 4.1; wo2 = 8.3; c1 = true; r1 = p*0.14 + 2.0; c2 = true; r2 = p*0.5 + 3.1;',
    '  }',
    '  else if (k < 7.5) { b1 = true; q1 = p*0.3; k1 = 0.3; }',
    '  else if (k < 8.5) { b1 = true; q1 = p*0.4; k1 = 0.4; }',
    '  else if (k < 9.5) { b1 = true; q1 = p*0.15; k1 = 0.15; bw = true; wq = p*0.9; }',
    '  else if (k < 10.5) { c1 = true; r1 = tAniso(p, 0.7, 0.05); }',
    '  else if (k < 11.5) { b1 = true; q1 = p*0.3; k1 = 0.3; bw = true; wq = p/4.0; }',
    '  else if (k < 12.5) { c1 = true; r1 = tAniso(p, 1.4, 0.08); }',
    '  else if (k < 13.5) { vec3 dd = p - uCtr; dr = length(dd.xz); da = atan(dd.z, dd.x); b1 = true; q1 = p*0.03; k1 = 0.03; c1 = true; r1 = vec3(da*18.0, dr*0.04, 0.0); c2 = true; r2 = vec3(da*30.0, dr*0.2, 0.0); }',
    '  else if (k < 14.5) { b1 = true; q1 = p*0.12; k1 = 0.12; c1 = true; r1 = tAniso(p, 0.5, 0.08); }',
    '  float f1 = 0.0; float f2 = 0.0; float f3 = 0.0; float f4 = 0.0; float t1 = 0.0; float t2 = 0.0; float t3 = 0.0; vec2 w = vec2(0.0);',
    '#if __VERSION__ >= 300',
    '  int nf = b4 ? 4 : (b3 ? 3 : (b2 ? 2 : (b1 ? 1 : 0)));',
    '  for (int j = 0; j < nf; j++) {',
    '    float v = tfbm(j == 0 ? q1 : (j == 1 ? q2 : (j == 2 ? q3 : q4)), fw*(j == 0 ? k1 : (j == 1 ? k2 : (j == 2 ? k3 : k4))));',
    '    if (j == 0) f1 = v; else if (j == 1) f2 = v; else if (j == 2) f3 = v; else f4 = v;',
    '  }',
    '  int nt = bwp ? 6 : (c3 ? 3 : (c2 ? 2 : (c1 ? 1 : 0)));',
    '  vec3 wv = vec3(0.0);',
    '  for (int j = 0; j < nt; j++) {',
    '    if (j == 0 && !c1 || j == 1 && !c2 || j == 2 && !c3) continue;',
    '    float v = tvn(j == 0 ? r1 : (j == 1 ? r2 : (j == 2 ? r3 : (j == 3 ? wp : (j == 4 ? wp + wo1 : wp + wo2)))));',
    '    if (j == 0) t1 = v; else if (j == 1) t2 = v; else if (j == 2) t3 = v; else if (j == 3) wv.x = v; else if (j == 4) wv.y = v; else wv.z = v;',
    '  }',
    '  if (bwp) wq += wa*wv;',
    '  vec2 w0 = twor(wq, bw ? 1 : -2);',
    '  if (bw) w = w0;',
    '#else',
    '  if (b1) f1 = tfbm(q1, fw*k1);',
    '  if (b2) f2 = tfbm(q2, fw*k2);',
    '  if (b3) f3 = tfbm(q3, fw*k3);',
    '  if (b4) f4 = tfbm(q4, fw*k4);',
    '  if (c1) t1 = tvn(r1);',
    '  if (c2) t2 = tvn(r2);',
    '  if (c3) t3 = tvn(r3);',
    '  if (bw) { if (bwp) wq += wa*vec3(tvn(wp), tvn(wp + wo1), tvn(wp + wo2)); w = twor(wq, 1); }',
    '#endif',
    '  if (k > 17.5) { col = base*(0.9 + 0.14*f1); h = 0.05*f1; rough = 0.35; coat = 0.7; }',
    '  else if (k > 16.5) {',
    '    float kp = tband(fw*2.4);',
    '    col = vec3(0.87, 0.67, 0.56)*(0.93 + 0.09*f1)*(0.97 + 0.05*t1*kp); h = 0.06*f1 + 0.05*t1*kp; rough = 0.55; coat = 0.12;',
    '  }',
    '  else if (k > 15.5) {',
    '    float kb = tband(fw*1.1); float kf = tband(fw*3.4);',
    '    float sep = 1.0 - smoothstep(0.0, 0.08, abs(t1 - 0.5) - 0.38);',
    '    col = vec3(0.58, 0.21, 0.18)*(0.86 + 0.18*f1)*(0.9 + 0.16*t1*kb)*(0.95 + 0.08*t2*kf);',
    '    col = mix(col, vec3(0.80, 0.62, 0.55), 0.22*sep*kb);',
    '    h = 0.32*t1*kb + 0.14*t2*kf; rough = 0.52; coat = 0.28;',
    '  }',
    '  else if (k < 1.5) {',
    '    vec3 outC = vec3(0.0); float outH = 0.0; vec3 endC = vec3(0.0); float endH = 0.0;',
    '    if (o > 0.01) {',
    '      vec3 epi = vec3(0.44, 0.15, 0.13)*(1.0 + 0.2*f1)*(0.95 + 0.08*t1*tband(fw*0.8));',
    '      float bub = 0.5; float edge = 1.0; float kl = tband(fw*0.55);',
    '      if (vFat > 0.05) { bub = mix(0.5, 1.0 - smoothstep(0.0, 0.85, w.x), kl); edge = mix(1.0, smoothstep(0.0, 0.2, w.y - w.x), kl); }',
    '      float fatM = smoothstep(0.36, 0.7, vFat + 0.34*f2 + 0.2*(bub - 0.5));',
    '      vec3 fatC = vec3(0.93, 0.77, 0.40)*(0.88 + 0.12*edge)*(0.95 + 0.1*f2)*(0.96 + 0.08*bub);',
    '      outC = mix(epi, fatC, fatM);',
    '      outH = fatM*(0.7 + 0.7*bub) + 0.05*f3;',
    '    }',
    '    if (o < 0.99) {',
    '      float kt = tband(fw*0.34);',
    '      float tr = (tRidge(t2) + 0.5*tRidge(t3))/1.5;',
    '      endC = vec3(0.58, 0.25, 0.23)*(0.70 + 0.42*mix(0.5, tr, kt))*(1.0 + 0.1*f1);',
    '      endH = uAmp*1.7*tr*kt;',
    '    }',
    '    col = mix(endC, outC, o); h = mix(endH, outH, o); rough = mix(0.42, 0.34, o); coat = mix(0.6, 0.9, o);',
    '  }',
    '  else if (k < 2.5) { col = vec3(0.90, 0.84, 0.70)*(0.9 + 0.12*f1); h = 0.08*f1; rough = 0.4; coat = 0.6; }',
    '  else if (k < 3.5) { col = vec3(0.58, 0.24, 0.22)*(0.82 + 0.25*mix(0.5, t1, tband(fw*1.2))); h = 0.18*t1*tband(fw*1.2); rough = 0.45; coat = 0.5; }',
    '  else if (k < 5.5) {',
    '    float v = k > 4.5 ? 1.0 : 0.0;',
    '    col = base*(0.92 + 0.14*f1)*(1.0 - 0.08*v); h = 0.05*f2; rough = mix(0.4, 0.3, v); coat = mix(0.55, 0.75, v);',
    '  }',
    '  else if (k < 6.5) {',
    '    vec3 lc = mix(vec3(0.86, 0.53, 0.50), vec3(0.74, 0.42, 0.44), 0.5 + 0.5*f1)*(0.94 + 0.1*f2);',
    '    float e = w.y - w.x;',
    '    float ew = fw/10.0;',
    '    float line = (1.0 - smoothstep(0.015, 0.03 + 1.4*ew, e))*tband(ew*5.0);',
    '    float pig = smoothstep(-0.25, 0.5, f3 + 0.4*clamp((p.y - uCtr.y)/110.0, -1.0, 1.0));',
    '    float brk = smoothstep(0.3, 0.7, t1);',
    '    vec3 anth = vec3(0.22, 0.21, 0.25);',
    '    lc = mix(lc, mix(lc*0.85, anth, 0.75), line*(0.12 + 0.75*pig*brk));',
    '    float near = 1.0 - smoothstep(0.0, 0.16, e);',
    '    float dts = smoothstep(0.78, 0.9, t2)*tband(fw*0.5)*(0.35 + 0.65*near);',
    '    lc = mix(lc, anth, dts*pig*0.85);',
    '    col = lc*(0.96 + 0.06*f4); h = 0.05*smoothstep(0.0, 0.2, e)*tband(ew*4.0) + 0.035*f4; rough = 0.45; coat = 0.8;',
    '  }',
    '  else if (k < 7.5) {',
    '    col = vec3(0.88, 0.78, 0.72)*(0.92 + 0.1*f1);',
    '    float t = dot(p - uCtr, uAxis);',
    '    float rr = 0.5 + 0.5*sin(t*6.2832/4.2);',
    '    float mask = uRing*smoothstep(-6.5, -3.0, p.z - uCtr.z)*tband(fw*0.3);',
    '    float ring = smoothstep(0.3, 0.8, rr)*mask;',
    '    col *= 1.0 + 0.1*ring; h = 0.9*ring; rough = 0.45; coat = 0.55;',
    '  }',
    '  else if (k < 8.5) { col = vec3(0.80, 0.86, 0.88)*(0.94 + 0.08*f1); h = 0.05*f1; rough = 0.28; coat = 0.9; }',
    '  else if (k < 9.5) {',
    '    float pits = (1.0 - smoothstep(0.05, 0.2, w.x))*tband(fw*0.9);',
    '    col = vec3(0.86, 0.80, 0.66)*(0.9 + 0.12*f1)*(1.0 - 0.25*pits); h = -0.15*pits; rough = 0.7; coat = 0.1;',
    '  }',
    '  else if (k < 10.5) { col = vec3(0.70, 0.44, 0.40)*(0.85 + 0.25*mix(0.5, t1, tband(fw*0.7))); h = 0.2*t1*tband(fw*0.7); rough = 0.5; coat = 0.5; }',
    '  else if (k < 11.5) {',
    '    float lob = smoothstep(0.0, 0.3, w.y - w.x);',
    '    col = mix(vec3(0.78, 0.58, 0.42), vec3(0.92, 0.76, 0.52), lob)*(0.95 + 0.08*f1); h = 0.5*lob*tband(fw*0.25); rough = 0.5; coat = 0.5;',
    '  }',
    '  else if (k < 12.5) { col = vec3(0.92, 0.84, 0.56)*(0.9 + 0.12*t1); rough = 0.45; coat = 0.5; }',
    '  else if (k < 13.5) {',
    '    float ten = 1.0 - smoothstep(32.0, 55.0, dr + 12.0*f1);',
    '    vec3 mus = vec3(0.55, 0.22, 0.20)*(0.8 + 0.3*t1);',
    '    vec3 tnd = vec3(0.86, 0.85, 0.80)*(0.95 + 0.08*t2);',
    '    col = mix(mus, tnd, ten); h = 0.25*t1*(1.0 - ten); rough = mix(0.5, 0.3, ten); coat = mix(0.4, 0.8, ten);',
    '  }',
    '  else if (k < 14.5) { col = base*(0.95 + 0.06*f1)*(0.97 + 0.05*t1*tband(fw*0.5)); h = 0.04*f1; rough = 0.3; coat = 1.0; }',
    '  else { col = base; h = 0.0; rough = 0.4; coat = 0.6; }',
    '}',
    'vec3 tBump(vec3 sp, vec3 n, float hh){',
    '  vec3 dx = dFdx(sp); vec3 dy = dFdy(sp);',
    '  vec3 r1 = cross(dy, n); vec3 r2 = cross(n, dx);',
    '  float det = dot(dx, r1)*(gl_FrontFacing ? 1.0 : -1.0);',
    '  vec3 g = sign(det)*(dFdx(hh)*r1 + dFdy(hh)*r2);',
    '  return normalize(abs(det)*n - g);',
    '}'
  ].join('\n'); Shaders.GLSL_TISSUE = GLSL_TISSUE;

  // 切面（背面）着色：不依赖导数，WebGL1 也能编译
  var GLSL_CUT = [
    'vec3 tcut(vec3 p, vec3 base){',
    '  vec3 r = base;',
    '  if (uKind > 15.5) { float s = tvn(tAniso(p, 1.1, 0.05)); r = vec3(0.52, 0.17, 0.15)*(0.78 + 0.28*s); }',
    '  else if (uKind < 1.5 || (uKind > 2.5 && uKind < 3.5)) { float s = tvn(tAniso(p, 0.9, 0.1)); float s2 = tvn(p*0.15);',
    '    r = vec3(0.45, 0.13, 0.12)*(0.72 + 0.3*s + 0.12*s2); }',
    '  else if (uKind > 5.5 && uKind < 6.5) { vec2 w = twor(p*1.1, 1); vec2 w2 = twor(p*0.12, 1);',
    '    vec3 c = vec3(0.80, 0.46, 0.45)*(0.62 + 0.38*smoothstep(0.0, 0.45, w.x));',
    '    r = mix(c, vec3(0.30, 0.24, 0.27), 0.35*(1.0 - smoothstep(0.0, 0.06, w2.y - w2.x))); }',
    '  else if (uKind > 8.5 && uKind < 9.5) { vec2 w = twor(p*0.6, 1); r = mix(vec3(0.66, 0.38, 0.30), vec3(0.92, 0.87, 0.74), smoothstep(0.04, 0.16, w.y - w.x)); }',
    '  else if (uKind > 7.5 && uKind < 8.5) { r = vec3(0.76, 0.84, 0.87)*(0.95 + 0.06*tvn(p*0.5)); }',
    '  else if (uKind > 1.5 && uKind < 2.5) { r = vec3(0.86, 0.80, 0.66); }',
    '  return r;',
    '}'
  ].join('\n'); Shaders.GLSL_CUT = GLSL_CUT;

  var GHOST_F = 'diffuseColor.a *= mix(1.0, 0.4 + 3.2*pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 2.0), uGhost);'; Shaders.GHOST_F = GHOST_F;
  var VDECL = 'attribute float aOut; attribute float aFat; varying vec3 vObj; varying float vOut; varying float vFat;'; Shaders.VDECL = VDECL;
  var VMAIN = 'vObj = position; vOut = aOut; vFat = aFat;'; Shaders.VMAIN = VMAIN;
  // 软组织的次表面散射近似：光在明暗交界处"渗"进阴影一侧，并带上组织本身的颜色（肌肉偏红、脂肪偏黄）
  var LIGHTS_SSS = THREE.ShaderChunk.lights_physical_pars_fragment
    .replace('float dotNL = saturate( dot( geometry.normal, directLight.direction ) );',
      'float dotNLraw = dot( geometry.normal, directLight.direction );\n\tfloat dotNL = saturate( dotNLraw );')
    .replace('reflectedLight.directDiffuse += ( 1.0 - clearcoatDHR ) * irradiance * BRDF_Diffuse_Lambert( material.diffuseColor );',
      'reflectedLight.directDiffuse += ( 1.0 - clearcoatDHR ) * irradiance * BRDF_Diffuse_Lambert( material.diffuseColor );\n' +
      '\t{ float wrapNL = saturate( ( dotNLraw + uWrap ) / ( 1.0 + uWrap ) );\n' +
      '\t  vec3 sss = max( wrapNL - dotNL, 0.0 ) * directLight.color * uScatter;\n' +
      '#ifndef PHYSICALLY_CORRECT_LIGHTS\n\t  sss *= PI;\n#endif\n' +
      '\t  reflectedLight.directDiffuse += ( 1.0 - clearcoatDHR ) * sss * BRDF_Diffuse_Lambert( material.diffuseColor ); }'); Shaders.LIGHTS_SSS = LIGHTS_SSS;
  var SSS_OK = LIGHTS_SSS.indexOf('uScatter') > 0; Shaders.SSS_OK = SSS_OK;
  var LIGHTS_BEGIN = THREE.ShaderChunk.lights_fragment_begin.split('all( bvec2( directLight.visible, receiveShadow ) )').join('all( bvec3( directLight.visible, receiveShadow, uShadowLive > 0.5 ) )'); Shaders.LIGHTS_BEGIN = LIGHTS_BEGIN;
  function patchPhysical(shader) {
    var u = this.userData.u;
    shader.uniforms.uTex = TEX; shader.uniforms.uOct = OCT; shader.uniforms.uShadowLive = SHADOW_LIVE; shader.uniforms.uGhost = this.userData.gh || { value: 0 };
    Object.keys(u).forEach(function (k) { shader.uniforms[k] = u[k]; });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + VDECL)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VMAIN);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uWrap; uniform vec3 uScatter; uniform float uRim; uniform float uShadowLive; uniform float uGhost;\n' + GLSL_COMMON + '\n' + GLSL_TISSUE)
      .replace('#include <lights_fragment_begin>', LIGHTS_BEGIN)
      .replace('#include <lights_physical_pars_fragment>', SSS_OK ? LIGHTS_SSS : '#include <lights_physical_pars_fragment>')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
        'totalEmissiveRadiance += uScatter * diffuseColor.rgb * pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 3.0) * uRim;')
      .replace('#include <color_fragment>', '#include <color_fragment>\nvec3 tCol; float tH; float tR; float tC;\nfloat tFw = max(length(fwidth(vObj)), 1e-4);\ntissue(vObj, diffuseColor.rgb, tFw, tCol, tH, tR, tC);\ndiffuseColor.rgb = mix(diffuseColor.rgb, tCol, uTex);')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, tR, uTex);')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(mix(normal, tBump(-vViewPosition, normal, tH), uTex));\n' + GHOST_F)
      .replace('#include <lights_physical_fragment>', this.isMeshPhysicalMaterial ? '#include <lights_physical_fragment>\nmaterial.clearcoat = saturate(mix(material.clearcoat, tC, uTex));' : '#include <lights_physical_fragment>');
  }
  function patchCut(shader) {
    var u = this.userData.u;
    shader.uniforms.uTex = TEX; shader.uniforms.uOct = OCT;
    Object.keys(u).forEach(function (k) { shader.uniforms[k] = u[k]; });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + VDECL)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VMAIN);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_COMMON + '\n' + GLSL_CUT)
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, tcut(vObj, diffuseColor.rgb), uTex);');
  }
});
