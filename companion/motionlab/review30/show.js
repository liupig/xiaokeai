import * as T from 'three';
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';
import {OrbitControls} from 'three-stdlib';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {stool, cup, watch, phone} from '../../frontend/src/engine/gestureModels';
import pack from '../../assets/motions/xiaokeai-original/manifest.json';

const $=id=>document.getElementById(id);
const q=new URLSearchParams(location.search);
const list=[
 {key:'chair',name:'座椅',title:'绗缝软座',info:'菱纹织物包裹弧面坐垫，滚边下镶一圈小铆钉。收腰底座为裙摆和尾巴留出空间。',maker:stool,height:-.249,distance:1.41,yaw:.43,pitch:.29,
  icon:'M6 5a2 2 0 0 0-2 2v4a3 3 0 0 0 3 3h14a3 3 0 0 0 3-3V7a2 2 0 0 0-2-2H6z M4 10h20M12 14v6l-6 3h16l-6-3v-6'},
 {key:'phone',name:'手机',title:'海月手机',info:'月牙和浪纹从背壳延伸到锁屏。转到侧面，可以看到金属按键和分层镜片。',maker:phone,height:0,distance:.388,yaw:.49,pitch:.18,
  icon:'M10 2h8a3 3 0 0 1 3 3v18a3 3 0 0 1-3 3h-8a3 3 0 0 1-3-3V5a3 3 0 0 1 3-3z M12 5h4M12 23h4'},
 {key:'watch',name:'腕表',title:'星月腕表',info:'深蓝表面配细金刻度和三根指针。沿着表带转一圈，可以看到缝线、内衬和表扣。',maker:watch,height:0,distance:.197,yaw:.50,pitch:.33,
  icon:'M22 14a8 8 0 1 1-16 0 8 8 0 1 1 16 0M9 7l1-5h8l1 5M9 21l1 5h8l1-5M14 9v5l4 2M24 13v2'},
 {key:'cup',name:'水杯',title:'潮汐瓷杯',info:'温白内釉、细金杯口和渐层海浪。俯看能看到内壁、茶面以及杯沿的反光。',maker:cup,height:0,distance:.346,yaw:.09,pitch:.42,
  icon:'M5 6q9-5 18 0l-3 17q-6 3-12 0L5 6z M5 6q9 5 18 0M7 17q4-4 7 0t7-1'}
];
for(const item of list)item.rows=pack.motions.filter(r=>r.props.includes(item.name));
let item,row,mode='product',active,spin=false,stage,stageTask,sequence=0,ready=false,playing=false;
let now=0,prev=0,frame=0,close=true,dirty=true;
let grip=q.get('view')==='grip';
const inspectGrip=()=>item.key==='cup'&&grip&&close;
const range=()=>row.id===91?[29,107]:[66,131];
const lastCup=new T.Vector3(), delta=new T.Vector3();
function followCup(){
 const cup=stage.gestureProps.root.getObjectByName('水杯');
 if(!cup?.visible)return;
 delta.subVectors(cup.position,lastCup);
 stage.camera.position.add(delta);stage.controls.target.add(delta);lastCup.copy(cup.position);
}
function tools(){
 $('grip').hidden=mode!=='act'||item.key!=='cup';
 $('grip').classList.toggle('on',inspectGrip());
 $('grip').textContent=inspectGrip()?'退出跟随':'握杯跟随';
 $('close').classList.toggle('on',close);$('close').textContent=close?'看全身':'看特写';
 $('play').textContent=playing?'暂停':inspectGrip()?'循环握杯段':'播放';
}
const view=$('model'), scene=new T.Scene(), camera=new T.PerspectiveCamera(32,1,.001,15);
const renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(Math.min(2,devicePixelRatio));
renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.08;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
view.append(renderer.domElement);
const room=new RoomEnvironment(),pmrem=new T.PMREMGenerator(renderer);
scene.environment=pmrem.fromScene(room,.035).texture;scene.environmentIntensity=.57;
room.dispose();pmrem.dispose();
const controls=new OrbitControls(camera,renderer.domElement);
controls.enablePan=false;
controls.addEventListener('change',()=>dirty=true);
controls.addEventListener('start',()=>rotate(false));
const key=new T.DirectionalLight(0xfff5e7,1.98);
key.castShadow=true;key.shadow.mapSize.set(1024,1024);
key.shadow.normalBias=.00045;key.shadow.bias=-.00013;key.shadow.radius=4;
const rim=new T.DirectionalLight(0xbadfff,1.55);rim.position.set(-1,1,-1.6);
scene.add(key,key.target,rim,new T.HemisphereLight(0xfffffc,0xe8f2ff,.68));
const floor=new T.Mesh(new T.PlaneGeometry(12,12),new T.ShadowMaterial({color:0x355073,opacity:.15}));
floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
const pad=document.createElement('canvas');pad.width=pad.height=256;
const ctx=pad.getContext('2d'),fade=ctx.createRadialGradient(128,128,0,128,128,128);
fade.addColorStop(0,'#0b223a82');fade.addColorStop(.65,'#0b223a5c');
fade.addColorStop(.8,'#102e4f24');fade.addColorStop(1,'#102e4f00');
ctx.fillStyle=fade;ctx.fillRect(0,0,256,256);
const contact=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({
  map:new T.CanvasTexture(pad),transparent:true,depthWrite:false,toneMapped:false}));
