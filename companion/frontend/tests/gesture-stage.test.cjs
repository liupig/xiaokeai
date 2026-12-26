const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const THREE = require('three');
const manifest = require('../../assets/motions/xiaokeai-original/manifest.json');

function load(moduleName) {
  const source = fs.readFileSync(path.join(__dirname, '../src/engine', moduleName + '.ts'), 'utf8');
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const engine = {};
  vm.runInNewContext(compiled.outputText, {
    exports: engine, require: id => id.endsWith('manifest.json') ? { default: manifest }
      : id.endsWith('.json') ? { default: require('../src/engine/'+id) }
      : id.startsWith('./') ? load(id.slice(2)) : require(id),
  });
  return engine;
}

function rig() {
  const model = new THREE.SkinnedMesh();
  const joints = [];
  for (const [side,x] of [['左', .1], ['右', -.1]]) {
    for (const [name,y] of [['足',1.06], ['足首',.113], ['ひざ',.55], ['つま先',.01],
      ['ひじ',1.2], ['手首',1.32], ['中指１',1.37], ['人指３',1.46], ['頭',1.6]]) {
      const bone = new THREE.Bone();
      bone.name = name === '頭' ? name : side + name;
      bone.position.set(x, y, .05);
      if (name === '頭' && x > 0) continue;
      model.add(bone);
      joints.push(bone);
    }
  }
  model.skeleton = new THREE.Skeleton(joints);
  return model;
}

test('props are scoped to this pack, follow the rig and clear after switching or stopping', () => {
  const { GestureProps, stageMotion } = load('gestureProps');
  const model = rig();
  const props = new GestureProps(model);
  const visible = () => props.root.children.filter(p => p.visible).map(p => p.name).sort();
  for (const row of manifest.motions.filter(r => r.props.length)) {
    const url = '/assets/motions/xiaokeai-original/' + encodeURIComponent(row.file) + '?t=0';
    props.update(url, row.previewFrame / manifest.fps);
    assert.deepEqual(visible(), [...row.props].sort(), row.file);
    for (const part of props.root.children) {
      part.updateMatrixWorld(true);
      assert.ok(part.matrixWorld.elements.every(Number.isFinite));
    }
    assert.equal(stageMotion(url.replace('xiaokeai-original', 'other')), undefined);
    props.update('', 0);
    assert.deepEqual(visible(), []);
  }
  assert.equal(stageMotion('/assets/motions/xiaokeai-original/%'), undefined);
  props.dispose();
});

test('paper and butterfly props can seek backwards and leave no end frame residue', () => {
  const { GestureProps } = load('gestureProps');
  const props = new GestureProps(rig());
  for (const id of [206, 207, 208]) {
    const row = manifest.motions[id-1];
    const url = '/assets/motions/xiaokeai-original/' + encodeURIComponent(row.file);
    const frame = id === 208 ? 96 : row.previewFrame;
    props.update(url, 0);
    const obj = props.root.getObjectByName(row.props[0]);
    assert.equal(obj.visible, false);
    props.update(url, frame / manifest.fps);
    assert.equal(obj.visible, true);
    obj.updateMatrixWorld(true);
    const pose = obj.matrixWorld.clone();
    props.update(url, row.lastFrame / manifest.fps);
    assert.equal(obj.visible, false);
    props.update(url, frame / manifest.fps);
    obj.updateMatrixWorld(true);
    assert.ok(pose.equals(obj.matrixWorld));
  }
  props.dispose();
});

test('a gesture only raises supported facial weights for the render pass', () => {
  const { GestureFace } = load('gestureFace');
  const model = rig();
  model.morphTargetDictionary = { 'にこり': 0, '笑い': 1, 'あ': 2 };
  model.morphTargetInfluences = [.05, .85, .6];
  const face = new GestureFace(model);
  const row = manifest.motions[172];
  face.apply(row, row.previewFrame);
  assert.deepEqual(model.morphTargetInfluences, [.66, .85, .6]);
  face.restore();
  assert.deepEqual(model.morphTargetInfluences, [.05, .85, .6]);
  face.apply(row, row.lastFrame);
  assert.deepEqual(model.morphTargetInfluences, [.05, .85, .6]);
});

test('floor occlusion tracks lifted feet and respects a hidden floor or missing ankles', () => {
  const { StageContact } = load('stageContact');
  const model = rig(), key = new THREE.DirectionalLight();
  const contact = new StageContact(model);
  contact.update(key, 1.2, .9);
  const uniforms = contact.surface.material.uniforms;
  assert.equal(contact.surface.visible, true);
  assert.equal(uniforms.opacity.value, .9);
  assert.equal(uniforms.ankles.value[0].y, 0);
  model.skeleton.getBoneByName('右足首').position.y += .14;
  contact.update(key, 1.2, .9);
  assert.ok(Math.abs(uniforms.ankles.value[0].y - .14) < 1e-6);
  contact.update(key, 1.2, 0);
  assert.equal(contact.surface.visible, false);
  contact.dispose();
  model.skeleton.getBoneByName('右足首').name = 'missing';
  const partial = new StageContact(model);
  partial.update(key, 1.2, .9);
  assert.equal(partial.surface.visible, false);
  partial.dispose();
});


