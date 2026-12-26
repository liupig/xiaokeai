const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const THREE = require('three');
const { MMDLoader } = require('three-stdlib');
const pack = path.resolve(__dirname, '../../assets/motions/xiaokeai-original');
const manifest = require(path.join(pack, 'manifest.json'));

test('daily pack contains exactly one final take for each of the 264 IDs', () => {
  assert.deepEqual(manifest.motions.map(m => m.id).sort((a,b) => a-b),
    Array.from({ length: 264 }, (_, i) => i + 1));
  assert.deepEqual(fs.readdirSync(pack).filter(name => /\.vmd$/i.test(name)).sort(),
    manifest.motions.map(m => m.file).sort());
});

test('original VMD tracks, seated leg keys and optional eye curves interpolate at 60 Hz', () => {
  const loader = new MMDLoader();
  const rest = new Map();
  // These two reviewed sets have calibrated hand/foot rest offsets. Require
  // the same rest pose throughout each set and exact return on every track.
  const fingertip = new Set([81,83,84,149,150,151,152,196,199,210,212,213,216,218]);
  const floorCenters = new Map();
  for (const row of manifest.motions) {
    const data = fs.readFileSync(path.join(pack, row.file));
    assert.equal(crypto.createHash('sha256').update(data).digest('hex'),row.sha256);
    const floor = row.posture === 'floor';
    if (row.posture) assert.equal(row.lowerFK,true);
    const buffer = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
    const vmd = loader._getParser().parseVmd(buffer, true);
    assert.equal(vmd.metadata.name, row.lowerFK ? 'Xiaokeai LowerFK' : 'Xiaokeai UpperBody');
    assert.equal(vmd.metadata.morphCount, row.eyeKeys);
    for (const morph of vmd.morphs) {
      assert.match(morph.morphName, /^(まばたき|ウィンク)$/);
      assert.ok(morph.weight >= 0 && morph.weight <= 1);
    }
    assert.equal(vmd.metadata.cameraCount, 0);
    const names = new Set();
    for (const key of vmd.motions) {
      const lower = /^(?:全ての親|センター|[左右](?:足|ひざ|足首))$/.test(key.boneName);
      if (lower) assert.ok(row.lowerFK);
      else if (floor && /^(下半身|Tail\.[0-4])$/.test(key.boneName)) assert.equal(row.edition,29);
      else assert.match(key.boneName, /^(?:上半身2?|首|頭|[左右](?:肩|腕|ひじ|手捩|手首|[親人中薬小]指[０１２３]))$/);
      if (floor && key.boneName === 'Tail.0') {
        assert.ok(Math.hypot(...key.position)<2, 'tail pivots under the skirt');
        if (!key.frameNum || key.frameNum===row.lastFrame) assert.ok(key.position.every(n=>n===0));
      } else if (floor && key.boneName === 'センター') {
        if (!key.frameNum) {
          assert.ok(Math.hypot(...key.position)<.14);
          floorCenters.set(row.id,key.position);
        } else if (key.frameNum===row.lastFrame) assert.deepEqual(key.position,floorCenters.get(row.id));
      } else if (key.boneName !== 'センター' || !key.frameNum || key.frameNum === row.lastFrame) {
        assert.ok(key.position.every(n => n === 0));
      }
      assert.ok(key.position.every(Number.isFinite));
      assert.ok(Math.abs(Math.hypot(...key.rotation) - 1) < 1e-6);
      names.add(key.boneName);
    }
    assert.equal(names.size, floor ? 58 : row.lowerFK ? 52 : 44);
    const skeleton = new THREE.Skeleton([...names].map(name => Object.assign(new THREE.Bone(), { name })));
    const clip = loader.animationBuilder.buildSkeletalAnimation(vmd, { skeleton });
    assert.ok(Math.abs(clip.duration - row.lastFrame / manifest.fps) < 1e-5);
    for (const track of clip.tracks.filter(t => t.name.endsWith('.quaternion'))) {
      const curve = track.createInterpolant();
      const first = new THREE.Quaternion().fromArray(curve.evaluate(0)).normalize();
      const group = floor ? 'floor' : fingertip.has(row.id) ? 'fingers' : 'base';
      const key = group + ':' + track.name;
      if (!rest.has(key)) rest.set(key, first);
      assert.ok(first.angleTo(rest.get(key)) < 1e-5, row.file+' '+key);
      const base = rest.get('base:'+track.name);
      if (base) assert.ok(first.angleTo(base)<.04, row.file+' rest offset '+key);
      const last = new THREE.Quaternion().fromArray(curve.evaluate(clip.duration)).normalize();
      assert.ok(first.angleTo(last) < 1e-5);
      const prev = first.clone(), q = new THREE.Quaternion();
      for (let frame = 1; frame <= row.lastFrame * 2; frame++) {
        q.fromArray(curve.evaluate(frame / (2 * manifest.fps))).normalize();
        assert.ok(prev.angleTo(q) < .15, row.file + ' ' + track.name + ' @' + frame);
        prev.copy(q);
      }
    }
    skeleton.dispose();
  }
});

function contactEngine() {
  const ts = require('typescript');
  const vm = require('node:vm');
  const source = fs.readFileSync(path.join(__dirname, '../src/engine/vmdContact.ts'), 'utf8');
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const engine = {};
  vm.runInNewContext(compiled.outputText, {
    exports: engine, require: id => id === 'three' ? THREE : { default: manifest },
  });
  return engine;
}

