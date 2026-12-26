// Capture PMX positions and joint quaternions with the same player used by review.
const path=require('path'),fs=require('fs'),crypto=require('crypto'),{pathToFileURL}=require('url');
const root=path.resolve(__dirname,'../..'),web=path.join(root,'frontend');
const base=path.resolve(__dirname,'../out/v28');
const playback=process.env.PLAYWRIGHT_PACKAGE||['playwright','playwright-core'].map(id=>{
 try{return require.resolve(id,{paths:[web,__dirname]})}catch{return null}
}).find(Boolean)||'E:/BingCode/syly/OpenManus/venv/Lib/site-packages/playwright/driver/package';
const {chromium}=require(playback);
const listening=process.argv.includes('--listen');
const batch=listening?[]:JSON.parse(fs.readFileSync(0,'utf8'));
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
 const server=await createServer({root:web,configFile:false,logLevel:'error',server:{hmr:false,watch:null,port:5501,host:'127.0.0.1',fs:{allow:[root]}},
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
 let clip=null
 await page.route('**/*?revision07=*',async route=>{
  const name=decodeURIComponent(new URL(route.request().url()).pathname.split('/').pop());
  if(!/^sample-\d+\.vmd$/.test(name))throw Error(name)
  await route.fulfill({status:200,contentType:'application/octet-stream',body:fs.readFileSync(clip)});
 })
 let output
 await page.exposeFunction('flushImages',a=>{for(const [name,src] of a)fs.writeFileSync(path.join(output,name+'.jpg'),Buffer.from(src,'base64'))})
 const data=await page.evaluate(async()=>{s.motion.applyInitPose();
   await physics();s.setQuality({pbr:true,lightLevel:1.07});s.ground.visible=false;
   const rig=s.modelRoot, bones=rig.skeleton.bones; s.scene.traverse(o=>{if(o.isMesh)o.frustumCulled=false})
   const names=['Tail.0','Tail.1','Tail.2','Tail.3','Tail.4','頭','首','上半身','上半身2','下半身','センター','全ての親','グルーブ','腰','上半身２'];
   for(const side of ['右','左'])for(const n of ['足','足首','ひざ','つま先','足先EX','足首D','脚','足D','肩','腕','手捩','ひじ','手首','親指０','親指１','親指２','親指先',...['人','中','薬','小'].flatMap(d=>['１','２','３','先'].map(j=>d+'指'+j))])names.push(side+n)
   const bone=n=>rig.skeleton.getBoneByName(n);
   const selected=new Set();
   for(const n of names){let b=bone(n);while(b&&b.isBone){selected.add(b);b=b.parent}}
   const snapshot=()=>{rig.updateMatrixWorld(true);return Object.fromEntries([...selected].map(b=>[b.name,[...b.position.toArray(),...b.quaternion.toArray(),...b.matrixWorld.elements]]))}
   const parents=Object.fromEntries([...selected].map(b=>[b.name,b.parent.name]))
   const skins={}
   const attrs=rig.geometry.attributes
   for(let i=0;i<attrs.position.count;i++){
     const bi=attrs.skinIndex.getX(i),n=bones[bi]?.name;
     if(n&&Math.abs(attrs.position.getX(i)*.08)<.295&&attrs.position.getY(i)*.08>1.085&&attrs.position.getY(i)*.08<1.56&&Math.abs(attrs.position.getZ(i)*.08)<.32){
       if(!skins['near:'+n])skins['near:'+n]=[];
       skins['near:'+n].push([attrs.position.getX(i),attrs.position.getY(i),attrs.position.getZ(i),attrs.skinWeight.getX(i)].map(v=>+v.toFixed(5)))
     }
     if(!n||!(/^(右|左)(足首.?|足先EX|ひざ.?|足.?|つま先|手首|中指１|中指２)$|^下半身$|^Tail/.test(n)))continue
     if(attrs.skinWeight.getX(i)<.5)continue
     if(!skins[n])skins[n]=[];
     skins[n].push([attrs.position.getX(i),attrs.position.getY(i),attrs.position.getZ(i)].map(v=>+v.toFixed(5)))
   }
   const minGroups={},types={},mats=rig.material.map(m=>m.name)
   const labels=new Array(attrs.position.count).fill('')
   for(const g of rig.geometry.groups){
     const material=mats[g.materialIndex]||'';
     for(let i=g.start;i<g.start+g.count;i++)labels[rig.geometry.index.getX(i)]=material
   }
   for(let i=0;i<attrs.position.count;i++){
     const n=bones[attrs.skinIndex.getX(i)]?.name||'';
     const group=/^Tail/.test(n)?'tail':/^(右|左)(足首|足先EX|つま先)/.test(n)?'shoe'+n.charAt(0):/^(右|左)(足D|ひざD|ひざ|足)$/.test(n)?(/Down_Skin|裙内|双折裤脚|同色缝线/i.test(labels[i])?'legs':''):/^(右|左)(手首|[人小薬中親]指)/.test(n)?'hand'+n.charAt(0):'';
     if(group)(minGroups[group]??=[]).push(i);
   }
   const measureFloor=()=>{
     rig.updateMatrixWorld(true);
     const p=rig.position.clone(),out={};
     for(const [g,ids] of Object.entries(minGroups)){
       let y=1e4;
       for(let t=0;t<ids.length;t+=5){
        const i=ids[t];p.fromBufferAttribute(attrs.position,i);
        rig.applyBoneTransform(i,p);p.applyMatrix4(rig.matrixWorld);
        y=Math.min(y,p.y);
       }
       out[g]=+y.toFixed(6);
     }
     return out;
   }
   const tick=()=>{s.avatar.beginFrame();s.expr.update(s.avatar,1/30);s.avatar.update(1/30);step()};
   const xyz=n=>bone(n).matrixWorld.elements.slice(12,15);
   const drawView=(a,h,d,e,z,offsetX,offsetY,zoom)=>{
     s.setReviewOrbit(h,d,a,e,z);if(window.offset){const [x,z]=window.offset;s.camera.position.x+=x;s.camera.position.z+=z;} s.camera.fov=32;s.camera.clearViewOffset();s.camera.updateProjectionMatrix();rig.updateMatrixWorld(true);
     if(zoom>1){
       const w=640,cam=s.camera;
       let x=offsetX||0,y=offsetY||0;
       if(typeof x==='string'){
         cam.updateMatrixWorld(true);const v=x==="knees"?cam.position.clone().set(0,.51,0).project(cam):bone(x).getWorldPosition(cam.position.clone()).project(cam);x=v.x;y=v.y+(offsetY||0);
       }
       cam.setViewOffset(w*zoom,w*zoom,w*zoom*(.5+.5*x)-w/2,w*zoom*(.5-.5*y)-w/2,w,w);
     }
     s.renderAnimatedFrame();return s.renderer.domElement;
   }
   window.run=async job=>{
      const {id,shots,serial,all,stop,stepSize=1,points,deep}=job;

      if(s.motion.active){s.stopMotion();step(24)}
      const url=job.sample?'/assets/motions/sample-'+job.sample+'.vmd?revision07='+serial:'/assets/motions/gokuraku-jodo.vmd';
      if(!await s.playMotion(url,{once:true}))throw Error('failed '+job.tag)
      s.motion.update(.54);
      window.offset=job.offset;
      s.setBackground('#e5eaf2');s.ground.visible=false;
      s.expr.setEmotion('happy',.22);
      if(job.at!=null){const t=Math.min(job.at,job.lead??15);s.motion.seekPreview((job.at-t)/30);for(let k=0;k<t;k++)tick()}
      if(job.settle) for(let k=0;k<job.settle;k++)s.advanceMmdPhysics(1/30);s.expr.blinkTimer=.38+(id*17%48)/30;rig.updateMatrixWorld(true);
      const frames={},images=[],trace=[],angles=[],worlds=[],floors=[];
      const pts=(points||[]).map(bone), joints=(job.joints||[]).map(bone);
      const worldPts=(job.world||[]).map(bone);const qt=rig.quaternion.clone();
      const length=stop||Math.max(...Object.keys(shots).map(Number));
      const oldLens=job.lens||[0,1.365,2.43,.038,0]
      for(let f=0;f<=length;f++){
        if(images.length>=50){await window.flushImages(images.splice(0));if(f%500===0)console.log('qa: frame '+f)}
        if(f) {
          if(job.audit) {s.motion.update(1/30);}
          else tick();
        }
        if(points){rig.updateMatrixWorld(true);trace.push(pts.flatMap(b=>b.matrixWorld.elements.slice(12,15).map(x=>Math.round(x*1e6)/1e6)))}
        if(worldPts.length)worlds.push(worldPts.flatMap(b=>b.getWorldQuaternion(qt).toArray().map(x=>Math.round(x*1e6)/1e6)))
        if(job.floor){s.magnoliaMaterials?.tail?.apply();floors.push(measureFloor());s.magnoliaMaterials?.tail?.restore()}
        if(joints.length) angles.push(joints.flatMap(b=>b.quaternion.toArray().map(x=>Math.round(x*1e6)/1e6)));
        if((shots[f]&&!job.lite)||deep){frames[f]=snapshot();}
        if(shots[f])for(const [name,lens] of Object.entries(shots[f])){
           const im=drawView(...lens);images.push([name,im.toDataURL('image/jpeg',.974).split(',')[1]])
        }
        if(all&&f<length&&(f%stepSize===0||job.extra?.includes(f))&&f>=(job.begin||0)){
          const im=drawView(...oldLens);images.push(['frame'+f,im.toDataURL('image/jpeg',.955).split(',')[1]])
          if(job.side){const alt=drawView(...job.side);images.push(['side'+f,alt.toDataURL('image/jpeg',.955).split(',')[1]])}
        }
      }
      s.stopMotion();step(24);
      return {frames,images,trace,angles,worlds,floors}
   };
   return {rest:snapshot(),parents,skins,mats}
 })

 dump('rig.json',data);console.log('READY')
 let count=0;
 for await (const job of jobs()){
   if(!/^(default|v\d+|cut\d+_\d+|check)$/.test(job.tag)||!Number.isInteger(job.sample)||job.sample<1||job.sample>127)throw Error('Unknown take');
   const dir=path.join(base,'renders',job.tag);
   fs.mkdirSync(dir,{recursive:true});
   clip=path.join(base,'clips',job.sample+'.vmd');

   const hash=crypto.createHash('sha256').update(fs.readFileSync(clip)).digest('hex');
   output=dir;
   const res=await page.evaluate(runSpec=>window.run(runSpec),{...job,serial:Date.now()+'-'+(++count)});
   for(const [name,src] of res.images)fs.writeFileSync(path.join(dir,name+'.jpg'),Buffer.from(src,'base64'));
   delete res.images;
   fs.writeFileSync(path.join(dir,'facts.json'),JSON.stringify({job,hash,...res}));
   console.log(job.tag,hash.slice(0,8));
 }
 }finally{await browser.close();await server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
