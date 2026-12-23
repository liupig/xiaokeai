const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const THREE = require('three');
const ts = require('typescript');

const source = fs.readFileSync(path.join(__dirname, '../src/engine/mixamo.ts'), 'utf8');
const engine = {};
vm.runInNewContext(ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText, { require, exports: engine });

function bone(parent, name, x, y) {
  const b = new THREE.Bone();
  b.name = name;
  b.position.set(x, y, 0);
  parent.add(b);
  return b;
}

function hands(tips) {
  const target = new THREE.Group();
  const src = new THREE.Group();
  const hips = bone(target, 'センター', 0, 1);
  const from = bone(src, 'mixamorigHips', 0, 1);
  const fingers = { Thumb: '親指', Index: '人指', Middle: '中指', Ring: '薬指', Pinky: '小指' };
  for (const [side, jp] of [['Right', '右'], ['Left', '左']]) {
    const key = 'mixamorig' + side + 'Hand';
    const hand = bone(hips, jp + '手首', 0, 1);
    const other = bone(from, key, 0, 1);
    for (const [name, local] of Object.entries(fingers)) {
      let p = hand, q = other;
      for (let j = 1; j <= 3; j++) {
        p = bone(p, jp + local + '０１２３'[j - Number(name === 'Thumb')], 0, -1);
        q = bone(q, key + name + j, 1, 0);
      }
      if (tips) {
        bone(p, jp + local + '先', 0, -1);
        bone(q, key + name + '4', 1, 0);
      }
    }
  }
  src.animations = [new THREE.AnimationClip('rest', 0.1, [
    new THREE.QuaternionKeyframeTrack('mixamorigHips.quaternion', [0, 0.1], [0,0,0,1,0,0,0,1]),
  ])];
  return { src, rig: engine.createMixamoRig(target, 'pmx', null) };
}

for (const tips of [true, false]) {
  test('PMX keeps all 30 finger joints aligned in a neutral clip, tips=' + tips, async () => {
    const { src, rig } = hands(tips);
    const clip = await engine.retargetMixamoClip(src, rig);
    const fingers = clip.tracks.filter(track => track.name.includes('指'));
    assert.equal(fingers.length, 30);
    assert.equal(new Set(fingers.map(t => t.name)).size, 30);
    for (const track of fingers) {
      assert.ok(!track.name.includes('先'));
      // All source fingers point along +X, all target fingers along -Y.
      // Only the hand should absorb this 90 degree difference.
      for (let i = 0; i < track.values.length; i += 4) {
        const q = new THREE.Quaternion().fromArray(track.values, i);
        assert.ok(q.angleTo(new THREE.Quaternion()) < 0.001, track.name);
      }
    }
  });
}
