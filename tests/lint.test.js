'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs'), path = require('path');
const { source, ORDER, WEB } = require('./load.js');

let acorn = null;
try { acorn = require('acorn'); } catch (e) {}

const GLOBALS = new Set(('AV THREE window document location localStorage performance fetch atob self undefined Infinity isFinite parseFloat parseInt ' +
  'setTimeout clearTimeout requestAnimationFrame matchMedia Math Number String Object Array Error Promise Map Set ArrayBuffer Float32Array Float64Array ' +
  'Int32Array Uint8Array Uint16Array Uint32Array Blob Response URL Worker DecompressionStream ResizeObserver Path2D JSON ' +
  '__META__ __SPECS__ __STEPS__ __CHUNKS__ __REGIONS__ __BODYG__ __MOTIONS__').split(' '));

function freeNames(code) {
  const ast = acorn.parse(code, { ecmaVersion: 2020 }), free = new Map(), odd = [];
  function scopeOf(fn, parent) {
    const s = { names: new Set(), parent };
    if (fn) {
      if (fn.type === 'FunctionExpression' && fn.id) s.names.add(fn.id.name);
      fn.params.forEach(p => s.names.add(p.name));
      hoist(fn.body, s, true);
    }
    return s;
  }
  function each(node, f) {
    for (const k in node) {
      if (k === 'type' || k === 'start' || k === 'end') continue;
      const v = node[k];
      if (Array.isArray(v)) v.forEach(c => c && typeof c.type === 'string' && f(c)); else if (v && typeof v.type === 'string') f(v);
    }
  }
  function hoist(node, s, root) {
    if (!root && node.type === 'FunctionDeclaration') { s.names.add(node.id.name); return; }
    if (!root && node.type === 'FunctionExpression') return;
    if (node.type === 'VariableDeclaration') { if (node.kind !== 'var') odd.push(node.kind); node.declarations.forEach(d => s.names.add(d.id.name)); }
    if (node.type === 'ArrowFunctionExpression' || node.type === 'ClassDeclaration') odd.push(node.type);
    each(node, c => hoist(c, s, false));
  }
  function use(id, s) { for (let x = s; x; x = x.parent) if (x.names.has(id.name)) return; free.set(id.name, id.start); }
  function walk(node, s) {
    switch (node.type) {
      case 'FunctionDeclaration': case 'FunctionExpression': walk(node.body, scopeOf(node, s)); return;
      case 'CatchClause': { const c = { names: new Set(node.param ? [node.param.name] : []), parent: s }; walk(node.body, c); return; }
      case 'VariableDeclarator': if (node.init) walk(node.init, s); return;
      case 'Identifier': use(node, s); return;
      case 'MemberExpression': walk(node.object, s); if (node.computed) walk(node.property, s); return;
      case 'Property': if (node.computed) walk(node.key, s); walk(node.value, s); return;
      case 'LabeledStatement': walk(node.body, s); return;
      case 'BreakStatement': case 'ContinueStatement': return;
    }
    each(node, c => walk(c, s));
  }
  const top = scopeOf(null, null);
  hoist(ast, top, true);
  walk(ast, top);
  return { free, odd };
}

const files = ORDER.map(m => ({ name: m, text: source(m) })).concat([{ name: 'hooks', text: fs.readFileSync(path.join(WEB, 'test-hooks.js'), 'utf8') }]);

test('modules only use their own names, their imports and browser globals', { skip: !acorn && '可选检查：先运行 npm install --no-save acorn' }, () => {
  files.forEach(f => {
    const r = freeNames(f.text);
    assert.deepEqual(r.odd, [], f.name + ': 页面代码保持 var 和函数声明');
    const unknown = [...r.free.keys()].filter(n => !GLOBALS.has(n));
    assert.deepEqual(unknown, [], f.name + ': 这些名字没有声明，是不是漏了模块名（例如 Render.invalidate）');
  });
});

test('every module file is one AV.module call named after its file', () => {
  files.forEach(f => {
    assert.ok(f.text.startsWith("AV.module('" + f.name + "', function ("), f.name);
    assert.ok(f.text.trimEnd().endsWith('});'), f.name);
    const uses = [...f.text.matchAll(/([A-Za-z_$][\w$]*) = AV\.use\('([^']*)'\)/g)];
    uses.forEach(u => {
      assert.ok(ORDER.indexOf(u[2]) >= 0, f.name + ' imports an unknown module ' + u[2]);
      assert.equal(u[1], u[2][0].toUpperCase() + u[2].slice(1), f.name + ': import name for ' + u[2]);
    });
  });
});

test('the interface table in docs/architecture.md lists exactly what each module exports', () => {
  const doc = fs.readFileSync(path.join(WEB, '..', '..', 'docs', 'architecture.md'), 'utf8');
  const sec = doc.slice(doc.indexOf('### 各模块的接口'), doc.indexOf('### 测试')), names = t => new Set([...t.matchAll(/`([\w$]+)`/g)].map(m => m[1]));
  const hookOnly = {}, hookLine = sec.split('\n').find(l => l.startsWith('下面这些导出只有')) || '';
  [...hookLine.matchAll(/`(\w+)`：((?:`[\w$]+`、?)+)/g)].forEach(m => { hookOnly[m[1]] = names(m[2]); });
  const rows = sec.split('\n').filter(l => l.startsWith('| `'));
  assert.equal(rows.length, ORDER.length);
  rows.forEach(row => {
    const c = row.split('|').map(x => x.trim()), mod = c[1].replace(/`/g, ''), me = mod[0].toUpperCase() + mod.slice(1);
    const listed = new Set([...names(c[4] + c[5]), ...(hookOnly[mod] || [])]);
    const actual = new Set([...source(mod).matchAll(new RegExp(String.raw`(?<![\w$.])${me}\.([A-Za-z_$][\w$]*)\s*=(?!=)`, 'g'))].map(m => m[1]));
    assert.deepEqual([...listed].sort(), [...actual].sort(), mod + ': 接口表和代码里的导出不一致');
  });
});