test('all nine joined hearts preserve touching fingers and compensate for a wider rig', () => {
  const engine = contactEngine();
  const heartRows = manifest.motions.filter(r => r.contact && manifest.collections['比心合集'].includes(r.id));
  assert.deepEqual(heartRows.map(r => r.id), [80,82,85,148,198,209,211,215,217]);
  for (const row of heartRows) for (const extra of [0, .65]) {
    const chest = Object.assign(new THREE.Bone(), { name: '上半身2' });
    const joints = [chest], tracks = [];
    const end = row.lastFrame / 30;
    const up = row.contact.overhead;
    for (const [side, sign] of [['左',1],['右',-1]]) {
      const joint = (name, parent, x, y, z) => {
        const b = Object.assign(new THREE.Bone(), {name:side+name});
        b.position.set(x,y,z);
        parent.add(b); joints.push(b);
        return b;
      };
      const shoulder = joint('肩', chest, sign*(1.1+extra), 0, 0);
      const wrist = joint('手首', shoulder, -sign*.45, up?4:0, up?0:4);
      joint('中指１', wrist, 0, .8, 0);
      joint('人指先', wrist, -sign*.65, .8, 0);
      joint('親指先', wrist, -sign*(up?.25:.65), .5, 0);
      tracks.push(new THREE.QuaternionKeyframeTrack('.bones['+shoulder.name+'].quaternion',
        [0,end],[0,0,0,1, 0,0,0,1]));
    }
    const rig = new THREE.Skeleton(joints);
    const clip = new THREE.AnimationClip('authored', end, [...tracks]);
    const url = '/assets/motions/xiaokeai-original/'+encodeURIComponent(row.file);
    engine.fitHandContact(clip,rig,url.replace('xiaokeai-original','other'));
    assert.equal(clip.tracks[0], tracks[0]);
    engine.fitHandContact(clip,rig,url);
    if (!extra) assert.equal(clip.tracks[0], tracks[0], row.title);
    for (const hold of [row.contact, row.contact.reach].filter(Boolean)) {
      const sample = (hold.start + hold.stop) / 60;
      for (const [i,side] of ['左','右'].entries()) {
        const curve = clip.tracks[i].createInterpolant();
        rig.getBoneByName(side+'肩').quaternion.fromArray(curve.evaluate(sample));
        const tip = rig.getBoneByName(side+'人指先').getWorldPosition(new THREE.Vector3());
        assert.ok(Math.abs(tip.x)<.001, row.title);
        if (row.id===82) assert.ok(new THREE.Quaternion().fromArray(curve.evaluate(110/30)).angleTo(new THREE.Quaternion()) < 1e-6);
      }
    }
    rig.dispose();
  }
});

test('hand fitting holds claps, overhead hearts and extended hearts without moving the rest keys', () => {
  const engine = contactEngine();
  const current = '/assets/motions/xiaokeai-original/'+encodeURIComponent(manifest.motions[0].file);
  assert.equal(engine.originalVmdRequest(current),current+'?edition='+manifest.motions[0].sha256.slice(0,16));
  const other = current.replace('xiaokeai-original','other');
  assert.equal(engine.originalVmdRequest(other),other);
  const rows = [manifest.motions.find(r => r.title === '轻快鼓掌'), manifest.motions[208], manifest.motions[210]];
  assert.ok(rows[1].contact.overhead && rows[2].contact.reach);
  for (const row of rows) check(row);

  function check(row) {
    const chest = Object.assign(new THREE.Bone(), { name: '上半身2' });
    const joints = [chest], tracks = [];
    const times = [0, row.lastFrame / 30];
    for (const [side, sign] of [['左', 1], ['右', -1]]) {
      const shoulder = Object.assign(new THREE.Bone(), { name: side + '肩' });
      shoulder.position.x = sign * 1.1;
      const wrist = Object.assign(new THREE.Bone(), { name: side + '手首' });
      if (row.contact.overhead) wrist.position.y = 2.2;
      else wrist.position.z = 3;
      const finger = Object.assign(new THREE.Bone(), { name: side + '中指１' });
      finger.position.y = .8;
      chest.add(shoulder); shoulder.add(wrist); wrist.add(finger);
      joints.push(shoulder, wrist, finger);
      tracks.push(new THREE.QuaternionKeyframeTrack('.bones[' + shoulder.name + '].quaternion',
        times, [0,0,0,1, 0,0,0,1]));
    }
    const skeleton = new THREE.Skeleton(joints);
    const clip = new THREE.AnimationClip('test', times[1], tracks);
    engine.fitHandContact(clip, skeleton, '/assets/motions/xiaokeai-original/' + encodeURIComponent(row.file));
    for (const [i, track] of clip.tracks.entries()) {
      const curve = track.createInterpolant();
      const q = new THREE.Quaternion();
      for (const t of times) assert.ok(q.fromArray(curve.evaluate(t)).angleTo(new THREE.Quaternion()) < 1e-6);
      const sign = i === 0 ? 1 : -1;
      for (const hold of [row.contact, row.contact.reach].filter(Boolean)) {
        const atContact = q.fromArray(curve.evaluate((hold.start + 3) / 30));
        const offset = row.contact.overhead ? new THREE.Vector3(0, 3, 0) : new THREE.Vector3(0, .8, 3);
        const x = sign * 1.1 + offset.applyQuaternion(atContact).x;
        assert.ok(Math.abs(x - sign * .8 * hold.ratio) < 1e-5, row.file);
      }
    }
    skeleton.dispose();
  }
});
