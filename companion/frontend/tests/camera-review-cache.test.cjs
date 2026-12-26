const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

function cache() {
  const files = new Map();
  const localStorage = {
    getItem: key => files.get(key) ?? null,
    removeItem: key => files.delete(key),
    setItem(key, value) {
      if (value.length > 5 * 1024 * 1024) throw Error('QuotaExceededError');
      files.set(key, value);
    },
  };
  const source = fs.readFileSync(path.join(__dirname, '../src/features/review/camReview.ts'), 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
  });
  const review = {};
  vm.runInNewContext(outputText, {
    exports: review, localStorage, require: () => ({ CAM_SHOTS: [{ id: 'tilt12' }] }),
  });
  return { ...review, localStorage, files };
}

test('large camera grids preserve sparse cells and explicit rejections within browser storage', () => {
  const { files, loadLocalVerdicts, saveLocalVerdicts } = cache();
  const map = {};
  for (let i = 0; i < 300; i++) {
    const suffix = encodeURIComponent('asset:原创·' + i + ' 比心再挥手（完整定稿）.vmd');
    for (let j = i % 3; j < 70; j++) {
      for (const stand of ['left', 'center', 'right']) {
        map['full|vmd%3A' + j + '|' + stand + '|' + suffix] = j % 4 ? 'ok' : 'bad';
      }
    }
  }
  map['close|hold|left|none'] = 'unset';
  assert.ok(JSON.stringify(map).length > 5 * 1024 * 1024);
  saveLocalVerdicts(map);
  assert.ok(files.get('companion-cam-review-v4').length < 500000);
  assert.deepEqual({ ...loadLocalVerdicts() }, map);
});

test('a failed browser write keeps legacy marks and does not block the server save', () => {
  const { files, localStorage, loadLocalVerdicts, saveLocalVerdicts } = cache();
  const old = { 'half|move%3Atilt12|right|asset%3Aabc.vmd': 'bad' };
  files.set('companion-cam-review-v3', JSON.stringify(old));
  const save = localStorage.setItem;
  localStorage.setItem = () => { throw Error('QuotaExceededError'); };
  assert.doesNotThrow(() => saveLocalVerdicts(old));
  assert.deepEqual({ ...loadLocalVerdicts() }, old);
  localStorage.setItem = save;
  saveLocalVerdicts(old);
  assert.equal(files.has('companion-cam-review-v3'), false);
  assert.deepEqual({ ...loadLocalVerdicts() }, old);
  saveLocalVerdicts({});
  assert.deepEqual({ ...loadLocalVerdicts() }, {});
});
