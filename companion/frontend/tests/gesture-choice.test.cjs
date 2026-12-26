const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const vm = require('node:vm');
const pack = require('../../assets/motions/xiaokeai-original/manifest.json');

function load(name, mocks = {}) {
  const file = path.resolve(__dirname, '../src/features/performance', name + '.ts');
  const { outputText } = ts.transpileModule(fs.readFileSync(file, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const exports = {};
  vm.runInNewContext(outputText, {
    exports, require: id => id.endsWith('manifest.json') ? { default: pack } : mocks[id],
  });
  return exports;
}

const choices = load('gestureChoice');
const lexicon = load('lexicon', { '../assets/motionMeta': {}, '../../engine/expression': {} });
const catalog = load('catalog', { './gestureChoice': choices, './lexicon': lexicon });
const idle = load('idleLibrary');
const cue = choices.gestureCue;

test('all 264 originals are addressable by title, independent of stance', () => {
  for (const row of pack.motions) {
    const result = cue('请做一下「' + row.title + '」');
    assert.ok(lexicon.INTENTS.includes(result?.intent), row.title);
    assert.equal(result?.intent, row.intent);
    assert.deepEqual([...result.ids], [row.id]);
  }
});

test('old and current floor-sit names select the same final clips', () => {
  for (const [line, id] of [
    ['请做一下「盘腿坐下」', 124], ['并膝交叠坐', 124],
    ['请做一下「坐在地上看云」', 264], ['侧坐看云', 264],
  ]) assert.deepEqual([...(cue(line)?.ids ?? [])], [id], line);
});

test('heart cues distinguish hands, posture, collaboration and symbolic promises', () => {
  for (const [line, expected] of [
    ['能不能在头顶比心', [209]], ['一边一颗指尖心', [210,216]], ['来个双手比心', [80,148,211,215,217]],
    ['坐着比个心', [196,198,199]], ['给你半颗心', [214]],
    ['用左手比心', [83,149,151,213]], ['害羞地给你比个心', [85,217]], ['剪刀手变成心', [215]],
    ['拉钩约定', [172]], ['飞吻', [79,219,220]], ['给你点赞', [74,173,223]],
  ]) assert.deepEqual([...(cue(line)?.ids ?? [])], expected, line);
  assert.equal(new Set(choices.standingHearts).size, 21);
  assert.ok(choices.standingHearts.every(id => ![172,175].includes(id)));
  for (const line of ['比心','给你一颗心','哈哈，爱你！','给我比个小爱心','来个爱心','🫶','我特别喜欢你']) {
    assert.equal(catalog.inferIntents(line, '')[0], 'heart', line);
    assert.equal(catalog.analyzeLine(line, 'neutral').motion, 'heart', line);
  }
  const story = catalog.planTurn('开头。接下来。原来是这样！哈哈，送你一颗心！', 'happy');
  assert.equal(story.beats.at(-1).motion, 'heart');
});

test('negative requests and incidental words do not trigger kisses or hearts', () => {
  for (const t of ['别再比心了','这次不要给我比爱心','我不爱你','不用亲亲','不要飞吻','亲戚来访','父亲节','坐标系','将心比心']) {
    assert.ok(!['heart','kiss','sit'].includes(cue(t)?.intent), t);
    assert.ok(!catalog.inferIntents(t, '').some(i => ['heart','kiss','sit'].includes(i)), t);
    assert.ok(!['heart','kiss'].includes(catalog.analyzeLine(t, 'neutral').motion), t);
  }
  assert.equal(cue('别比心，改成挥挥手').intent, 'greet');
  assert.ok(choices.declinesGesture('别比心，改成挥挥手','heart'));
  assert.equal(choices.declinesGesture('不用单手比心，换成双手比心','heart'), false);
  assert.equal(cue('坐着接住我的半颗心').ids[0], 200);
});

test('idle selection never treats affection, replies or dances as neutral idles', () => {
  for (const mode of ['chat', 'alone']) {
    for (const tag of ['greet','heart','kiss','shake','nod','comfort','dance','clap','bow']) {
      assert.equal(idle.isIdleSafeIntents([tag,'look'], mode), false);
    }
    assert.equal(idle.isIdleSafeIntents(['idle'], mode), true);
  }
  assert.equal(idle.isIdleSafeIntents(['sit'], 'chat'), false);
  assert.equal(idle.isIdleSafeIntents(['sit'], 'alone'), true);
});

function mockRepertoire(stage = { standSlot: 'center', silenceBgm() {}, motion: {} }) {
  const { Repertoire } = load('repertoire', {
    vue: { shallowRef: value => ({ value }) },
    '../../engine/stage': { stage },
    '../../engine/shotRules': { acceptsShot: () => true, isAdvancedShot: () => false },
    '../../stores/character': { useCharacterStore: () => ({ modelInfo: { format: 'pmx' } }) },
    '../../stores/assets': { useAssetsStore: () => ({ motions: [] }) },
    '../review/camReview': {
      SIZES: ['close', 'bust', 'half', 'threeQ', 'full', 'long'].map(id => ({ id })),
      STANDS: [{ id: 'center' }], MOVES: [],
    },
    './gestureChoice': choices, './idleLibrary': idle,
  });
  const r = new Repertoire();
  r.beats = pack.motions.map(row => ({
    id: String(row.id), assetName: row.file, original: row, size: 'half', stand: 'center',
    camKind: 'hold', intents: [row.intent], speakSafe: row.speakSafe, actionKind: 'asset',
  }));
  r.loaded = true;
  return r;
}

test('dance previews use the closest approved front size for the current stand only', () => {
  const stage = {
    standSlot: 'center',
    playAutomaticFraming(size, move, idle, callback, immediate) {
      assert.equal(immediate, true);
      assert.equal(move, undefined);
      return { size };
    },
  };
  const r = mockRepertoire(stage);
  const base = { refined: true, dance: true, assetName: 'current', stand: 'center', camKind: 'hold' };
  r.beats = [
    { ...base, size: 'long' },
    { ...base, size: 'full', stand: 'left' },
    { ...base, size: 'full', camKind: 'move', camMove: 'tilt12' },
    { ...base, size: 'full', assetName: 'legacy', refined: false },
  ];
  assert.equal(r.frameDancePreview('legacy'), undefined);
  assert.equal(r.frameDancePreview('unknown'), undefined);
  assert.equal(r.frameDancePreview('current'), 'long');
  r.beats.push({ ...base, size: 'full' });
  assert.equal(r.frameDancePreview('current'), 'full');
  for (const size of ['threeQ', 'half', 'bust', 'close']) {
    r.beats.push({ ...base, size });
    assert.equal(r.closestDanceShot('current').size, size);
    assert.equal(r.frameDancePreview('current'), size);
  }
  r.beats.pop();
  assert.equal(r.frameDancePreview('current'), 'bust');
  stage.camSizeLock = ['long'];
  assert.equal(r.frameDancePreview('current'), undefined);
  stage.camSizeLock = null;
  stage.reviewOwnsCamera = true;
  assert.equal(r.frameDancePreview('current'), undefined);
});

test('21 different standing hearts rotate by asset, respecting dropped beats and framing', async () => {
  const r = mockRepertoire();
  const request = { intent: 'heart', phrase: true, variants: cue('比心').ids };
  const ids = [];
  for (let j = 0; j < 21; j++) {
    const beat = r.pick(request);
    ids.push(beat.original.id);
    await r.perform(beat, { cam: false, stand: false });
  }
  assert.equal(new Set(ids).size, 21);
  assert.equal(r.pick(request).original.id, ids[0]);
  assert.equal(r.pick({ ...request, size: 'close' }), null);
  r.drop('209');
  assert.equal(r.pick({ ...request, variants: [209] }), null);
  assert.equal(r.pick({ intent: 'sit', variants: [198] }).original.id, 198);
});

test('ordinary lines do not draw special performances without a cue', () => {
  const r = mockRepertoire();
  for (const [intent, ids] of Object.entries(choices.neutralVariants)) {
    assert.ok(ids.every(i => pack.motions[i - 1].intent === intent && pack.motions[i - 1].usage === 'chat'));
    const b = r.pick({ intent, phrase: true });
    assert.ok(ids.includes(b.original.id), intent);
  }
  assert.ok(!choices.neutralVariants.talk.includes(180));
  assert.equal(r.pick({ intent: 'talk', variants: cue('倒数三二一').ids }).original.id, 180);
});

test('the quiet and alone pools obey purpose even for one-shots and seated responses', async () => {
  for (const [idleKind, count] of [['chat', 28], ['alone', 67]]) {
    const r = mockRepertoire();
    const seen = new Set();
    for (let j = 0; j < count; j++) {
      const b = r.pick({ idleKind, needAction: true });
      assert.equal(b.original.usage, 'idle');
      if (idleKind === 'chat') assert.equal(b.original.idleMode, 'quiet');
      seen.add(b.original.id);
      await r.perform(b, { cam: false, stand: false });
    }
    assert.equal(seen.size, count);
    assert.equal(seen.has(91), idleKind === 'alone');
    assert.equal(seen.has(198), false);
  }
});
