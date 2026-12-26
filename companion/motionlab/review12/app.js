import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
const $=k=>document.getElementById(k)
const {rows,decisions,glb}=JSON.parse($('catalog').textContent)
const video=$('film'),host=$('mount'),server=document.documentElement.dataset.mode==='server'
const format='xiaokeai-basis-12',pad=k=>String(k).padStart(2,'0')
let doc={format,current:rows[0].key,entries:{}},pending=Promise.resolve(),row=rows[0],old=false,tab=0,seq=0,saveNo=0,zoom=false,blocked=false
let renderer,scene,cam,orbit,model,mixer,action,ground,frame=-1
const mint=0x168885
function init3d(){
 renderer=new T.WebGLRenderer({canvas:$('figure'),antialias:true,alpha:true})
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.7));renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
 scene=new T.Scene();cam=new T.PerspectiveCamera(32,1,.08,30)
 orbit=new OrbitControls(cam,renderer.domElement);orbit.enablePan=false;orbit.minDistance=1.3;orbit.maxDistance=6;orbit.minPolarAngle=.43;orbit.maxPolarAngle=2.62;orbit.enableDamping=true
 orbit.addEventListener('start',()=>{for(const b of document.querySelectorAll('[data-a]'))b.classList.remove('on')})
 const sun=new T.DirectionalLight(0xfff6e8,2.05);sun.position.set(-2,4,3);sun.target.position.set(0,1,0)
 sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.bias=-.00025;sun.shadow.normalBias=.004
 Object.assign(sun.shadow.camera,{left:-1.6,right:1.6,bottom:-1.6,top:1.6,near:.5,far:10});sun.shadow.camera.updateProjectionMatrix()
 const rim=new T.DirectionalLight(0xc5e4ff,1.35);rim.position.set(1,2,-2)
 scene.add(new T.HemisphereLight(0xf1f8ff,0x9baabb,1.75),sun,sun.target,rim)
 ground=new T.Mesh(new T.CylinderGeometry(1.14,1.16,.06,90),new T.MeshStandardMaterial({color:0xd0dce0,roughness:1}))
 ground.position.y=-.03;ground.receiveShadow=true;scene.add(ground)
 const ring=new T.Mesh(new T.RingGeometry(.825,.83,96),new T.MeshBasicMaterial({color:0x94b5b7}));ring.rotation.x=-Math.PI/2;ring.position.y=.001;scene.add(ring)
 const blob=Uint8Array.from(atob(glb),c=>c.charCodeAt(0))
 return new GLTFLoader().parseAsync(blob.buffer,'').then(data=>{
  model=data;scene.add(model.scene);mixer=new T.AnimationMixer(model.scene)
  model.scene.traverse(m=>{if(m.isMesh){m.castShadow=true;m.receiveShadow=true;m.frustumCulled=false}})
  const size=()=>{const w=host.clientWidth,h=$('figure').clientHeight;cam.aspect=w/h;cam.updateProjectionMatrix();renderer.setSize(w,h,false);view(0)}
  new ResizeObserver(size).observe(host);size()
  renderer.setAnimationLoop(()=>{
   if(document.hidden)return
   orbit.update()
   if(action&&!video.seeking&&video.readyState>=1){action.time=Math.min(row.frames/30,Math.max(0,now()/30));mixer.update(0)}
   renderer.render(scene,cam)
   if(!video.seeking)clock()
  })
 })
}
function view(a){
 if(!orbit)return
 const h=zoom?1.405:1.015,d=(zoom?2.22:3.87)*Math.max(1,1/cam.aspect),rad=a*Math.PI/180
 cam.position.set(d*Math.sin(rad),h+.045*d,d*Math.cos(rad));orbit.target.set(0,h,0)
 orbit.maxDistance=Math.max(6,d+.3);orbit.update()
 for(const b of document.querySelectorAll('[data-a]'))b.classList.toggle('on',+b.dataset.a===a)
}
const status=k=>doc.entries[k]?.tags?.[0]||''
function save(withMark=false){
 doc.current=row.key
 if(blocked){$('saved').textContent='请导出标记';return}
 if(!server){try{localStorage.setItem(format,JSON.stringify(doc));$('saved').textContent='已存浏览器'}catch{$('saved').textContent='请导出标记'}return}
 const n=++saveNo,body=JSON.stringify({format,current:row.key,entries:withMark?{[row.key]:doc.entries[row.key]}:{}})
 pending=pending.then(async()=>{
  const r=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body,keepalive:true})
  if(!r.ok)throw Error()
  if(n===saveNo)$('saved').textContent='已存本机'
 }).catch(()=>{blocked=true;$('saved').textContent='保存失败，请导出'})
}
function mark(tag){
 const next=tag?(tag===status(row.key)?'':tag):status(row.key)
 doc.entries[row.key]={seen:true,flagged:next==='要调整',note:$('note').value,tags:next?[next]:[],atSec:Math.min(now(),row.frames)/30}
 video.pause();save(true);list()
}
function list(){
 const box=$('list'),top=box.scrollTop;box.replaceChildren()
 $('ok').classList.toggle('on',status(row.key)==='可用');$('adjust').classList.toggle('on',status(row.key)==='要调整')
 $('bases').classList.toggle('on',tab===0);$('choices').classList.toggle('on',tab===1)
 $('hint').textContent=tab?'8 段用于新底模，4 段只取手形，4 段需要重做支撑。':row.edition+' · 点击时间轴下的阶段，可停在对应姿势。'
 if(!tab)for(const c of rows.filter(c=>c.variant===row.variant)){
  const el=document.createElement('button')
  el.className='choice'+(c===row?' sel':'')
  el.innerHTML='<span class="no">'+pad(c.id)+'</span><img alt="" src="'+c.thumb+'"><div class="grow"><strong>'+c.name+'</strong><small>'+ (c.frames/30).toFixed(1)+' 秒 · 参考 '+pad(c.ref)+'</small></div><em class="'+(status(c.key)==='要调整'?'warn':'')+'">'+status(c.key)+'</em>'
  el.onclick=()=>choose(c);box.append(el)
 }else decisions.forEach(([kind,title,why],i)=>{
  const c=rows.find(c=>c.ref===i+1),el=document.createElement('div')
  el.className='reason r'+['底模','局部参考','需重做支撑'].indexOf(kind)
  el.innerHTML='<div class="line"><span class="num">'+pad(i+1)+'</span><strong class="grow">'+title+'</strong><span class="chip">'+kind+'</span></div><p>'+why+'</p>'
  if(c){const btn=document.createElement('button');btn.textContent='看新底模';btn.onclick=()=>{tab=0;old=false;choose(c)};el.append(btn)}
  box.append(el)
 })
 box.scrollTop=top
}
function now(){return Number.isFinite(video.currentTime)?video.currentTime*30*(old?row.frames/row.refFrames:1):0}
function clock(){
 const f=Math.min(row.frames-1,Math.floor(now()+.00001))
 if(f===frame)return
 frame=f;$('clock').textContent=(f/30).toFixed(2)+'s';$('scrub').value=f
 const j=row.beats.filter(t=>t<=f).length
 Array.from($('phases').children).forEach((b,k)=>b.classList.toggle('on',j===k))
}
function play(){video.play().catch(e=>{if(e.name!=='AbortError')$('play').textContent='播放'})}
function toggle(){if(video.paused)play();else video.pause()}
function frameAt(f){
 const v=Math.min(row.frames-1,Math.max(0,f))
 video.pause();video.currentTime=(v+.01)/30*(old?row.refFrames/row.frames:1);clock()
}
function rate(){video.playbackRate=+$('speed').value*(old?row.refFrames/row.frames:1)}
function load(f=0,run=true){
 const n=++seq
 $('old').classList.toggle('on',old);$('new').classList.toggle('on',!old)
 $('label').textContent=old?'原舞 '+pad(row.ref)+' · 按进度对照':'角色实播 · '+row.edition
 $('caption').textContent=old?'右边是原舞截取，按新动作总时长变速，仅对比动作思路。'+decisions[row.ref-1][2]:['重新编排关节角度、重心和起落。两边同步播放，左侧可旋转查看关节。','左右手交换，肩、头部和重心同步换边。双手动作可对比先后顺序。','以标准版 88% 的速度重排，在核心动作上再延长 0.4 秒。'][row.variant]
 video.pause();frame=-1
 video.onloadedmetadata=()=>{
  if(n!==seq)return
  rate();video.currentTime=f/30*(old?row.refFrames/row.frames:1);clock();if(run)play()
 }
 video.src=old?(server?'/ref/'+row.ref+'.mp4':'../舞蹈动作取样-11/审片素材/v'+(100+row.ref)+'.mp4'):row.src
 video.load()
}
function choose(c,persist=true){
 row=c
 Array.from($('variants').children).forEach((btn,i)=>{
   btn.classList.toggle('on',i===row.variant)
   btn.onclick=()=>{old=false;choose(rows[i*8+row.id-1])}
 })
 $('download').download=pad(c.id)+' '+c.name+' '+c.edition+'.vmd'
 $('download').href=server?'/base/'+c.key+'.vmd':c.file
 $('model').href=server?'/form.glb':'动作人台.glb'
 if(mixer){
  mixer.stopAllAction();action=mixer.clipAction(model.animations[c.clip]);action.reset().setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();action.paused=true;action.time=0;mixer.update(0)
 }
 $('number').textContent=pad(c.id);$('title').textContent=c.name;$('use').textContent=c.use
 $('source').textContent='原舞 '+pad(c.ref)+' · '+c.source
 $('length').textContent=(c.frames/30).toFixed(2)+'s';$('scrub').max=c.frames-1;$('note').value=doc.entries[c.key]?.note||''
 const phases=$('phases');phases.replaceChildren()
 const t=[0,...c.beats,c.frames]
 c.phases.forEach((title,i)=>{
  const btn=document.createElement('button');btn.textContent=title;btn.onclick=()=>frameAt(i===2?c.peak:Math.round(t[i]*.32+t[i+1]*.68));phases.append(btn)
 })
 list();load()
 if(persist)save()
}
function move(d){choose(rows[row.variant*8+(row.id-1+d+8)%8])}
function compare(v){if(v===old)return;const f=now(),run=!video.paused;old=v;load(f,run)}
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('peak').onclick=()=>frameAt(row.peak)
$('speed').onchange=rate;$('mode').onchange=()=>{video.loop=$('mode').value==='loop';if(video.ended&&video.loop)play()}
$('play').onclick=video.onclick=toggle;video.loop=true
video.onplay=()=>$('play').textContent='暂停';video.onpause=()=>$('play').textContent='播放'
video.onended=()=>{if($('mode').value==='all'&&row.id<8)move(1)}
video.onseeked=clock;video.ontimeupdate=clock
$('scrub').oninput=()=>frameAt(+$('scrub').value)
$('ok').onclick=()=>mark('可用');$('adjust').onclick=()=>mark('要调整')
$('note').onfocus=()=>video.pause();$('note').oninput=()=>mark()
$('bases').onclick=()=>{tab=0;list()};$('choices').onclick=()=>{tab=1;list();$('list').scrollTop=0}
$('old').onclick=()=>compare(true);$('new').onclick=()=>compare(false)
for(const b of document.querySelectorAll('[data-a]'))b.onclick=()=>view(+b.dataset.a)
$('zoom').onclick=()=>{zoom=!zoom;$('zoom').textContent=zoom?'全身':'近看';view(orbit?orbit.getAzimuthalAngle()*180/Math.PI:0)}
$('export').onclick=()=>{
 const entries=rows.filter(c=>doc.entries[c.key]).map(c=>({id:c.id,name:c.name,ref:c.ref,hash:c.hash,...doc.entries[c.key]}))
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({format,entries},null,2)],{type:'application/json'}))
 a.download='动作底模12-标记.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
document.addEventListener('keydown',e=>{
 if(/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)||e.altKey||e.ctrlKey||e.metaKey)return
 if(e.code==='Space')toggle()
 else if(e.key==='ArrowRight')move(1)
 else if(e.key==='ArrowLeft')move(-1)
 else if(e.key===','||e.key==='.')frameAt(+$('scrub').value+(e.key===','?-1:1))
 else return
 e.preventDefault()
})
async function start(){
 try{
  const saved=server?await (await fetch('/api/review')).json():JSON.parse(localStorage.getItem(format)||'null')
  if(saved?.format===format)doc=saved
  $('saved').textContent=server?'独立标记':'浏览器标记'
 }catch{blocked=true;$('saved').textContent='请导出标记'}
 try{await init3d()}catch(e){console.error(e);$('fault').textContent='人台加载失败，可先查看角色实播。'}
 const q=new URLSearchParams(location.search)
 choose(rows.find(c=>c.slot===+q.get('id'))||rows.find(c=>c.key===doc.current)||rows[0],false)
 if(q.has('list'))$('choices').click()
}
start()
