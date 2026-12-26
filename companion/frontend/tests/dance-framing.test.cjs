const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const THREE = require('three');

const source = fs.readFileSync(path.join(__dirname, '../src/engine/danceFraming.ts'), 'utf8');
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
});
const review = {};
vm.runInNewContext(outputText, { exports: review, require });

test('more than half the time in the picture passes, even with brief excursions', () => {
  assert.equal(review.danceShotPasses(0, 0), false);
  assert.equal(review.danceShotPasses(5, 10), false);
  assert.equal(review.danceShotPasses(4.99, 10), true);
  assert.equal(review.danceShotPasses(5.01, 10), false);
});

test('each size checks only its part of the PMX body', () => {
  const root = new THREE.Group();
  const camera = new THREE.PerspectiveCamera(50, 16 / 9, 0.1, 20);
  camera.position.z = 3;
  camera.updateMatrixWorld(true);
  const keys = ['head', 'chest', 'spine', 'leftUpperArm', 'rightUpperArm', '左目', '右目',
    '左ひざ', '右ひざ', '左手首', '右手首', '左足首', '右足首', '左つま先', '右つま先'];
  for (const name of keys) root.add(Object.assign(new THREE.Bone(), { name }));
  const avatar = { bone: name => root.getObjectByName(name) };
  const model = review.danceFraming(root, avatar, 1.7);
  const sizes = ['close', 'bust', 'half', 'threeQ', 'full', 'long'];
  const samples = [['左目', 0], ['chest', 1], ['leftUpperArm', 1], ['spine', 2],
    ['右ひざ', 3], ['左手首', 4], ['左足首', 4], ['右つま先', 4]];
  const projected = new THREE.Vector3();
  for (const [name, first] of samples) {
    avatar.bone(name).position.x = 6;
    root.updateMatrixWorld(true);
    model.update();
    sizes.forEach((size, i) => {
      const clipped = review.outOfPicture(camera, model.face, projected)
        || review.outOfPicture(camera, model.body(size), projected);
      assert.equal(clipped, i >= first, name + ' / ' + size);
    });
    avatar.bone(name).position.x = 0;
  }
  const edge = new THREE.Vector3(0.97, 0, 0).unproject(camera);
  assert.equal(review.outOfPicture(camera, [edge], projected), false);
  assert.equal(review.outOfPicture(camera, [new THREE.Vector3(0, 0, 4)], projected), true);
});

const cameraSource = fs.readFileSync(path.join(__dirname, '../src/engine/danceCamera.ts'), 'utf8');
const cameraApi = {};
vm.runInNewContext(ts.transpileModule(cameraSource, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText, {
  exports: cameraApi, require: id => id === './danceFraming' ? review : require(id),
});

function dancer() {
  const root = new THREE.Group();
  const bone = (name, x, y, parent = root) => {
    const b = new THREE.Bone();
    b.name = name;
    b.position.set(x, y, 0);
    parent.add(b);
    return b;
  };
  const center = bone('center', 0, 0);
  const head = bone('head', 0, 1.62, center);
  bone('chest', 0, 1.36, center);
  bone('spine', 0, 1.12, center);
  for (const [side, sign] of [['左', 1], ['右', -1]]) {
    bone(side + '目', sign * 0.03, 0.035, head);
    bone(sign === 1 ? 'leftUpperArm' : 'rightUpperArm', sign * 0.14, 1.5, center);
    bone(side + 'ひざ', sign * 0.09, 0.62, center);
    bone(side + '手首', sign * 0.3, 1.12, center);
    bone(side + '足首', sign * 0.1, 0.11, center);
    bone(side + 'つま先', sign * 0.11, 0, center);
  }
  const avatar = { bone: name => root.getObjectByName(name) };
  const camera = new THREE.PerspectiveCamera(32, 16 / 9, 0.1, 50);
  camera.position.set(0, 0.91, 3.9);
  const track = new THREE.VectorKeyframeTrack('.bones[center].position',
    [0, 6.5, 6.9, 8.2, 9, 24], [0,0,0, 0,0,0, 0.25,-0.45,0.5, 0.25,-0.45,0.5, 0,0,0, 0,0,0]);
  const clip = new THREE.AnimationClip('travel', 24, [track]);
  return { center, head, root, avatar, camera, clip, curve: track.createInterpolant() };
}

test('a stable passage can move from full to close, then open before the next dip without editing playback', () => {
  for (const fps of [30, 60]) {
    const { root, avatar, camera, clip, center, curve } = dancer();
    const controller = cameraApi.createDanceCamera(root, avatar, 1.69, clip, 'full', camera);
    const switches = [];
    for (let i = 0; i < 12 * fps; i++) {
      const time = i / fps;
      center.position.fromArray(curve.evaluate(time));
      const original = center.position.clone();
      controller.update(time, 1 / fps);
      assert.ok(center.position.equals(original));
      assert.ok(Number.isFinite(controller.position.length()));
      if (switches.at(-1)?.size !== controller.size) switches.push({ size: controller.size, time });
    }
    assert.equal(switches[0].size, 'full');
    assert.equal(switches[1].size, 'close');
    assert.ok(switches[2].time < 6.5);
    assert.notEqual(switches[2].size, 'close');
    assert.ok(switches.length <= 4);
  }
});

test('a turned back, unsupported skeleton or empty clip cannot trigger a face close-up', () => {
  const { root, avatar, camera, clip, head } = dancer();
  assert.equal(cameraApi.createDanceCamera(root, avatar, 1.69, new THREE.AnimationClip(), 'full', camera), null);
  assert.equal(cameraApi.createDanceCamera(root, { bone: () => null }, 1.69, clip, 'full', camera), null);
  head.rotation.y = Math.PI;
  const controller = cameraApi.createDanceCamera(root, avatar, 1.69, clip, 'close', camera);
  for (let i = 0; i < 420; i++) {
    controller.update(i / 30, 1 / 30);
    assert.notEqual(controller.size, 'close');
  }
});

test('seeking into a dip rechecks the pose immediately and left and right steps frame equally', () => {
  const { root, avatar, camera, clip, center, curve } = dancer();
  const controller = cameraApi.createDanceCamera(root, avatar, 1.69, clip, 'close', camera);
  controller.update(0, 1 / 30);
  assert.equal(controller.size, 'close');
  center.position.fromArray(curve.evaluate(6.4));
  controller.update(6.4, 1 / 30);
  assert.notEqual(controller.size, 'close');

  function kneeLift(side) {
    const rig = dancer();
    rig.avatar.bone(side + 'ひざ').position.y += 0.24;
    const follow = cameraApi.createDanceCamera(rig.root, rig.avatar, 1.69, rig.clip, 'threeQ', rig.camera);
    for (let i = 0; i < 45; i++) follow.update(i / 30, 1 / 30);
    return follow.position;
  }
  assert.ok(kneeLift('左').distanceTo(kneeLift('右')) < 1e-6);
});
