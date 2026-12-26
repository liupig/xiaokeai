const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const ts = require('typescript');
const vm = require('node:vm');
const THREE = require('three');
const { MMDLoader } = require('three-stdlib');
const dir = path.resolve(__dirname, '../../assets/motions');
const daily = require(path.join(dir, 'xiaokeai-original/manifest.json'));
const dance = require(path.join(dir, 'xiaokeai-dance/manifest.json'));
const hasVmd = pack => fs.readdirSync(path.join(dir, pack.pack)).some(name => /\.vmd$/i.test(name));
const localDance = hasVmd(dance);
const engine = {};
const src = fs.readFileSync(path.join(__dirname, '../src/engine/vmdSampling.ts'), 'utf8');
vm.runInNewContext(ts.transpileModule(src, {
  compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022}
}).outputText, {exports: engine, require: () => THREE});

test('reviewed dance pack contains one take per title, including the V27 knee revision', () => {
  assert.equal(dance.motions.length, 34);
  assert.equal(new Set(dance.motions.map(m => m.title)).size, 34);
  assert.deepEqual(dance.motions.filter(m=>m.group==='原创短舞').map(m=>m.id),[25,26,27]);
  for (const row of dance.motions) {
    assert.equal(row.edition, row.id===22 ? 27 : 26);
    assert.match(row.sha256, /^[a-f0-9]{64}$/);
  }
});

test('local dance masters match the reviewed manifest', {
  skip: !localDance && 'Requires the local xiaokeai-dance VMD pack',
}, () => {
  for (const row of dance.motions) {
    const bytes = fs.readFileSync(path.join(dir, dance.pack, row.file));
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),row.sha256);
  }
});

test('dense knee and sit keys interpolate smoothly while long spans and other libraries keep MMD curves', {
  skip: !(localDance && hasVmd(daily)) && 'Requires both local VMD packs',
}, () => {
  const loader = new MMDLoader();
  for (const [pack,id] of [[dance,22],[daily,124],[daily,264]]) {
    const row = pack.motions.find(r => r.id === id);
    const raw = fs.readFileSync(path.join(dir, pack.pack, row.file));
    const data = loader._getParser().parseVmd(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength),true);
    const skeleton = new THREE.Skeleton(['センター','右ひざ','左ひざ'].map(name=>Object.assign(new THREE.Bone(),{name})));
    const clip = loader.animationBuilder.buildSkeletalAnimation(data,{skeleton});
    const factories = clip.tracks.map(t=>t.createInterpolant);
    const oldCurves = clip.tracks.map(t=>t.createInterpolant());
    engine.interpolateBakedKeys(clip, '/assets/motions/default/test.vmd');
    clip.tracks.forEach((t,i) => assert.equal(t.createInterpolant, factories[i]));
    engine.interpolateBakedKeys(clip, '/assets/motions/'+pack.pack+'/'+encodeURIComponent(row.file));
    const dense = new Set();
    clip.tracks.forEach((track,i) => {
      const curve = track.createInterpolant();
      const size = track.getValueSize(), values = track.values;
      for (let j=1;j<track.times.length;j++) {
        const a=track.times[j-1], b=track.times[j], mid=(a+b)/2;
        const sample = Array.from(curve.evaluate(mid));
        if (b-a > .05) {
          assert.deepEqual(sample, Array.from(oldCurves[i].evaluate(mid)));
        } else if (size===4) {
          const prev = new THREE.Quaternion().fromArray(values,(j-1)*size);
          const next = new THREE.Quaternion().fromArray(values,j*size);
          const expected = prev.slerp(next,.5).normalize();
          assert.ok(expected.angleTo(new THREE.Quaternion().fromArray(sample).normalize())<1e-5);
          dense.add('rotation');
        } else {
          sample.forEach((v,k)=>assert.ok(Math.abs(v-(values[(j-1)*size+k]+values[j*size+k])/2)<1e-5));
          dense.add('position');
        }
      }
    });
    assert.equal(dense.size,2,row.title);
    skeleton.dispose();
  }
});
