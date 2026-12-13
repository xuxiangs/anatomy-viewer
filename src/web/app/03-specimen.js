AV.module('specimen', function (Specimen) {
  // ---------- 标本 ----------
  'use strict';
  var Structures = AV.use('structures');
  Specimen.meta = meta; Specimen.hex = hex; Specimen.makeGeo = makeGeo;
  Specimen.spec = null; Specimen.man = null; Specimen.parts = {}; Specimen.order = []; Specimen.fronts = [];
  Specimen.SCHEM = {}; Specimen.PINS = {};
  var AXIS = new THREE.Vector3(0.659, -0.518, 0.546).normalize(), UP = new THREE.Vector3(0, 1, 0); Specimen.AXIS = AXIS; Specimen.UP = UP;
  function meta(id) {
    var m = Structures.META[id] || { zh: id, en: '', d: '' }, o = Specimen.spec && Specimen.spec.over && Specimen.spec.over[id];
    if (!o) return m;
    return { zh: o.zh || m.zh, en: o.en || m.en, d: o.d || m.d };
  }
  function hex(n) { return '#' + ('000000' + n.toString(16)).slice(-6); }
  function makeGeo(m, buf, p) {
    var w = p.w, b = w.b, idx = p.big ? new Uint32Array(buf, p.io, p.ni) : new Uint16Array(buf, p.io, p.ni);
    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(w.pos, 3));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));
    var ao, af;
    if (p.ao !== undefined) { ao = new Uint8Array(buf, p.ao, p.nv); af = new Uint8Array(buf, p.af, p.nv); }
    else { ao = new Uint8Array(p.nv); ao.fill(255); af = new Uint8Array(p.nv); }
    geo.setAttribute('aOut', new THREE.BufferAttribute(ao, 1, true));
    geo.setAttribute('aFat', new THREE.BufferAttribute(af, 1, true));
    geo.setAttribute('normal', new THREE.BufferAttribute(w.nor, 3));
    geo.boundingBox = new THREE.Box3(new THREE.Vector3(b[0], b[1], b[2]), new THREE.Vector3(b[3], b[4], b[5]));
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(b[6], b[7], b[8]), b[9]);
    return geo;
  }
});