test('accessories retain physical anchors and compact material batches', () => {
  const {stool, phone, watch, cup}=load('gestureModels');
  const bounds = {};
  for (const build of [stool, phone, watch, cup]) {
    const g=new THREE.Group();
    build(g);
    assert.ok(g.children.length<=12, 'batch static details by finish');
    bounds[build.name]=new THREE.Box3().setFromObject(g);
    let tris=0;
    for(const m of g.children){
      const {position,normal,uv}=m.geometry.attributes;
      for(const a of [position,normal,uv]) assert.ok(a.array.every(Number.isFinite));
      tris+=(m.geometry.index?.count ?? position.count)/3;
    }
    assert.ok(tris<30000,build.name+': '+tris);
  }
  assert.ok(Math.abs(bounds.stool.min.y+.498)<1e-5);
  assert.ok(bounds.stool.max.y<.011);
  assert.ok(Math.abs(bounds.cup.max.y-.066)<.001);
  assert.ok(bounds.phone.max.x<=.044 && bounds.phone.max.y<=.083 && bounds.phone.min.y>=-.083);
  assert.ok(bounds.watch.max.z<.045 && bounds.watch.min.z>-.039);
});

test('tea stays level during both sips and when scrubbing', () => {
  const {GestureProps}=load('gestureProps');
  const props=new GestureProps(rig());
  for(const id of [91,123]) {
    const row=manifest.motions.find(x=>x.id===id);
    const url='/assets/motions/xiaokeai-original/'+encodeURIComponent(row.file);
    for (const frame of [row.previewFrame,59,82,88,97,111,70,row.previewFrame]) {
      props.update(url,frame/manifest.fps);
      const cup=props.root.getObjectByName('水杯');
      if(!cup.visible)continue;
      const liquid=cup.getObjectByName('Tea');
      props.root.updateMatrixWorld(true);
      const normal=new THREE.Vector3(0,1,0).transformDirection(liquid.matrixWorld);
      assert.ok(normal.y>.999999);
      const box=new THREE.Box3().setFromBufferAttribute(liquid.geometry.attributes.position).applyMatrix4(liquid.matrix);
      assert.ok(box.max.y<.064 && box.min.y>-.051);
    }
  }
  props.dispose();
});

test('drinking locks either palm to the cup, keeps the liquid level, and restores the animation pose', () => {
  const {GestureProps}=load('gestureProps');
  const pose=require('../src/engine/cupGripPose.json');
  for (const [id,side,sign,frames] of [[91,'右',1,[32,70,82,90,32]],[123,'左',-1,[70,105,125,70]]]) {
    const model=new THREE.SkinnedMesh();
    const joints=[];
    function add(parent,n,x,y,z) {
      const b=new THREE.Bone();
      parent.add(b);b.name=n;b.position.set(x,y,z);joints.push(b);
      return b;
    }
    add(model,'頭',0,1.61,-.04);
    add(model,'右足',-.1,1.064,0);
    add(model,'右足首',-.1,.116,0);
    const arm=add(model,side+'腕',-sign*.128,1.43,0);
    const elbow=add(arm,side+'ひじ',-sign*.07,-.22,.068);
    const twist=add(elbow,side+'手捩',sign*.09,.11,.07);
    const wrist=add(twist,side+'手首',sign*.059,.075,.048);
    for(const key of Object.keys(pose.fingers))add(wrist,side+key,-sign*.053,-.037,.009);
    model.skeleton=new THREE.Skeleton(joints);
    const props=new GestureProps(model);
    const filename=manifest.motions[id-1].file;
    const url='/assets/motions/xiaokeai-original/'+encodeURIComponent(filename);
    const old=joints.map(b=>b.quaternion.clone());
    let first;
    for(const f of frames){
      props.update(url,f/30);
      props.root.updateMatrixWorld(true);
      const cup=props.root.getObjectByName('水杯');
      assert.ok(cup.visible);
      const tea=cup.getObjectByName('Tea');
      assert.ok(new THREE.Vector3(0,1,0).transformDirection(tea.matrixWorld).y>.99999);
      const delta=wrist.getWorldPosition(new THREE.Vector3()).applyMatrix4(cup.matrixWorld.clone().invert());
      const target=new THREE.Vector3(...pose.offset);target.x*=sign;
      assert.ok(delta.distanceTo(target)<1e-5,'wrist must not slip');
      if(f===frames[0]){
        if(first)assert.ok(first.equals(cup.matrixWorld));
        first=cup.matrixWorld.clone();
      }
      props.restore();
      joints.forEach((b,j)=>assert.ok(old[j].equals(b.quaternion)));
    }
    props.update(url,frames[1]/30);
    props.update('',0);
    joints.forEach((b,j)=>assert.ok(old[j].equals(b.quaternion)));
    assert.equal(props.root.getObjectByName('水杯').visible,false);
    props.dispose();
  }
});
