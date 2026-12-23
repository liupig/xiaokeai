// Run the stage's actual PMX and motion readers, no rendering or external requests.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.join(__dirname,'..'),pr=path.resolve(root,'../../..'),web=path.join(pr,'frontend'),lib=path.join(web,'node_modules');
const THREE=require(path.join(lib,'three'));
const {MMDLoader}=require(path.join(lib,'three-stdlib/loaders/MMDLoader.cjs'));
const {MMDAnimationHelper}=require(path.join(lib,'three-stdlib/animation/MMDAnimationHelper.cjs'));
const tag=process.argv[2]||'v25',folder=path.resolve(root,'..',tag),dir=path.join(pr,'assets/motions');
const sampled=process.argv.includes('--try');
const basis=JSON.parse(fs.readFileSync(sampled?path.join(__dirname,'arm-basis.json'):path.join(folder,'runtime/xiaokeai-pbr.json'),'utf8'));
const pmx=fs.readFileSync(path.join(sampled?path.join(root,'../v25'):folder,'runtime/Daji.pmx')),hash=crypto.createHash('sha256').update(pmx).digest('hex');
require(path.join(lib,'esbuild')).buildSync({stdin:{contents:"export {alignVmdArms} from './vmdArmBasis';export {createMixamoRig} from './mixamo';export {parseXkMotionDocument} from './xkMotion';",loader:'ts',resolveDir:path.join(web,'src/engine')},platform:'node',bundle:true,format:'cjs',outfile:path.join(__dirname,'temp/motionLib.cjs'),external:['three/examples/*']});
const {createMixamoRig,parseXkMotionDocument,alignVmdArms}=require('./temp/motionLib.cjs');
const arr=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
async function main(){
 const loader=new MMDLoader(),parser=loader._getParser(),data=parser.parsePmx(arr(pmx),true);
 loader.meshBuilder.materialBuilder.build=()=>new THREE.MeshBasicMaterial();
 const m=loader.meshBuilder.build(data,'');m.updateMatrixWorld(true);
 const bones=m.skeleton.bones, rig=createMixamoRig(m,'pmx',null);
 const bind=bones.map(b=>[b.position.clone(),b.quaternion.clone()]);
 function reset(){bones.forEach((b,i)=>{b.position.copy(bind[i][0]);b.quaternion.copy(bind[i][1])});m.updateMatrixWorld(true)}
 const clips={};
 for(const [name,file] of Object.entries({raise:'挥手（JONG配布）.vmd',idle:'idle-breathing.xkmotion',wave:'wave.xkmotion',clap:'clap-standing.xkmotion',cross:'抱胸思考.vmd',hello:'打招呼（缘分的天空配布）.vmd',pose:'3 原神成男 初始站立→双手摊手站立→初始站立.vmd',heart:'比心姿势.vmd'})){
  reset();
  const buffer=fs.readFileSync(path.join(dir,file)); const vmd=file.endsWith('.vmd');
  const clip=vmd?loader.animationBuilder.build(parser.parseVmd(arr(buffer),true),m):await parseXkMotionDocument(JSON.parse(buffer),rig);
  if(vmd)alignVmdArms(clip,sampled?basis:basis.vmdArmBasis);
  const anim=vmd?new MMDAnimationHelper():new THREE.AnimationMixer(m);
  if(vmd)anim.add(m,{animation:clip,physics:false});else anim.clipAction(clip).play();
  const frames=[],n=Math.min(560,Math.max(1,Math.ceil(clip.duration*30)));
  for(let i=0;i<n;i++){
   if(vmd)anim.update(i?1/30:.00001);else anim.setTime(i/30);
   m.updateMatrixWorld(true);
   const record={};bones.forEach((b,j)=>{
    if(j>214 && !b.name.startsWith('DajiScapula.'))return;
    const d=b.position.clone().sub(bind[j][0]);
    if(1-Math.abs(b.quaternion.w)>1e-10||d.lengthSq()>1e-10)record[j]=[...b.quaternion.toArray(),...d.toArray()];
   });frames.push(record);
  }
  console.log(name,n,clip.duration);
  clips[name]={file,frames,duration:clip.duration};
  if(vmd)anim.remove(m);else anim.stopAllAction();
 }
 fs.writeFileSync(path.join(__dirname,'temp',tag+'-clips.json'),JSON.stringify({hash,names:bones.map(b=>b.name),clips}));
}
main().catch(e=>{console.error(e);process.exitCode=1});
