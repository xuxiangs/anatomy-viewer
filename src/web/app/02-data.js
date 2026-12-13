AV.module('data', function (Data) {
  // ---------- 数据 ----------
  'use strict';
  Data.wk = wk; Data.fetchChunk = fetchChunk;
  function decode(b64) {
    var raw = atob(b64.replace(/\s+/g, '')), buf = new ArrayBuffer(raw.length), u8 = new Uint8Array(buf);
    for (var i = 0; i < raw.length; i++) u8[i] = raw.charCodeAt(i);
    return buf;
  }
  var DATA = {}; Data.DATA = DATA;
  // 数据分两份：清单（JSON）和二进制网格（.bin），直接读成 ArrayBuffer，不再经过 base64
  // 网格数据经过排序、差分、按字节分层后再 gzip 压缩；这里解压并还原
  function gunzip(ab) {
    if (typeof DecompressionStream === 'undefined') return Promise.reject(new Error('这个浏览器不支持解压数据（需要 Chrome 80、Safari 16.4、Firefox 113 或更新版本）'));
    return new Response(new Blob([ab]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }
  function unfilter(m, buf) {
    var u8 = new Uint8Array(buf);
    m.parts.forEach(function (p) {
      var n = p.nv, o = p.vo, t = u8.slice(o, o + n * 6), q = new Uint16Array(buf, o, n * 3), x = 0, y = 0, z = 0, i;
      for (i = 0; i < n; i++) {
        x = (x + (t[i] | (t[n + i] << 8))) & 0xffff; y = (y + (t[2 * n + i] | (t[3 * n + i] << 8))) & 0xffff; z = (z + (t[4 * n + i] | (t[5 * n + i] << 8))) & 0xffff;
        q[3 * i] = x; q[3 * i + 1] = y; q[3 * i + 2] = z;
      }
      var ni = p.ni, oi = p.io, acc = 0;
      if (p.big) {
        var tb = u8.slice(oi, oi + ni * 4), I4 = new Uint32Array(buf, oi, ni);
        for (i = 0; i < ni; i++) { acc = (acc + ((tb[i] | (tb[ni + i] << 8) | (tb[2 * ni + i] << 16) | (tb[3 * ni + i] << 24)) >>> 0)) >>> 0; I4[i] = acc; }
      } else {
        var ts = u8.slice(oi, oi + ni * 2), I2 = new Uint16Array(buf, oi, ni);
        for (i = 0; i < ni; i++) { acc = (acc + (ts[i] | (ts[ni + i] << 8))) & 0xffff; I2[i] = acc; }
      }
    });
    return buf;
  }
  function meshData(m, buf) {
    function norm(x, y, z) { var s = 1 / (Math.sqrt(x * x + y * y + z * z) || 1); return [x * s, y * s, z * s]; }
    var nvt = 0; m.parts.forEach(function (p) { nvt += p.nv; });
    var P = new Float32Array(nvt * 3), N = new Float32Array(nvt * 3), B = new Float64Array(m.parts.length * 13), off = 0;
    m.parts.forEach(function (p, j) {
      var n = p.nv, q = new Uint16Array(buf, p.vo, n * 3), pos = P.subarray(off * 3, (off + n) * 3), nor = N.subarray(off * 3, (off + n) * 3), i, k;
      for (k = 0; k < q.length; k++) pos[k] = q[k] / 65535 * m.ext + m.min[k % 3];
      var idx = p.big ? new Uint32Array(buf, p.io, p.ni) : new Uint16Array(buf, p.io, p.ni);
      for (i = 0; i < idx.length; i += 3) {
        var a = idx[i] * 3, b = idx[i + 1] * 3, c = idx[i + 2] * 3;
        var ux = pos[c] - pos[b], uy = pos[c + 1] - pos[b + 1], uz = pos[c + 2] - pos[b + 2], vx = pos[a] - pos[b], vy = pos[a + 1] - pos[b + 1], vz = pos[a + 2] - pos[b + 2];
        var nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        var ax = nor[a] + nx, ay = nor[a + 1] + ny, az = nor[a + 2] + nz, bx = nor[b] + nx, by = nor[b + 1] + ny, bz = nor[b + 2] + nz, cx = nor[c] + nx, cy = nor[c + 1] + ny, cz = nor[c + 2] + nz;
        nor[a] = ax; nor[a + 1] = ay; nor[a + 2] = az; nor[b] = bx; nor[b + 1] = by; nor[b + 2] = bz; nor[c] = cx; nor[c + 1] = cy; nor[c + 2] = cz;
      }
      for (i = 0; i < nor.length; i += 3) { var u = norm(nor[i], nor[i + 1], nor[i + 2]); nor[i] = u[0]; nor[i + 1] = u[1]; nor[i + 2] = u[2]; }
      var lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
      for (i = 0; i < n; i++) for (k = 0; k < 3; k++) { var t = pos[3 * i + k]; if (t < lo[k]) lo[k] = t; if (t > hi[k]) hi[k] = t; }
      var ctr = [(lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5], r2 = 0;
      for (i = 0; i < n; i++) { var dx = ctr[0] - pos[3 * i], dy = ctr[1] - pos[3 * i + 1], dz = ctr[2] - pos[3 * i + 2]; r2 = Math.max(r2, dx * dx + dy * dy + dz * dz); }
      var st = Math.max(1, Math.floor(n / 1500)), mc = [0, 0, 0], mm = 0, C = [0, 0, 0, 0, 0, 0, 0, 0, 0];
      for (i = 0; i < n; i += st) { mc[0] += pos[3 * i]; mc[1] += pos[3 * i + 1]; mc[2] += pos[3 * i + 2]; mm++; }
      mc = mc.map(function (v) { return v / mm; });
      for (i = 0; i < n; i += st) {
        var d = [pos[3 * i] - mc[0], pos[3 * i + 1] - mc[1], pos[3 * i + 2] - mc[2]];
        for (var r = 0; r < 3; r++) for (k = 0; k < 3; k++) C[3 * r + k] += d[r] * d[k];
      }
      var e = norm(0.3, 1, 0.2);
      for (var it = 0; it < 24; it++) e = norm(C[0] * e[0] + C[1] * e[1] + C[2] * e[2], C[3] * e[0] + C[4] * e[1] + C[5] * e[2], C[6] * e[0] + C[7] * e[1] + C[8] * e[2]);
      B.set([lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], ctr[0], ctr[1], ctr[2], Math.sqrt(r2), e[0], e[1], e[2]], j * 13);
      off += n;
    });
    return { P: P, N: N, B: B };
  }
  function refine(P, I, A, F, lv) {
    var i, k, a, b, c, nx, ny, nz, nl;
    for (var L = 0; L < lv; L++) {
      var nv = P.length / 3, nt = I.length / 3, N = new Float32Array(nv * 3);
      for (i = 0; i < I.length; i += 3) {
        a = I[i] * 3; b = I[i + 1] * 3; c = I[i + 2] * 3;
        var e1x = P[b] - P[a], e1y = P[b + 1] - P[a + 1], e1z = P[b + 2] - P[a + 2], e2x = P[c] - P[a], e2y = P[c + 1] - P[a + 1], e2z = P[c + 2] - P[a + 2];
        var e3x = P[c] - P[b], e3y = P[c + 1] - P[b + 1], e3z = P[c + 2] - P[b + 2];
        nx = e1y * e2z - e1z * e2y; ny = e1z * e2x - e1x * e2z; nz = e1x * e2y - e1y * e2x; nl = Math.sqrt(nx * nx + ny * ny + nz * nz);
        if (!nl) continue;
        var l1 = Math.sqrt(e1x * e1x + e1y * e1y + e1z * e1z), l2 = Math.sqrt(e2x * e2x + e2y * e2y + e2z * e2z), l3 = Math.sqrt(e3x * e3x + e3y * e3y + e3z * e3z);
        var wa = Math.acos(Math.max(-1, Math.min(1, (e1x * e2x + e1y * e2y + e1z * e2z) / (l1 * l2)))), wb = Math.acos(Math.max(-1, Math.min(1, -(e1x * e3x + e1y * e3y + e1z * e3z) / (l1 * l3)))), wc = Math.PI - wa - wb;
        nx /= nl; ny /= nl; nz /= nl;
        N[a] += nx * wa; N[a + 1] += ny * wa; N[a + 2] += nz * wa; N[b] += nx * wb; N[b + 1] += ny * wb; N[b + 2] += nz * wb; N[c] += nx * wc; N[c + 1] += ny * wc; N[c + 2] += nz * wc;
      }
      for (i = 0; i < N.length; i += 3) { nl = 1 / (Math.sqrt(N[i] * N[i] + N[i + 1] * N[i + 1] + N[i + 2] * N[i + 2]) || 1); N[i] *= nl; N[i + 1] *= nl; N[i + 2] *= nl; }
      var Q = new Float32Array((nv + nt * 3) * 3), A2 = new Uint8Array(nv + nt * 3), F2 = new Uint8Array(nv + nt * 3), J = new Uint32Array(nt * 12), map = new Map(), n = nv;
      Q.set(P); A2.set(A); F2.set(F);
      var mid = function (u, v) {
        var key = u < v ? u * 4194304 + v : v * 4194304 + u, m = map.get(key);
        if (m !== undefined) return m;
        var p = u * 3, q = v * 3, dx = P[q] - P[p], dy = P[q + 1] - P[p + 1], dz = P[q + 2] - P[p + 2];
        var w1 = dx * N[p] + dy * N[p + 1] + dz * N[p + 2], w2 = -(dx * N[q] + dy * N[q + 1] + dz * N[q + 2]);
        var ox = -(w1 * N[p] + w2 * N[q]) / 8, oy = -(w1 * N[p + 1] + w2 * N[q + 1]) / 8, oz = -(w1 * N[p + 2] + w2 * N[q + 2]) / 8;
        var ol = Math.sqrt(ox * ox + oy * oy + oz * oz), lim = 0.25 * Math.sqrt(dx * dx + dy * dy + dz * dz);
        if (ol > lim) { ol = lim / ol; ox *= ol; oy *= ol; oz *= ol; }
        m = n++; Q[m * 3] = (P[p] + P[q]) / 2 + ox; Q[m * 3 + 1] = (P[p + 1] + P[q + 1]) / 2 + oy; Q[m * 3 + 2] = (P[p + 2] + P[q + 2]) / 2 + oz;
        A2[m] = (A[u] + A[v] + 1) >> 1; F2[m] = (F[u] + F[v] + 1) >> 1;
        map.set(key, m); return m;
      };
      for (i = 0, k = 0; i < I.length; i += 3) {
        var x = I[i], y = I[i + 1], z = I[i + 2], xy = mid(x, y), yz = mid(y, z), zx = mid(z, x);
        J[k++] = x; J[k++] = xy; J[k++] = zx; J[k++] = xy; J[k++] = y; J[k++] = yz; J[k++] = zx; J[k++] = yz; J[k++] = z; J[k++] = xy; J[k++] = yz; J[k++] = zx;
      }
      P = Q.slice(0, n * 3); A = A2.slice(0, n); F = F2.slice(0, n); I = J;
    }
    var M = new Float32Array(P.length), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (i = 0; i < I.length; i += 3) {
      a = I[i] * 3; b = I[i + 1] * 3; c = I[i + 2] * 3;
      var ux = P[c] - P[b], uy = P[c + 1] - P[b + 1], uz = P[c + 2] - P[b + 2], vx = P[a] - P[b], vy = P[a + 1] - P[b + 1], vz = P[a + 2] - P[b + 2];
      nx = uy * vz - uz * vy; ny = uz * vx - ux * vz; nz = ux * vy - uy * vx;
      M[a] += nx; M[a + 1] += ny; M[a + 2] += nz; M[b] += nx; M[b + 1] += ny; M[b + 2] += nz; M[c] += nx; M[c + 1] += ny; M[c + 2] += nz;
    }
    for (i = 0; i < M.length; i += 3) {
      nl = 1 / (Math.sqrt(M[i] * M[i] + M[i + 1] * M[i + 1] + M[i + 2] * M[i + 2]) || 1); M[i] *= nl; M[i + 1] *= nl; M[i + 2] *= nl;
      for (k = 0; k < 3; k++) { if (P[i + k] < lo[k]) lo[k] = P[i + k]; if (P[i + k] > hi[k]) hi[k] = P[i + k]; }
    }
    var ctr = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2], r2 = 0;
    for (i = 0; i < P.length; i += 3) { var gx = P[i] - ctr[0], gy = P[i + 1] - ctr[1], gz = P[i + 2] - ctr[2]; r2 = Math.max(r2, gx * gx + gy * gy + gz * gz); }
    return { P: P, N: M, I: I, A: A, F: F, B: [lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], ctr[0], ctr[1], ctr[2], Math.sqrt(r2)] };
  }
  function workerMain() {
    self.onmessage = function (ev) {
      var d = ev.data;
      if (d.op === 'refine') {
        try { var r = refine(d.P, d.I, d.A, d.F, d.lv); self.postMessage({ id: d.id, P: r.P, N: r.N, I: r.I, A: r.A, F: r.F, B: r.B }, [r.P.buffer, r.N.buffer, r.I.buffer, r.A.buffer, r.F.buffer]); }
        catch (err) { self.postMessage({ id: d.id, error: String((err && err.message) || err) }); }
        return;
      }
      Promise.resolve(typeof d.data === 'string' ? decode(d.data) : d.data)
        .then(function (ab) { return d.m.gz ? gunzip(ab).then(function (raw) { return unfilter(d.m, raw); }) : ab; })
        .then(function (buf) { var g = meshData(d.m, buf); self.postMessage({ id: d.id, buf: buf, P: g.P, N: g.N, B: g.B }, [buf, g.P.buffer, g.N.buffer, g.B.buffer]); })
        .catch(function (err) { self.postMessage({ id: d.id, error: String((err && err.message) || err) }); });
    };
  }
  var WK = { w: null, n: 0, cb: {} }; Data.WK = WK;
  function wk() {
    if (WK.w !== null) return WK.w;
    try {
      var src = "'use strict';\n" + [decode, gunzip, unfilter, meshData, refine, workerMain].join('\n') + '\nworkerMain();';
      WK.w = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
      WK.w.onmessage = function (e) { var f = WK.cb[e.data.id]; delete WK.cb[e.data.id]; if (f) f(e.data); };
      WK.w.onerror = function (e) { if (e && e.preventDefault) e.preventDefault(); var cb = WK.cb; WK.cb = {}; WK.w = false; Object.keys(cb).forEach(function (k) { cb[k]({ error: 'worker' }); }); };
    } catch (e) { WK.w = false; }
    return WK.w;
  }
  function attachMesh(m, g) {
    var o = 0;
    m.parts.forEach(function (p, j) { p.w = { pos: g.P.subarray(3 * o, 3 * (o + p.nv)), nor: g.N.subarray(3 * o, 3 * (o + p.nv)), b: g.B.subarray(13 * j, 13 * j + 13) }; o += p.nv; });
  }
  function decodeChunk(m, data) {
    function here() {
      var ab = typeof data === 'string' ? decode(data) : data;
      return (m.gz ? gunzip(ab).then(function (raw) { return unfilter(m, raw); }) : Promise.resolve(ab))
        .then(function (buf) { attachMesh(m, meshData(m, buf)); return { m: m, buf: buf }; });
    }
    var w = wk();
    if (!w) return here();
    return new Promise(function (res, rej) {
      var id = ++WK.n;
      WK.cb[id] = function (r) { if (r.error) rej(new Error(r.error)); else { attachMesh(m, r); res({ m: m, buf: r.buf }); } };
      w.postMessage({ id: id, m: m, data: data });
    }).catch(here);
  }
  // 本地离线版：数据打包成 data/*.js，用 <script> 加载，双击 index.html 就能打开，不需要本地服务器
  function fetchLocal(base) {
    var key = base.split('/').pop();
    return new Promise(function (res, rej) {
      var sc = document.createElement('script'); sc.src = base + '.js';
      sc.onload = function () { var d = window.__D && window.__D[key]; if (!d) { rej(new Error('missing ' + key)); return; } delete window.__D[key]; sc.remove(); res(d); };
      sc.onerror = function () { rej(new Error('cannot load ' + base)); };
      document.head.appendChild(sc);
    }).then(function (d) { return decodeChunk(d.m, d.b); });
  }
  function readBody(r, onProg) {
    var total = Number(r.headers.get('Content-Length')) || 0;
    if (!onProg || !total || !r.body || !r.body.getReader) return r.arrayBuffer();
    var rd = r.body.getReader(), bufs = [], n = 0;
    function pump() {
      return rd.read().then(function (x) {
        if (x.done) { var out = new Uint8Array(n), o = 0; bufs.forEach(function (b) { out.set(b, o); o += b.length; }); return out.buffer; }
        bufs.push(x.value); n += x.value.length; onProg(Math.min(1, n / total)); return pump();
      });
    }
    return pump();
  }
  function fetchChunk(base, onProg) {
    if (window.OFFLINE) return fetchLocal(base);
    function ok(r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r; }
    return Promise.all([fetch(base + '.m.json').then(ok).then(function (r) { return r.json(); }), fetch(base + '.wasm').then(ok).then(function (r) { return readBody(r, onProg); })])
      .then(function (a) { return decodeChunk(a[0], a[1]); });
  }
  function loadData(sp) {
    if (DATA[sp.key]) return Promise.resolve(DATA[sp.key]);
    return fetchChunk(sp.file).then(function (d) { DATA[sp.key] = d; return d; });
  }

});
