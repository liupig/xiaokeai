// Exercise the actual PMX with the project's MMDPhysics, Ammo WASM and PhysicsMotion.
const fs=require('fs'), path=require('path'), assert=require('assert');
const root=path.resolve(__dirname,'..'), web=path.resolve(root,'../../../frontend'), lib=path.join(web,'node_modules');
const THREE=require(path.join(lib,'three'));
const {MMDLoader}=require(path.join(lib,'three-stdlib/loaders/MMDLoader.cjs'));
const {MMDPhysics}=require(path.join(lib,'three-stdlib/animation/MMDPhysics.cjs'));
async function physicsStudy(){
 const tmp=path.join(__dirname,'temp');fs.mkdirSync(tmp,{recursive:true});
 fs.copyFileSync(path.join(web,'public/libs/ammo.wasm.js'),path.join(tmp,'ammo.cjs'));
 global.Ammo=await require('./temp/ammo.cjs')({wasmBinary:fs.readFileSync(path.join(web,'public/libs/ammo.wasm.wasm'))});
 require(path.join(lib,'esbuild')).buildSync({entryPoints:[path.join(web,'src/engine/physicsMotion.ts')],platform:'node',bundle:true,format:'cjs',outfile:path.join(tmp,'filter.cjs')});
 const {PhysicsMotion,isSmallPhysicsPart}=require('./temp/filter.cjs');
 const loader=new MMDLoader(), buf=fs.readFileSync(path.join(root,'runtime/Daji.pmx'));
 const data=loader._getParser().parsePmx(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),true);
 loader.meshBuilder.materialBuilder.build=()=>new THREE.MeshBasicMaterial();
 const mesh=loader.meshBuilder.build(data,'');mesh.updateMatrixWorld(true);
 const md=mesh.geometry.userData.MMD, bones=mesh.skeleton.bones,head=mesh.skeleton.getBoneByName('頭');
 const params=md.rigidBodies.map(b=>{
  if(b.type===0)return b;
  const tiny=isSmallPhysicsPart(bones[b.boneIndex]?.name??'');
  return {...b,positionDamping:Math.max(b.positionDamping,tiny ? .74 : .45),rotationDamping:Math.max(b.rotationDamping,tiny ? .97 : .82)};
 });
 const phy=new MMDPhysics(mesh,params,md.constraints);phy.world.getSolverInfo().set_m_numIterations(16);
 const groups=new Map();
 for(const {bone,params:b} of phy.bodies)if(b.type!==0&&bone&&b.boneIndex!==-1)groups.set(bone,b.type===1||groups.get(bone)===true);
 const anim=Array.from(groups,([b,move])=>{
  const tiny=isSmallPhysicsPart(b.name);let n=0;
  if(tiny)for(let o=b.parent;o;o=o.parent)if(isSmallPhysicsPart(o.name))n++;
  return {b,move,q:b.quaternion.clone(),p:b.position.clone(),m:new PhysicsMotion(tiny,b.position.length(),n)};
 });
 const ears=anim.filter(o=>/^(狐耳|耳绒)/.test(o.b.name));assert.equal(ears.length,12);
 const {position,skinIndex,skinWeight}=mesh.geometry.attributes;
 const probes={};let count=0;
 const idx=new Set(ears.map(o=>bones.indexOf(o.b)));
 for(let i=0;i<position.count;i++){
  let active=false,sum=0;
  for(let j=0;j<4;j++){
    const w=skinWeight.array[i*4+j];sum+=w;
    if(w>0&&idx.has(skinIndex.array[i*4+j]))active=true;
  }
  if(!active)continue;
  count++;assert(Math.abs(sum-1)<.00001);
  const side=position.getX(i)<0?'右':'左';
  const label='tip'+side;
  if(probes[label]===undefined||position.getY(i)>position.getY(probes[label]))probes[label]=i;
  const tuftWeight=[0,1,2,3].some(c=>bones[skinIndex.array[4*i+c]]?.name==='耳绒'+side+'2'&&skinWeight.array[4*i+c]>.55);
  if(tuftWeight){
   const k='fluff'+side;
   if(probes[k]===undefined||position.getY(i)>position.getY(probes[k]))probes[k]=i;
  }
 }
 assert.equal(Object.keys(probes).length,4);
 function restore(){for(const {b,p,q} of anim){b.position.copy(p);b.quaternion.copy(q)}mesh.updateMatrixWorld(true)}
 function sample(){return Object.fromEntries(Object.entries(probes).map(([k,i])=>{
  const v=new THREE.Vector3().fromBufferAttribute(position,i);
  mesh.applyBoneTransform(i,v);return [k,head.worldToLocal(mesh.localToWorld(v))];
 }))}
 const anchors=JSON.parse(fs.readFileSync(path.join(tmp,'anchors.json'),'utf8'));
 const locked={};
 function headPoint(i){
  assert.equal(skinIndex.getX(i),bones.indexOf(head));assert.equal(skinWeight.getX(i),1);
  const pt=new THREE.Vector3().fromBufferAttribute(position,i);
  mesh.applyBoneTransform(i,pt);
  return head.worldToLocal(mesh.localToWorld(pt));
 }
 const refs=Object.entries(anchors).map(([key,ids])=>{
   locked[key]={vertices:ids.length,peakDriftMM:0};
   return [key,ids.map(id=>[id,headPoint(id)])];
 });
 function checkRoots(){
  for(const [key,list] of refs)for(const [id,rest] of list){
    const drift=headPoint(id).distanceTo(rest)*80;
    locked[key].peakDriftMM=Math.max(locked[key].peakDriftMM,drift);
    assert(drift<.001);
  }
 }
 const rest=sample();phy.warmup(60);restore();
 const stress=process.argv.includes('--stress');
 const dt=1/65, snaps=[],trace=[];
 const frames=[0,18,26,64,80,110,118,305];
 for(let i=-130;i<=305;i++){
  const r=i<=0?0:i<=26?i/26:i<=36?1:i<=80?1-2*(i-36)/44:i<=90?-1:i<=110?(i-110)/20:0;
  const yaw=(stress ? .81 : .544)*r,tilt=stress?-.32*Math.sin(Math.PI*r*1.38):.122*Math.abs(r);
  head.quaternion.setFromEuler(new THREE.Euler(tilt,yaw,0,'YXZ'));mesh.updateMatrixWorld(true);
  phy.update(dt);
  for(const {b,m,q,p} of anim)m.sample(b,q,p,dt);
  restore();
  const sampleBones={};
  for(const {b,m,move} of anim){
   b.quaternion.multiply(m.rotation);if(move)b.position.add(m.offset);
   if(frames.includes(i))sampleBones[b.name]={q:m.rotation.toArray(),t:move?m.offset.toArray():[0,0,0]};
  }
  mesh.updateMatrixWorld(true);
  const points=sample();
  if(i>=0){trace.push(points);checkRoots();}
  if(frames.includes(i))snaps.push({i,yaw,tilt,bones:sampleBones,points:Object.fromEntries(Object.entries(points).map(([k,v])=>[k,v.toArray()]))});
  restore();
 }
 const stats={};
 for(const k of Object.keys(probes)){
  const mm=v=>v*80;const delta=trace.map(p=>mm(p[k].distanceTo(trace[0][k])));
  const step=trace.slice(1).map((p,i)=>mm(p[k].distanceTo(trace[i][k])));
  stats[k]={gravityMM:mm(rest[k].distanceTo(trace[0][k])),peakMM:Math.max(...delta),maxFrameMM:Math.max(...step),endErrorMM:delta.at(-1),lastSecondPeakMM:Math.max(...delta.slice(-65))};
 }
 const result={modelSHA256:require('crypto').createHash('sha256').update(buf).digest('hex'),test:'Full skinned PMX / MMDPhysics / Ammo / PhysicsMotion, head-local probes. Simulation time samples, without frame interpolation.',hz:65,warmup:60,presettle:130,steps:trace.length,modelVertices:position.count,activeEarVertices:count,earBodies:ears.length,earNames:ears.map(o=>o.b.name),stats,probes,snaps,locked};
 fs.writeFileSync(path.join(root,stress?'review/physics-stress.json':'review/physics.json'),JSON.stringify(result,null,2));console.log(stats);
 for(const v of Object.values(stats))assert(v.peakMM>0&&v.peakMM<36&&v.lastSecondPeakMM<1.5);
}
physicsStudy().catch(err=>{console.error(err);process.exitCode=1});
