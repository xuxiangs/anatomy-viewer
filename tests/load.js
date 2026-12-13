'use strict';
const fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'src', 'web');
const THREE = require(path.join(WEB, 'vendor', 'three.min.js'));
if (!THREE.OrbitControls) THREE.OrbitControls = function () {};

const FILES = {};
fs.readdirSync(path.join(WEB, 'app')).filter(f => /^\d+-.*\.js$/.test(f) && f !== '00-core.js').sort()
  .forEach(f => { FILES[f.replace(/^\d+-|\.js$/g, '')] = path.join('app', f); });
const ORDER = Object.keys(FILES);
ORDER.splice(ORDER.indexOf('structures') + 1, 0, 'shaders');
FILES.shaders = 'shaders.js';
const FIXTURES = { __META__: {}, __SPECS__: [], __STEPS__: [], __CHUNKS__: {}, __REGIONS__: [], __BODYG__: [], __MOTIONS__: [] };

function element() {
  const own = { style: {}, dataset: {}, children: [], hidden: false, value: '', textContent: '', innerHTML: '' };
  return new Proxy(function () {}, {
    get(t, k) { if (typeof k === 'symbol') return undefined; if (!(k in own)) own[k] = element(); return own[k]; },
    set(t, k, v) { own[k] = v; return true; },
    has() { return true; },
    apply() { return element(); }
  });
}

function source(mod) { return fs.readFileSync(path.join(WEB, FILES[mod]), 'utf8'); }

function load(mods, options) {
  const o = options || {}, fixtures = Object.assign({}, FIXTURES);
  Object.keys(o.fixtures || {}).forEach(k => { fixtures['__' + k + '__'] = o.fixtures[k]; });
  let code = "'use strict';\n" + fs.readFileSync(path.join(WEB, 'app', '00-core.js'), 'utf8');
  code += 'Object.keys(__stubs).forEach(function (k) { AV[k] = __stubs[k]; });\n';
  ORDER.filter(m => mods.indexOf(m) >= 0).forEach(m => {
    let text = source(m);
    const extra = ((o.expose || {})[m] || []).map(n => "  AV.use('" + m + "')." + n + ' = ' + n + ';\n').join('');
    const end = text.lastIndexOf('});');
    text = text.slice(0, end) + extra + text.slice(end);
    Object.keys(fixtures).forEach(k => { text = text.split(k).join(JSON.stringify(fixtures[k])); });
    code += text;
  });
  mods.forEach(m => { if (!FILES[m]) throw new Error('no such module: ' + m); });
  const els = {};
  const doc = { getElementById: id => els[id] || (els[id] = element()), createElement: () => element(), createElementNS: () => element(), createTextNode: () => element(),
    querySelectorAll: () => [], addEventListener() {}, head: element(), title: '' };
  const win = Object.assign({ THREE, innerWidth: 1440, innerHeight: 900, devicePixelRatio: 1, addEventListener() {}, matchMedia: () => ({ matches: false }) }, o.window);
  const location = o.location || { hash: '' };
  const storage = { getItem: () => null, setItem() {} };
  const run = new Function('window', 'document', 'THREE', 'localStorage', 'location', 'matchMedia', 'requestAnimationFrame', 'setTimeout', 'clearTimeout', '__stubs', code + '\nreturn AV;');
  const AV = run(win, o.document || doc, THREE, storage, location, win.matchMedia, function () {}, function () { return 0; }, function () {}, o.stubs || {});
  AV.elements = els;
  return AV;
}

module.exports = { load, source, element, THREE, ORDER, FILES, WEB };
