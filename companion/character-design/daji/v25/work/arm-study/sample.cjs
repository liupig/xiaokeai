// Run the stage's actual PMX and motion readers, no rendering or external requests.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.join(__dirname,'../..'),pr=path.resolve(root,'../../..'),web=path.join(pr,'frontend'),lib=path.join(web,'node_modules');
const THREE=require(path.join(lib,'three'));
const {MMDLoader}=require(path.join(lib,'three-stdlib/loaders/MMDLoader.cjs'));
const {MMDAnimationHelper}=require(path.join(lib,'three-stdlib/animation/MMDAnimationHelper.cjs'));
const tag=process.argv[2]||'v25',folder=path.resolve(root,'..',tag),dir=path.join(pr,'assets/motions');
const sampled=process.argv.includes('--try');
const native=tag==='native'; const src=path.join(pr,'character-design/deepseek-whale-maid/v37/runtime');
const basis=native?{}:JSON.parse(fs.readFileSync(sampled?path.join(__dirname,'arm-basis.json'):path.join(folder,'runtime/xiaokeai-pbr.json'),'utf8'));
const pmx=fs.readFileSync(native?path.join(src,fs.readdirSync(src).find(n=>n.endsWith('.pmx'))):path.join(sampled?path.join(root,'../v24'):folder,'runtime/Daji.pmx')),hash=crypto.createHash('sha256').update(pmx).digest('hex');
require(path.join(lib,'esbuild')).buildSync({stdin:{contents:"export {alignVmdArms} from './vmdArmBasis';export {createMixamoRig} from './mixamo';export {parseXkMotionDocument} from './xkMotion';",loader:'ts',resolveDir:path.join(web,'src/engine')},platform:'node',bundle:true,format:'cjs',outfile:path.join(__dirname,'../temp/motionLib.cjs'),external:['three/examples/*']});
const {createMixamoRig,parseXkMotionDocument,alignVmdArms}=require('../temp/motionLib.cjs');
const arr=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
async function main(){
 const loader=new MMDLoader(),parser=loader._getParser(),data=parser.parsePmx(arr(pmx),true);
 loader.meshBuilder.materialBuilder.build=()=>new THREE.MeshBasicMaterial();
 const m=loader.meshBuilder.build(data,'');m.updateMatrixWorld(true);
 const bones=m.skeleton.bones, rig=createMixamoRig(m,'pmx',null);
 const bind=bones.map(b=>[b.position.clone(),b.quaternion.clone()]);
 function reset(){bones.forEach((b,i)=>{b.position.copy(bind[i][0]);b.quaternion.copy(bind[i][1])});m.updateMatrixWorld(true)}
 const clips={};
 const chosen=process.argv[3];
 const files=chosen?[chosen]:fs.readdirSync(dir,{recursive:true}).filter(f=>/\.vmd$/i.test(f)&&/招呼|举手|挥手|摆手|Greeting|Stretching|Yawn|Beckoning|wave|[Tt]alking|Idle|Reacting|Pointing|[Hh]appy|可爱|姿势|轻拍|ye[aA]h/.test(f));
 function capture(file,slotExtra){
  const geo=m.geometry;
  const slot=slotExtra??data.materials.findIndex(mat=>mat.name===(native?'Up_Skin':'Skin'));
  if(slot<0)throw Error('Missing body');
  const group=geo.groups[slot];
  const tri=geo.index.array.slice(group.start,group.start+group.count);
  let min=Infinity,max=-1; for(let t of tri){min=Math.min(t,min);max=Math.max(t,max)}
  const P=geo.attributes.position,N=geo.attributes.normal,IX=geo.attributes.skinIndex,W=geo.attributes.skinWeight;
  const out=new Float32Array((max+1-min)*20);
  m.skeleton.update();
  const pos=new THREE.Vector3(),nor=new THREE.Vector3(),mix=new THREE.Vector3(),mat=new THREE.Matrix3(),tr=new THREE.Matrix4();
  const mats=bones.map((b,i)=>new THREE.Matrix3().setFromMatrix4(tr.fromArray(m.skeleton.boneMatrices,i*16)));
  for(let i=min;i<=max;i++){
   pos.fromBufferAttribute(P,i);nor.fromBufferAttribute(N,i);mix.set(0,0,0);
   let off=(i-min)*20;pos.toArray(out,off);nor.toArray(out,off+3);
   for(let k=0;k<4;k++){let id=IX.array[4*i+k],w=W.array[4*i+k];out[off+12+k]=id;out[off+16+k]=w;if(w>1e-7)mix.addScaledVector(a.copy(nor).applyMatrix3(mats[id]),w)}
   m.applyBoneTransform(i,pos);pos.toArray(out,off+6);mix.normalize().toArray(out,off+9)
  }
  const indices=Uint32Array.from(tri,t=>t-min);
  fs.writeFileSync(path.join(__dirname,tag+'-'+file+'.bin'),Buffer.from(out.buffer));
  fs.writeFileSync(path.join(__dirname,tag+'-'+(slotExtra?file+'-':'')+'f.bin'),Buffer.from(indices.buffer));
 }
 const show=[21,22,23,78,83,88,94,95,99,102,107,42], res=[];
 const a=new THREE.Vector3(),b=new THREE.Vector3(),c=new THREE.Vector3();
 function get(j){return a.setFromMatrixPosition(bones[j].matrixWorld).toArray()}
 for(const file of files){
  reset();
  const buf=fs.readFileSync(path.join(dir,file)),clip=loader.animationBuilder.build(parser.parseVmd(arr(buf),true),m);
  if(!native)alignVmdArms(clip,basis.vmdArmBasis);
  const anim=new MMDAnimationHelper();anim.add(m,{animation:clip,physics:false});
  const n=Math.max(1,Math.ceil(clip.duration*30)),frames=[];let best={score:1e5};
  let count=0;
  for(let i=0;i<n;i++){
   anim.update(i?1/30:.00001);m.updateMatrixWorld(true);
   const [sx,sy,sz]=get(78),[ex,ey,ez]=get(83),[wx,wy,wz]=get(88);
   const [hx,hy,hz]=get(23),[nx,ny,nz]=get(22);
   const [mx,my,mz]=get(99),[tx,ty,tz]=get(94),[fx,fy,fz]=get(102);
   if(chosen&&i===28){capture('arm');if(native)for (let j of [69,78,79,80,81])capture('sleeve'+j,j);}
   const score=Math.hypot((ex-sx)-.10,(ey-sy)-2.18,(wx-ex)+.40,(wy-ey)-2.45,(mx-wx)+.26,(my-wy)-.76,(tx-wx)+.85,(ty-wy)-.53,(fx-wx)+.57,(fy-wy)-1.71,.7*(hx-sx+2.42),.7*(hy-sy-1.4),1.2*(hx-nx+.44),.65*(mz-wz));
   if(score<best.score)best={file,i,score,positions:show.map(get)};
   if(wy-sy>3.9)count++;
   if(chosen && (!process.argv[4] || Math.abs(i-Number(process.argv[4]))<=3)){
    const record={};bones.forEach((b,j)=>{
     if(j>214&&!b.name.startsWith('DajiScapula.'))return;
     const d=b.position.clone().sub(bind[j][0]);
     if(1-Math.abs(b.quaternion.w)>1e-10||d.lengthSq()>1e-10)record[j]=[...b.quaternion.toArray(),...d.toArray()];
    });frames.push({i,record,positions:show.map(get)})
   }
  }
  anim.remove(m);res.push({...best,n,count});
  if(chosen)fs.writeFileSync(path.join(__dirname,tag+'.json'),JSON.stringify({hash,file,show,frames}));
 }
 res.sort((a,b)=>a.score-b.score);
 if(!chosen)fs.writeFileSync(path.join(__dirname,'matches.json'),JSON.stringify(res,null,1));
 console.log(res.slice(0,10).map(x=>[x.file,x.i,x.n,x.score.toFixed(3),x.count]));
}
main().catch(e=>{console.error(e);process.exitCode=1});
