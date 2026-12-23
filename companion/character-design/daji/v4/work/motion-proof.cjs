const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm")
const base=path.resolve("../../../frontend"),pkg=require('node:module').createRequire(path.join(base,'package.json')),ts=pkg('typescript'),T=pkg('three')
function load(name,m={}) {
 const src=fs.readFileSync(path.join(base,'src/engine',name+'.ts'),'utf8')
 const out=ts.transpileModule(src,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText, exports={}
 vm.runInNewContext(out,{exports,require:n=>m[n]||pkg(n),console,Float32Array})
 return exports
}
const mix=load('mixamo'),xk=load('xkMotion',{'./mixamo':mix})
async function main(){
 const tag=process.argv[2], data=JSON.parse(fs.readFileSync('work/'+tag+'-bones.json','utf8')), root=new T.Group()
 const bones=data.map(([name])=>Object.assign(new T.Bone(),{name}))
 data.forEach(([name,parent,p],i)=>{
   const prev=parent<0?[0,0,0]:data[parent][2]
   bones[i].position.set(p[0]-prev[0],p[1]-prev[1],prev[2]-p[2]);(parent<0?root:bones[parent]).add(bones[i])
 })
 root.scale.setScalar(.08);const rig=mix.createMixamoRig(root,'pmx',null)
 const pairs=rig.pairs.filter(x=>x.source.match(/Hand.+[123]/)).length
 let summary={tag,matchedFingerJoints:pairs},P=i=>bones[i].getWorldPosition(new T.Vector3())
 for(const name of ['idle-breathing','wave']){
  const doc=JSON.parse(fs.readFileSync('../../../assets/motions/'+name+'.xkmotion','utf8'))
  const clip=await xk.parseXkMotionDocument(doc,rig), mixer=new T.AnimationMixer(root);mixer.clipAction(clip).play()
  let worst=[0,0,0], where=[],frames={}
  for(let i=0;i<Math.ceil(clip.duration*30);i++){
   mixer.setTime(i/30);root.updateMatrixWorld(true)
   for(let hand of [52,88]) for(let k of [7,11,15,19]){
    let finger=hand+k
    for(let n=0;n<=2;n++){
     let a=P(finger+n).sub(P(n===0?hand:finger+n-1)), b=P(finger+n+1).sub(P(finger+n))
     let angle=a.angleTo(b)*180/Math.PI
     if(!Number.isFinite(angle))throw Error('invalid finger')
     if(angle>worst[n]){worst[n]=angle;where[n]=[i,data[finger+n][0]]}
    }
   }
   if([0,8,17,28,40,52].includes(i))frames[i]=bones.map(b=>b.quaternion.toArray())
  }
  mixer.stopAllAction()
  summary[name]={maxAngle:worst.map(a=>+a.toFixed(2)),where,frames:Math.ceil(clip.duration*30)}
  fs.writeFileSync('work/'+tag+'-'+name+'.json',JSON.stringify(frames))
 }
 console.log(summary)
 fs.writeFileSync('review/'+tag+'-hands.json',JSON.stringify(summary,null,2))
}
main().catch(e=>{console.error(e);process.exitCode=1})
