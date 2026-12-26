// Capture PMX positions and joint quaternions with the same player used by review.
const path=require('path'),fs=require('fs'),crypto=require('crypto'),{pathToFileURL}=require('url');
const root=path.resolve(__dirname,'../..'),web=path.join(root,'frontend');
const base=path.resolve(__dirname,'../out/v31');
const playback=process.env.PLAYWRIGHT_PACKAGE||['playwright','playwright-core'].map(id=>{
 try{return require.resolve(id,{paths:[web,__dirname]})}catch{return null}
}).find(Boolean)||'E:/BingCode/syly/OpenManus/venv/Lib/site-packages/playwright/driver/package';
const {chromium}=require(playback);
const listening=process.argv.includes('--listen');
fs.mkdirSync(base,{recursive:true});
const defaults=[91,123].map(id=>({
 id,tag:'final'+id,end:id===91?132:160,
 shots:id===91?[29,40,52,66,82,93,105]:[66,79,102,125,131],
 lenses:[[0,.16,.49],[1.38,.05,.55],[-1.19,.15,.54],[.3,1.23,.48]]
}));
const batch=process.argv.includes('--stdin')?JSON.parse(fs.readFileSync(0,'utf8')):listening?[]:defaults;
async function* jobs(){
 for(const job of batch)yield job;
 if(!listening)return;
 let idle=Date.now();
 while(Date.now()-idle<900000){
  if(fs.existsSync(path.join(base,'stop.capture')))return;
  const file=fs.readdirSync(base).sort().find(p=>/^submit-\d+\.json$/.test(p));
  if(!file){await new Promise(r=>setTimeout(r,500));continue}
  idle=Date.now();
  const request=path.join(base,file);
  const data=JSON.parse(fs.readFileSync(request,'utf8'));
  fs.renameSync(request,request+'.running');
  for(const job of data)yield job;
  fs.renameSync(request+'.running',request+'.done');
 }
}
const model='深蓝鲸女仆·灵动呆毛-PMX/深蓝鲸女仆.pmx';
const dump=(name,value)=>fs.writeFileSync(path.join(base,name),JSON.stringify(value));
(async()=>{
 const {createServer}=await import(pathToFileURL(path.join(web,'node_modules/vite/dist/node/index.js')));
 const server=await createServer({root:web,configFile:false,logLevel:'error',server:{hmr:false,watch:null,port:5511,host:'127.0.0.1',fs:{allow:[root]}},
  plugins:[{name:'offline',configureServer(s){s.middlewares.use((req,res,next)=>{
    if(req.url==='/favicon.ico'){res.statusCode=204;return res.end()} const url=decodeURIComponent(req.url.split('?')[0]);
    if(url==='/test'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end('<!doctype html><body style="margin:0"><div id="app" style="width:100vw;height:100vh"></div>')}
    if(!url.startsWith('/assets/'))return next();
    const file=path.resolve(root,'.'+url);
    if(!file.startsWith(path.join(root,'assets')+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.statusCode=404;return res.end()}
    res.setHeader('Content-Type',({'.png':'image/png','.jpg':'image/jpeg','.json':'application/json'})[path.extname(file)]||'application/octet-stream');
    fs.createReadStream(file).pipe(res);
  })}}]});
 await server.listen();
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling','--disable-gpu-sandbox','--enable-webgl','--ignore-gpu-blocklist']});
 try{
 const size=640;
 const page=await browser.newPage({viewport:{width:size,height:size}});
 page.on('console',m=>{if(m.type()==='error'||(m.type()==='warning'&&!m.text().startsWith('THREE.'))||m.text().includes('WARN')||m.text().startsWith('qa:'))console.log(m.text().slice(0,550))});
 page.on('pageerror',e=>console.log('error',e.message.slice(0,700)));
 await page.goto(server.resolvedUrls.local[0]+'test');
 await page.evaluate(async({url})=>{
  const {stage:s}=await import('/src/engine/stage.ts');window.s=s;s.init(document.querySelector('#app'));s.setPresentationPaused(true);
  s.setQuality({physics:false,pbr:false,pixelRatioCap:1});s.setBackground('#e7e8ee');
  console.log('qa: loading',url,s.renderer.getContext().getParameter(s.renderer.getContext().getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL));
  await s.loadModel(url);s.setReviewCameraActive(true);s.setBackground('#e5e9ef');
   const step=(n=1)=>{for(let j=0;j<n;j++){s.motion.update(1/30);s.advanceMmdPhysics(1/30);s.magnoliaMaterials?.tail?.advance(1/30);s.magnoliaMaterials?.cowlick?.advance(1/30)}};
  const physics=async()=>{s.physicsAfterFirstFrame=false;s.quality.physics=true;await s.ensureAmmo();await s.attachPhysics();if(!s.physics)throw Error('no physics')};
  Object.assign(window,{step,physics});
  console.log('qa: loaded',s.modelRoot.skeleton.bones.length,!!s.modelRoot.userData.vmdArmBasis);
 },{url:'/assets/models/'+model});
 const rows=require('../../assets/motions/xiaokeai-original/manifest.json').motions;
 await page.exposeFunction('saveImage',(n,data)=>fs.writeFileSync(path.join(base,n+'.jpg'),Buffer.from(data,'base64')));
 const data=await page.evaluate(async()=>{
   s.motion.applyInitPose();await physics();s.setQuality({pbr:true,lightLevel:1.07});s.ground.visible=false;
   const rig=s.modelRoot, bones=rig.skeleton.bones; s.scene.traverse(o=>{if(o.isMesh)o.frustumCulled=false})
   const names=['頭','首','上半身','上半身2','下半身','センター','全ての親','グルーブ','腰','上半身２'];
   for(const side of ['右','左'])for(const n of ['肩','腕','腕捩','肩C','手捩','ひじ','手首','親指０','親指１','親指２','親指先',...['人','中','薬','小'].flatMap(d=>['１','２','３','先'].map(j=>d+'指'+j))])names.push(side+n);
   const bone=n=>rig.skeleton.getBoneByName(n);
   const selected=new Set();
   for(const n of names){let b=bone(n);while(b&&b.isBone){selected.add(b);b=b.parent}}
   const snapshot=()=>{rig.updateMatrixWorld(true);return Object.fromEntries([...selected].map(b=>[b.name,[...b.position.toArray(),...b.quaternion.toArray(),...b.matrixWorld.elements]]))}
   const parents=Object.fromEntries([...selected].map(b=>[b.name,b.parent.name]));
   const attrs=rig.geometry.attributes,labels=[],mesh=[];
   for(const g of rig.geometry.groups)for(let i=g.start;i<g.start+g.count;i++)labels[rig.geometry.index.getX(i)]=rig.material[g.materialIndex].name;
   for(let i=0;i<attrs.position.count;i++){
     const index=Array.from(attrs.skinIndex.array.slice(i*4,i*4+4)).map(j=>bones[j]?.name);
     const label=labels[i];
     if(!['Face_Mouthline','Face_','Face_Noseline'].includes(label)&&!(['Up_Nail','Up_Skin'].includes(label)&&/^(右|左)(手首|[親中人薬小]指|手捩)/.test(index[0])))continue;
     const v=rig.position.clone().fromBufferAttribute(attrs.position,i);
     mesh.push([label,...v.toArray(),index,Array.from(attrs.skinWeight.array.slice(i*4,i*4+4))])
   }
   window.capture=async(job,file)=>{
     const {id}=job;
     if(s.motion.active){s.stopMotion();step(26)}
     const url='/assets/motions/xiaokeai-original/'+encodeURIComponent(file);
     if(!await s.playMotion(url,{once:true}))throw Error(url);
     s.motion.update(.54);s.motion.seekPreview(0);
     s.setBackground('#e5eaf2');s.ground.visible=false;s.expr.setEmotion('happy',.22);
     const props=s.gestureProps,hand=id===91?'右':'左',out=[];
     const vids=[];
     for(let i=0;i<labels.length;i++){
       const name=bones[attrs.skinIndex.getX(i)]?.name;
       if(name?.startsWith(hand)&&/手首|[親人中薬小]指/.test(name)&&['Up_Nail','Up_Skin'].includes(labels[i]))vids.push([i,name.slice(1)]);
       else if(labels[i]==='Face_'||labels[i]==='Face_Mouthline')vids.push([i,'face']);
     }
     function measure(g){
       const profile=[[-67,30],[-65,32],[-60,32],[-58,34],[-54,36],[-48,37],[-29,39],[-4,41],[24,43],[51,45],[60,46],[63,46.5],[64,46.5],[65,46],[65.5,45]];
       const mat=g.matrixWorld.clone().invert().multiply(rig.matrixWorld);
       const v=rig.position.clone(),d={};
       for(const [i,k] of vids){
         v.fromBufferAttribute(attrs.position,i);rig.applyBoneTransform(i,v);v.applyMatrix4(mat).multiplyScalar(1000);
         const {x,y,z}=v,r=Math.hypot(x,z);
         if(y< -70||y>75)continue;
         let j=1;
         while(j<profile.length-1&&y>profile[j][0])j++;
         const [lo,bottom]=profile[j-1],[hi,top]=profile[j];
         const radius=bottom+(top-bottom)*Math.min(1,Math.max(0,(y-lo)/(hi-lo)));
         const gap=Math.min(Math.max(r-radius,y-65.5,-67-y),Math.hypot(r-45.45,y-65)-1.24,
            Math.hypot(r-36.9,y+51.5)-1.1,Math.hypot(r-45,y-51)-1.1);
         d[k]=Math.min(d[k]??1e5,gap);
       }
       return d
     }
     const draw=(a,e,d)=>{
       const g=props.root.getObjectByName('水杯');
       const p=g.position.clone(); p.y+=.005;
       s.camera.fov=31;s.camera.updateProjectionMatrix();
       s.controls.target.copy(p);
       s.camera.position.set(Math.sin(a)*Math.cos(e)*d, Math.sin(e)*d,Math.cos(a)*Math.cos(e)*d).add(p);
       s.controls.update();s.renderAnimatedFrame();
       return s.renderer.domElement.toDataURL('image/jpeg',.97).split(',')[1];
     }
     for(let i=0;i<=job.end;i++){
       if(i){s.avatar.beginFrame();s.expr.update(s.avatar,1/30);s.avatar.update(1/30);step()}
       rig.updateMatrixWorld(true);
       props.update(url,i/30);
       const g=props.root.getObjectByName('水杯');g.updateMatrixWorld(true);
       const frame={cup:g.matrixWorld.toArray(),pose:snapshot(),skin:g.visible?measure(g):null};
       out.push(frame);
       props.restore?.();
       if(job.shots?.includes(i))for(let j=0;j<job.lenses.length;j++){
          const lens=job.lenses[j];await window.saveImage(job.tag+'-'+i+'-'+j,draw(lens[0]*(hand==='右'?1:-1),lens[1],lens[2]));
       }
     }
     return out;
   };
   return {rest:snapshot(),parents,mesh}
 });
 dump('rig.json',data);console.log('READY');
 for await(const job of jobs()){
   const row=rows[job.id-1];
   const res=await page.evaluate(({job,file})=>window.capture(job,file),{job,file:row.file});
   dump(job.tag+'.json',res);console.log(job.tag,res.length);
 }
 }finally{await browser.close();await server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
