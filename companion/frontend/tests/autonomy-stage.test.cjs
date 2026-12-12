const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');
const ts = require('typescript');

const source = fs.readFileSync(path.join(__dirname, '../src/features/life/autonomyStage.ts'), 'utf8');
const code = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;

function fixture({ claim, hasAsset = true, observe = false } = {}) {
  let now = 0;
  let poll;
  let calls = 0;
  let options;
  let stageActive = true;
  let dialogueBusy = false;
  let characterId = 7;
  let supportsVmd = true;
  const contexts = [];
  const results = [];
  const window = new EventTarget();
  const document = new EventTarget();
  document.visibilityState = 'visible';
  Object.assign(window, {
    setInterval(fn) { poll = fn; },
    clearInterval() {},
    setTimeout,
    clearTimeout,
  });
  const stage = {
    director: { state: 'idle' },
    motion: { active: false },
    currentAvatar: { actionActive: false },
    async playMotion(_url, config) {
      options = config;
      options.signal.addEventListener('abort', () => options.onOutcome('interrupted'), { once: true });
      return true;
    },
  };
  const action = { id: 'a', lease_seconds: 60 };
  const api = {
    assetUrl: asset => asset.path,
    async characterAutonomy() {
      return {
        stage_active: stageActive,
        stage_allowed: observe,
        stage_action_paths: ['motions/companion-daily/Thinking.vmd'],
        stage_candidate: { activity: 'think', capability: 'vmd', asset_path: 'motions/companion-daily/Thinking.vmd' },
      };
    },
    async claimAutonomyStage(_id, activity) {
      assert.equal(activity, 'think');
      calls++;
      return claim ? claim(action) : { action };
    },
    async setAutonomyStageContext(id, source, sequence, kind, paths) {
      contexts.push({ id, source, sequence, kind, paths });
    },
    async finishAutonomyStage(...args) {
      results.push(args.slice(0, 3));
    },
  };
  const exports = {};
  const deps = {
    '../../api/client': { api }, '../../engine/stage': { stage },
    '../assets/motionMeta': { isMotionRejected: () => false },
  };
  vm.runInNewContext(code, {
    exports, window, document, console, AbortController, AbortSignal, crypto: globalThis.crypto,
    performance: { now: () => now }, require: id => deps[id],
  });
  const binding = exports.bindAutonomyStage({
    characterId: () => characterId,
    dialogueBusy: () => dialogueBusy,
    stageReserved: () => false,
    mayPlay: () => true,
    supportsVmd: () => supportsVmd,
    motions: () => hasAsset ? [{ fmt: 'vmd', path: 'motions/companion-daily/Thinking.vmd' }] : [],
  });
  return {
    binding, window, stage, results, poll: () => poll(), calls: () => calls,
    options: () => options, setNow: value => { now = value; },
    revokeLease: () => { stageActive = false; },
    contexts,
    setDialogue: value => { dialogueBusy = value; },
    setCharacter: value => { characterId = value; },
    removeVmdSupport: () => { supportsVmd = false; },
  };
}

test('idle controller waits for stage availability and records one result when input preempts it', async () => {
  const f = fixture();
  try {
    await f.poll();
    assert.equal(f.calls(), 0);
    f.setNow(12_000);
    f.stage.motion.active = true;
    await f.poll();
    assert.equal(f.calls(), 0);
    f.stage.motion.active = false;
    await f.poll();
    assert.equal(f.calls(), 1);
    assert.equal(f.options().once, true);
    f.window.dispatchEvent(new Event('pointerdown'));
    f.options().onOutcome('completed'); // A late callback cannot overwrite the interruption.
    assert.deepEqual(f.results, [[7, 'a', 'interrupted']]);
  } finally {
    f.binding.stop();
  }
});

test('the world observation is renewed with an empty capability list after a model loses VMD support', async () => {
  const f = fixture({ observe: true });
  try {
    f.setNow(12_000);
    await f.poll();
    assert.deepEqual([...f.contexts[0].paths], ['motions/companion-daily/Thinking.vmd']);
    f.removeVmdSupport();
    f.binding.syncContext();
    assert.deepEqual([...f.contexts[1].paths], []);
    assert.equal(f.contexts[1].sequence, f.contexts[0].sequence + 1);
  } finally {
    f.binding.stop();
  }
});

test('dialogue context is renewed and releases the previous character on switching', () => {
  const f = fixture();
  try {
    f.setDialogue(true);
    f.binding.syncContext();
    f.setNow(5000);
    f.binding.syncContext();
    f.setNow(12000);
    f.binding.syncContext();
    f.setCharacter(8);
    f.setDialogue(false);
    f.binding.syncContext();
    assert.deepEqual(f.contexts.map(({ id, sequence, kind }) => [id, sequence, kind]),
      [[7, 1, 'dialogue'], [7, 2, 'dialogue'], [7, 3, 'idle']]);
    assert.equal(new Set(f.contexts.map(item => item.source)).size, 1);
  } finally {
    f.binding.stop();
  }
});

test('a claim acknowledged after disposal is returned as interrupted without playing', async () => {
  let resolveClaim;
  let claimStarted;
  const started = new Promise(resolve => { claimStarted = resolve; });
  const f = fixture({ claim: action => new Promise(resolve => {
    resolveClaim = () => resolve({ action });
    claimStarted();
  }) });
  f.setNow(12_000);
  const polling = f.poll();
  await started;
  f.binding.stop();
  resolveClaim();
  await polling;
  assert.equal(f.options(), undefined);
  assert.deepEqual(f.results, [[7, 'a', 'interrupted']]);
});

test('a remote pause followed by resume still interrupts a revoked lease', async () => {
  const f = fixture();
  try {
    f.setNow(12_000);
    await f.poll();
    f.revokeLease();
    await f.poll();
    assert.equal(f.options().signal.aborted, true);
    assert.deepEqual(f.results, [[7, 'a', 'interrupted']]);
  } finally {
    f.binding.stop();
  }
});

test('a renderer without the registered asset leaves the offer unclaimed', async () => {
  const f = fixture({ hasAsset: false });
  try {
    f.setNow(12_000);
    await f.poll();
    assert.equal(f.calls(), 0);
    assert.equal(f.options(), undefined);
  } finally {
    f.binding.stop();
  }
});
