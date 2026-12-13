AV.module('motion', function () {
  // ---------- 关节动作演示：按到关节的距离平滑过渡地转动骨、肌和皮肤，主动肌红色、拮抗肌蓝色 ----------
  'use strict';
  var $ = AV.$, Specimen = AV.use('specimen'), State = AV.use('state');
  var MOTIONS = __MOTIONS__, MO = {}, motion = null;
  MOTIONS.forEach(function (m) { MO[m.id] = m; });
  function motionStart(key) {
    var m = MO[key]; if (!m) return;
    var c = new THREE.Vector3().fromArray(m.c), ax = new THREE.Vector3().fromArray(m.axis).normalize(), dir = new THREE.Vector3().fromArray(m.dir).normalize();
    var lo = m.box[0], hi = m.box[1], list = [], set = {};
    Specimen.order.forEach(function (id) {
      var p = Specimen.parts[id]; if (p.state === 'h' || m.fixed.indexOf(id) >= 0) return;
      var q = p.center; if (q.x < lo[0] || q.y < lo[1] || q.z < lo[2] || q.x > hi[0] || q.y > hi[1] || q.z > hi[2]) return;
      if (p.useHi || p.useSub) { p.front.geometry = p.geoLo; if (p.back) p.back.geometry = p.geoLo; p.useHi = false; p.useSub = false; }
      var g = p.front.geometry, pos = g.attributes.position.array, nor = g.attributes.normal.array, n = pos.length / 3, w = new Float32Array(n);
      for (var i = 0; i < n; i++) {
        var s = (pos[3 * i] - c.x) * dir.x + (pos[3 * i + 1] - c.y) * dir.y + (pos[3 * i + 2] - c.z) * dir.z;
        if (m.L < 0) w[i] = Math.max(0, Math.min(1, (s - m.L / 2) / -m.L));
        else { var t = Math.max(0, Math.min(1, (s + m.L) / (2 * m.L))); w[i] = t * t * (3 - 2 * t); }
      }
      var any = false; for (i = 0; i < n; i++) if (w[i] > 0.001) { any = true; break; }
      if (!any) return;
      p.front.frustumCulled = false;
      list.push({ id: id, p: p, g: g, base: pos.slice(), nb: nor.slice(), w: w }); set[id] = 1;
    });
    var role = {}; m.ago.forEach(function (k) { role[k] = 1; }); m.ant.forEach(function (k) { role[k] = -1; });
    motion = { m: m, c: c, ax: ax, list: list, set: set, role: role, t0: performance.now(), playing: true, phi: 0 };
    AV.emit('rebatch');
    $('mo-txt').textContent = m.name + '：' + m.text; $('mo-row').hidden = false; $('mo-play').textContent = '暂停';
  }
  function motionApply(phi) {
    var M = motion, m = M.m, ang = THREE.MathUtils.degToRad(m.amp) * (m.neg + (1 - m.neg) * phi);
    var c = M.c, k = M.ax, kx = k.x, ky = k.y, kz = k.z;
    M.list.forEach(function (e) {
      var pos = e.g.attributes.position.array, nor = e.g.attributes.normal.array, b = e.base, nb = e.nb, w = e.w, n = w.length;
      for (var i = 0; i < n; i++) {
        var t = ang * w[i], j = 3 * i;
        if (Math.abs(t) < 1e-5) { pos[j] = b[j]; pos[j + 1] = b[j + 1]; pos[j + 2] = b[j + 2]; nor[j] = nb[j]; nor[j + 1] = nb[j + 1]; nor[j + 2] = nb[j + 2]; continue; }
        var co = Math.cos(t), si = Math.sin(t), oc = 1 - co;
        var vx = b[j] - c.x, vy = b[j + 1] - c.y, vz = b[j + 2] - c.z, d = kx * vx + ky * vy + kz * vz;
        pos[j] = c.x + vx * co + (ky * vz - kz * vy) * si + kx * d * oc;
        pos[j + 1] = c.y + vy * co + (kz * vx - kx * vz) * si + ky * d * oc;
        pos[j + 2] = c.z + vz * co + (kx * vy - ky * vx) * si + kz * d * oc;
        vx = nb[j]; vy = nb[j + 1]; vz = nb[j + 2]; d = kx * vx + ky * vy + kz * vz;
        nor[j] = vx * co + (ky * vz - kz * vy) * si + kx * d * oc;
        nor[j + 1] = vy * co + (kz * vx - kx * vz) * si + ky * d * oc;
        nor[j + 2] = vz * co + (kx * vy - ky * vx) * si + kz * d * oc;
      }
      e.g.attributes.position.needsUpdate = true; e.g.attributes.normal.needsUpdate = true;
    });
    // contracting group red, stretched group blue (the two swap when the motion reverses past neutral)
    var sgn = ang >= 0 ? 1 : -1, a = Math.min(1, Math.abs(ang) / THREE.MathUtils.degToRad(m.amp * 0.5));
    Object.keys(M.role).forEach(function (id) {
      var p = Specimen.parts[id]; if (!p || p.state === 'h') return;
      var r = M.role[id] * sgn, mt = p.front.material;
      mt.emissive.setHex(r > 0 ? 0xd0281e : 0x1f5fd0); mt.emissiveIntensity = 0.25 + 0.6 * a;
    });
    M.phi = phi; AV.emit('content'); AV.redraw(2);
  }
  function motionFrame(now) {
    if (!motion || !motion.playing) return;
    var T = 3600, phi = (1 - Math.cos(2 * Math.PI * ((now - motion.t0) % T) / T)) / 2;
    motionApply(phi); $('mo-pos').value = phi;
  }
  function motionStop() {
    var M = motion; motion = null; AV.emit('rebatch');
    M.list.forEach(function (e) {
      e.g.attributes.position.array.set(e.base); e.g.attributes.normal.array.set(e.nb);
      e.g.attributes.position.needsUpdate = true; e.g.attributes.normal.needsUpdate = true; e.p.front.frustumCulled = true;
    });
    Object.keys(M.role).forEach(function (id) { if (Specimen.parts[id]) State.paint(id); });
    $('mo-row').hidden = true; AV.redraw();
  }
  $('mo-play').onclick = function () {
    if (!motion) return;
    motion.playing = !motion.playing; $('mo-play').textContent = motion.playing ? '暂停' : '播放';
    if (motion.playing) motion.t0 = performance.now() - Math.acos(1 - 2 * motion.phi) / (2 * Math.PI) * 3600;
  };
  $('mo-pos').oninput = function (e) { if (!motion) return; motion.playing = false; $('mo-play').textContent = '播放'; motionApply(Number(e.target.value)); };

  AV.on('loose', function (p) { return !!(motion && (motion.set[p.id] || motion.role[p.id])); });
  AV.on('frame', motionFrame);
  AV.on('busy', function () { return !!(motion && motion.playing); });
  AV.on('hold', function (id) { return !!(motion && motion.set[id]); });
  AV.on('inspect', function () { if (motion) motionStop(); });
  AV.on('leave', function (s, ready) {
    if (motion) motionStop();
    ready.then(function (ok) { if (ok && s.motion && !motion) motionStart(s.motion); });
  });
});