contact.rotation.x=-Math.PI/2;scene.add(contact);
const cache=new Map();
function object(){
 let g=cache.get(item.key);
 if(!g){
   g=new T.Group();item.maker(g);
   if(item.key==='watch')g.rotation.z=-Math.PI/2;
   cache.set(item.key,g);scene.add(g);
   g.traverse(o=>{if(o.isMesh)o.frustumCulled=false});
 }
 if(active)active.visible=false;
 active=g;g.visible=true;
 const d=item.distance,h=item.height;
 floor.position.y=new T.Box3().setFromObject(g).min.y-.0004;
 contact.position.y=floor.position.y+.0002;
 const padWidth={chair:.61,cup:.092,phone:.112,watch:.077}[item.key];
 contact.scale.set(padWidth,padWidth*({phone:.26,watch:.68}[item.key]||1),1);
 floor.material.opacity=item.key==='chair'?.065:.11;
 key.position.set(.38*d,h+1.9*d,.62*d);key.target.position.set(0,h,0);
 Object.assign(key.shadow.camera,{left:-d*.7,right:d*.7,top:d*.7,bottom:-d*.7,near:.003,far:d*4});
 key.shadow.camera.updateProjectionMatrix();
 key.shadow.normalBias=d*.0008;
 reset();
}
function reset(){
 if(mode==='product'){
   const d=item.distance,a=item.yaw,e=item.pitch,h=item.height;
   camera.position.set(Math.sin(a)*d*Math.cos(e),h+d*Math.sin(e),Math.cos(a)*d*Math.cos(e));
   controls.target.set(0,h,0);controls.minDistance=d*.24;controls.maxDistance=d*3;controls.update();
   rotate(false);resize();
 }else if(ready)aim();
}
function resize(){
 const w=view.clientWidth,h=view.clientHeight;
 if(mode==='product'&&w&&h){
   renderer.setSize(w,h);camera.aspect=w/h;
   camera.fov=T.MathUtils.radToDeg(2*Math.atan(Math.tan(16*Math.PI/180)/Math.min(1,w/h)));
   camera.updateProjectionMatrix();dirty=true;
 }
}
new ResizeObserver(resize).observe(view);
async function exportModel(){
 const chosen=item;
 $('export').disabled=true;
 try{
   const group=new T.Group();chosen.maker(group);group.name=chosen.name;
   const binary=await new GLTFExporter().parseAsync(group,{binary:true});
   const url=URL.createObjectURL(new Blob([binary],{type:'model/gltf-binary'}));
   const a=document.createElement('a');a.href=url;a.download=chosen.key+'.glb';a.click();
   setTimeout(()=>URL.revokeObjectURL(url),5000);
   group.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.map?.dispose();o.material.dispose()}});
 }finally{$('export').disabled=false}
}
$('export').onclick=exportModel;
function rotate(on){
 spin=on;controls.autoRotate=on;controls.autoRotateSpeed=1.85;
 $('spin').classList.toggle('on',on);$('spin').textContent=on?'暂停旋转':'旋转';
}
function aim(){
 const s=stage;
 s.camera.clearViewOffset();s.camera.zoom=1;s.camera.fov=31;s.camera.updateProjectionMatrix();
 const shift=Math.max(1,.99*$('actor').clientHeight/$('actor').clientWidth);
 if(!close){
   s.setReviewOrbit(.91,4.12*shift,item.key==='chair'?.9:.16,.084,-.07);return
 }
 const prop=s.gestureProps.root.getObjectByName(item.name);
 const center=prop.getWorldPosition(new T.Vector3());
 let [dist,ang,alt]=({chair:[1.65,1.19,.16],phone:[1.03,-.32,.19],watch:[.74,.4,.34],cup:[1.16,-.51,.23]})[item.key];
 if(item.key==='chair')center.y-=.136;
 if(item.key==='cup'){
   center.y+=.028;
   if(inspectGrip()){
      lastCup.copy(prop.position);dist=.595;ang=row.id===91?.82:-.82;alt=.12;center.y-=.012;
   }
 }
 if(item.key==='phone')center.y+=.06;
 const v=new T.Vector3(Math.sin(ang)*Math.cos(alt),Math.sin(alt),Math.cos(ang)*Math.cos(alt));
 s.camera.position.copy(center).addScaledVector(v,dist*shift);s.controls.target.copy(center);s.controls.update();
}
async function setup(){
 const {stage:s}=await import('../../frontend/src/engine/stage');
 s.init($('actor'));s.setPresentationPaused(true);s.setQuality({physics:false,pbr:false,pixelRatioCap:1.5});
 await s.loadModel('/assets/models/深蓝鲸女仆·灵动呆毛-PMX/深蓝鲸女仆.pmx');
 s.setReviewCameraActive(true);s.setBackground('#e8eef5');s.motion.applyInitPose();
 s.physicsAfterFirstFrame=false;s.quality.physics=true;await s.ensureAmmo();await s.attachPhysics();
 s.setQuality({pbr:true,lightLevel:1.07});s.ground.visible=false;
 s.scene.traverse(o=>{if(o.isMesh)o.frustumCulled=false});
 Object.assign(s.controls,{enablePan:true,enableZoom:true,enableRotate:true,enableDamping:false,minDistance:.16,maxDistance:10});
 s.expr.setEmotion('happy',.25);return s;
}
function play(on){
 playing=on;prev=performance.now();tools();
}
function paint(){
 $('seek').value=String(Math.round(frame));
 $('clock').textContent=(frame/pack.fps).toFixed(2)+' / '+(row.lastFrame/pack.fps).toFixed(2)+' 秒';
}
function jump(f){
 if(!stage||!ready)return;
 play(false);now=f/pack.fps;frame=f;
 stage.motion.seekPreview(now);stage.modelRoot.updateMatrixWorld(true);
 for(let i=0;i<8;i++)stage.advanceMmdPhysics(1/30);
 stage.gestureProps.update(stage.motion.currentUrl,now);stage.gestureProps.restore();if(inspectGrip())followCup();paint();
}
let lastLoad=Promise.resolve();
async function load(ticket){
 if(ticket!==sequence)return;
 stage=await (stageTask??=setup());
 if(ticket!==sequence)return;
 if(stage.motion.active)stage.stopMotion();
 const file='/assets/motions/'+pack.pack+'/'+encodeURIComponent(row.file);
 if(!await stage.playMotion(file,{once:true}))throw Error('无法播放 '+row.title);
 if(ticket!==sequence)return;
 stage.motion.update(.54);ready=true;
 $('seek').max=row.lastFrame-1;
 jump(row.previewFrame);aim();stage.renderAnimatedFrame();$('status').hidden=true;
 if(inspectGrip()&&q.has('play')){jump(range()[0]);play(true)}
}
function modeTo(m){
 const ticket=++sequence;
 ready=false;play(false);rotate(false);mode=m;
 const details=m==='product';
 $('product').classList.toggle('on',details);$('act').classList.toggle('on',!details);
 $('model').hidden=!details;$('actor').hidden=details;$('timeline').hidden=details;
 $('export').hidden=!details;$('spin').hidden=!details;$('close').hidden=details;
 $('help').hidden=!details;
 $('stamp').textContent=details?'0'+(list.indexOf(item)+1)+'   /   04':'#'+row.id+'　'+row.title;
 $('open').textContent=details?'在角色上查看':'返回道具细节';
 $('status').hidden=details;
 tools();
 if(details){object();return}
 $('status').textContent='正在准备角色和动作…';
 lastLoad=lastLoad.then(()=>load(ticket)).catch(e=>{
   console.error(e);stageTask=undefined;
   if(ticket===sequence)$('status').textContent='加载失败，请重新选择动作';
 });
}
function select(it,id){
 item=it;row=item.rows.find(r=>r.id===id)??item.rows[0];
 $('title').textContent=item.title;$('desc').textContent=item.info;
 $('motions').replaceChildren(...item.rows.map(r=>new Option(r.title,r.id)));
 $('motions').value=row.id;
 for(const el of $('items').children)el.classList.toggle('on',el.dataset.id===item.key);
 modeTo(mode);
}
for(const it of list){
 const b=document.createElement('button');b.dataset.id=it.key;
 b.innerHTML='<svg viewBox="0 0 28 28"><path d="'+it.icon+'"/></svg><b>'+it.name+'</b><small>'+it.rows.length+' 段</small>';
 b.onclick=()=>select(it);$('items').append(b);
}
$('motions').onchange=()=>{row=item.rows.find(r=>r.id===+$('motions').value);modeTo('act')};
$('product').onclick=()=>modeTo('product');$('act').onclick=()=>modeTo('act');
$('open').onclick=()=>modeTo(mode==='product'?'act':'product');
$('close').onclick=()=>{if(!ready)return;close=!close;grip=false;tools();aim()};
$('grip').onclick=()=>{
 if(!ready)return;grip=!inspectGrip();close=true;
 if(frame<range()[0]||frame>range()[1])jump(row.previewFrame);
 tools();aim()
};
$('spin').onclick=()=>rotate(!spin);$('reset').onclick=reset;
view.ondblclick=reset;$('actor').ondblclick=reset;
$('peak').onclick=()=>{if(ready){jump(row.previewFrame);aim()}};
$('seek').oninput=()=>{const f=+$('seek').value;if(inspectGrip()&&(f<range()[0]||f>range()[1]))$('close').click();jump(f)};
$('play').onclick=()=>{if(!ready)return;if(!playing&&(Math.abs(frame-row.previewFrame)<.5||frame>=row.lastFrame-2)){if(inspectGrip())jump(range()[0]);else{if(close)$('close').click();jump(0)}}play(!playing)};
function loop(time){
 requestAnimationFrame(loop);
 if(document.hidden)return;
 if(mode==='product'){
   if(spin)controls.update();
   if(dirty){renderer.render(scene,camera);dirty=false}
 }else if(ready){
   if(playing){
      const dt=Math.max(0,Math.min(.07,(time-prev)/1000));prev=time;
      now+=dt;
      if(now*pack.fps>=(inspectGrip()?range()[1]:row.lastFrame-1)){jump(inspectGrip()?range()[0]:0);play(true)}
      else{
        const n=Math.max(1,Math.ceil(dt*30));
        for(let j=0;j<n;j++){
          const t=dt/n;
          stage.avatar.beginFrame();stage.expr.update(stage.avatar,t);stage.avatar.update(t);
          stage.motion.update(t);stage.advanceMmdPhysics(t);
          stage.magnoliaMaterials?.tail?.advance(t);stage.magnoliaMaterials?.cowlick?.advance(t);
        }
        frame=now*pack.fps;paint();
        if(inspectGrip()){
          stage.gestureProps.update(stage.motion.currentUrl,now);stage.gestureProps.restore();followCup();
        }
      }
   }
   stage.controls.update();stage.modelRoot.updateMatrixWorld(true);stage.renderAnimatedFrame();
 }
}
mode=q.get('mode')==='act'?'act':'product';
select(list.find(it=>it.key===q.get('item'))??list[0],Number(q.get('id')));
requestAnimationFrame(loop);
