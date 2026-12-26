// Articulated study mannequin. All solids, joints and rest offsets are built here in metres.
import * as T from 'three'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'

const here=path.dirname(fileURLToPath(import.meta.url)), wd=path.resolve(here,'../out/v12')
const catalog=JSON.parse(fs.readFileSync(path.join(wd,'tracks.json')))
const out=path.resolve(here,'../../artifacts/动作参考底模-12/动作人台.glb')
globalThis.FileReader=class{
  async readAsArrayBuffer(blob){this.result=await blob.arrayBuffer();this.onloadend?.()}
  async readAsDataURL(blob){this.result='data:'+blob.type+';base64,'+Buffer.from(await blob.arrayBuffer()).toString('base64');this.onloadend?.()}
}
const V=(...v)=>new T.Vector3(...v), bones=[], bindings={}, ids=new Map()
const pts=[],normal=[],joints=[],weights=[],shade=[],faces=[]
const shell=0xf4eede, lining=0x35405a, silver=0xbdc9d4, teal=0x168885, orange=0xef8452
function bone(parent,name,local,track){
 const b=new T.Bone();b.name=name;b.position.copy(local)
 if(parent)parent.add(b)
 b.updateWorldMatrix(true,false)
 if(track)bindings[track]=b
 ids.set(b,bones.length);bones.push(b)
 return b
}
function part(b,g,color){
 const p=g.getAttribute('position'),n=g.getAttribute('normal'),c=new T.Color(color)
 const world=b.getWorldPosition(V()),k=pts.length/3
 for(let i=0;i<p.count;i++){
  pts.push(world.x+p.getX(i),world.y+p.getY(i),world.z+p.getZ(i));normal.push(n.getX(i),n.getY(i),n.getZ(i))
  joints.push(ids.get(b),0,0,0);weights.push(1,0,0,0);shade.push(c.r,c.g,c.b)
 }
 if(g.index)for(const v of g.index.array)faces.push(v+k)
 else for(let i=0;i<p.count;i++)faces.push(k+i)
 g.dispose()
}
function oval(b,center,size,color=shell,rotation=null,n=20){
 const g=new T.SphereGeometry(1,n,Math.ceil(n*.7)).scale(...size)
 if(rotation)g.applyQuaternion(rotation)
 g.translate(...center);part(b,g,color)
}
function join(b,r,color=lining){oval(b,[0,0,0],[r,r,r],color,null,r<.014?10:20)}
// Rings ordered from bottom to top. Elliptical sections with independent depth offsets.
function hull(b,rings,color=shell,segments=30,orient=null){
 const pos=[],ind=[]
 rings.forEach(([y,w,depth,z=0],k)=>{
  for(let n=0;n<segments;n++){
   const t=2*Math.PI*n/segments;pos.push(w*Math.cos(t),y,z+depth*Math.sin(t))
   if(!k)continue
   const a=(k-1)*segments+n,b=(k-1)*segments+(n+1)%segments,c=a+segments,d=b+segments
   ind.push(a,c,b,b,c,d)
  }
 })
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(ind);g.computeVertexNormals()
 if(orient)g.applyQuaternion(orient)
 part(b,g,color)
}
function rod(b,dir,r0,r1,color=shell,pad=.6){
 const l=dir.length(),orientation=new T.Quaternion().setFromUnitVectors(V(0,1,0),dir.clone().normalize())
 const k0=r0*pad,k1=r1*pad
 hull(b,[[k0*.22,0,0],[k0*.5,.7*r0,.7*r0],[k0,r0,r0],[.39*l,(r0*.74+r1*.26),(r0*.74+r1*.26)],
 [.8*l,r1*1.04,r1*1.04],[l-k1,r1,r1],[l-k1*.55,r1*.83,r1*.83],[l-k1*.18,0,0]],color,r0<.014?10:24,orientation)
}
const root=bone(null,'Hips',V(0,1.062,-.014),'センター')
hull(root,[[-.1,0,0],[-.093,.068,.052],[-.058,.119,.078],[-.007,.132,.085],[.041,.113,.079],[.064,.091,.070],[.069,0,0]],shell)
const spine=bone(root,'Spine',V(0,.062,.004),'上半身'),chest=bone(spine,'Chest',V(0,.212,.004),'上半身2')
hull(spine,[[-.021,0,0],[-.017,.086,.064],[.038,.088,.066],[.109,.085,.067],[.19,.108,.079],[.233,.105,.072],[.241,0,0]],silver)
hull(spine,[[.01,.091,.068],[.024,.092,.069]],lining)
hull(spine,[[.032,.092,.069],[.04,.092,.069]],teal)
hull(chest,[[-.069,0,0],[-.05,.09,.071],[-.015,.111,.086],[.059,.131,.105,-.004],[.11,.134,.099,-.018],[.153,.121,.08,-.029],[.18,.075,.056,-.04],[.186,0,0,-.041]],shell)
oval(chest,[0,.102,.081],[.018,.018,.005],teal)
const neck=bone(chest,'Neck',V(0,.202,-.05),'首'),head=bone(neck,'Head',V(0,.091,.018),'頭')
oval(neck,[0,.018,0],[.048,.085,.048],lining)
hull(head,[[-.046,0,0,.036],[-.032,.046,.05,.035],[.013,.079,.082,.027],[.07,.095,.101,.018],[.122,.096,.095,.016],[.161,.083,.082,.014],[.192,.052,.054,.01],[.203,0,0,.01]],shell,40)
oval(head,[0,.073,.105],[.072,.035,.021],lining)
for(const side of [-1,1]){
 const a=side<0?'右':'左',p=side<0?'Right':'Left',color=side<0?orange:teal
 oval(head,[side*.028,.073,.124],[.005,.012,.003],0xc4f5e4)
 oval(head,[side*.092,.06,.008],[.012,.024,.021],silver)
 const thigh=bone(root,p+'UpperLeg',V(side*.084,0,0),a+'足')
 const sh=bone(thigh,p+'LowerLeg',V(0,-.4576,-.0168),a+'ひざ'),foot=bone(sh,p+'Foot',V(0,-.4904,-.0648),a+'足首')
 join(thigh,.052);join(sh,.041);join(foot,.029)
 rod(thigh,sh.position,.065,.044)
 rod(sh,foot.position,.046,.027)
 hull(foot,[[-.113,0,0,.062],[-.112,.047,.113,.062],[-.096,.05,.118,.061],[-.065,.047,.098,.046],[-.017,.036,.053,.009],[-.008,0,0,0]],lining,26)
 hull(foot,[[-.113,.046,.111,.062],[-.106,.05,.116,.062]],color,26)
 const shoulder=bone(chest,p+'Shoulder',V(side*.026,.168,-.063),a+'肩')
 const arm=bone(shoulder,p+'UpperArm',V(side*.077,0,0),a+'腕')
 const elbow=bone(arm,p+'LowerArm',V(side*.194,-.139,.004),a+'ひじ')
 const twist=bone(elbow,p+'ForearmTwist',V(side*.116,-.082,-.003),a+'手捩')
 const hand=bone(twist,p+'Hand',V(side*.0775,-.055,-.002),a+'手首')
 join(arm,.051);join(elbow,.033);join(hand,.021)
 rod(arm,elbow.position,.044,.032,shell,1.05)
 const lower=twist.position.clone().add(hand.position)
 rod(elbow,lower,.036,.021,shell,.93)
 const q=new T.Quaternion().setFromUnitVectors(V(0,1,0),V(side*.817,-.576,0))
 hull(twist,[[.054,.023,.023],[.07,.023,.023]],color,20,q)
 oval(hand,[side*.03,-.022,0],[.016,.04,.032],shell,q)
 const digits=[
  ['Thumb','親',[.004* -side,-.001,.005],[[.021,-.035,.03],[.015,-.017,.005],[.018,-.022,.011]]],
  ['Index','人',[side*.051,-.04,.024],[[.026,-.018,0],[.018,-.015,0],[.019,-.018,0]]],
  ['Middle','中',[side*.053,-.037,.009],[[.03,-.021,0],[.019,-.019,0],[.019,-.017,0]]],
  ['Ring','薬',[side*.052,-.036,-.0066],[[.025,-.02,0],[.016,-.016,0],[.015,-.014,0]]],
  ['Little','小',[side*.047,-.037,-.0205],[[.019,-.012,0],[.015,-.011,0],[.014,-.015,0]]]]
 for(const [name,d,base,offsets]of digits){
  let parent=hand,pos=V(...base)
  for(let k=0;k<3;k++){
   const idx=(d==='親'?'０１２':'１２３')[k]
   const j=bone(parent,p+name+(k+1),pos,a+d+'指'+idx)
   const [x,y,z]=offsets[k],v=V(side*x,y,z)
   const r=(d==='親'?.0092:d==='小'?.006:.0075)*(1-.09*k)
   join(j,.87*r,silver);rod(j,v,r,.91*r,shell,.34)
   if(k===2)oval(j,v.toArray(),[.87*r,.87*r,.87*r],shell,null,10)
   parent=j;pos=v
  }
 }
}
const geo=new T.BufferGeometry()
for(const [k,arr,size]of [['position',pts,3],['normal',normal,3],['color',shade,3],['skinWeight',weights,4]])geo.setAttribute(k,new T.Float32BufferAttribute(arr,size))
geo.setAttribute('skinIndex',new T.Uint16BufferAttribute(joints,4));geo.setIndex(faces)
const mesh=new T.SkinnedMesh(geo,new T.MeshStandardMaterial({vertexColors:true,roughness:.56,metalness:.045}))
mesh.name='StudyForm';mesh.add(root);mesh.bind(new T.Skeleton(bones));mesh.frustumCulled=false
const scene=new T.Scene();scene.add(mesh);scene.updateMatrixWorld(true)
const animations=catalog.map(({id,name,tracks})=>{
 const keys=[]
 for(const [k,b]of Object.entries(bindings)){
  const seq=tracks[k];if(!seq)throw Error(k)
  keys.push(new T.QuaternionKeyframeTrack(b.name+'.quaternion',seq.map(v=>v[0]/30),seq.flatMap(v=>v.slice(1))))
 }
 keys.push(new T.VectorKeyframeTrack('Hips.position',tracks.offset.map(v=>v[0]/30),tracks.offset.flatMap(v=>root.position.clone().add(V(...v.slice(1))).toArray())))
 return new T.AnimationClip(String(id).padStart(2,'0')+' '+name,-1,keys)
})
const bytes=await new GLTFExporter().parseAsync(scene,{binary:true,animations,onlyVisible:false,trs:true})
fs.writeFileSync(out,new Uint8Array(bytes))
const check=await new GLTFLoader().parseAsync(bytes,'')
if(check.animations.length!==catalog.length||!check.scene.getObjectByName('StudyForm')?.skeleton)throw Error('reload failed')
const mixer=new T.AnimationMixer(check.scene)
for(const clip of check.animations){
 const action=mixer.clipAction(clip).play();mixer.setTime(clip.duration*.51);check.scene.updateMatrixWorld(true)
 for(const b of check.scene.getObjectByName('StudyForm').skeleton.bones)if(!b.matrixWorld.elements.every(Number.isFinite))throw Error(b.name)
 action.stop()
}
console.log(animations.length+' clips / '+bones.length+' bones / '+faces.length/3+' faces / '+bytes.byteLength+' bytes')
