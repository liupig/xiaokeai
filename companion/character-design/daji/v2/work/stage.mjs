import vue from '../../../../frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs'
import {chromium} from './node_modules/playwright-core/index.mjs'
import {createServer} from '../../../../frontend/node_modules/vite/dist/node/index.js'
import path from 'node:path'
import fs from 'node:fs'
let root=path.resolve('../../../frontend'),asset=path.dirname(fs.readFileSync('work/asset.txt','utf8'))
let server=await createServer({root,configFile:false,cacheDir:path.resolve('work/vite-cache'),logLevel:'error',server:{host:'127.0.0.1',port:5247,strictPort:true,hmr:false},plugins:[vue(),{name:'local-daji',configureServer(v){v.middlewares.use((req,res,next)=>{
 let f=decodeURIComponent(req.url.split('?')[0])
 if(['/assets/motions/idle-breathing.xkmotion','/assets/motions/wave.xkmotion'].includes(f)){fs.createReadStream(path.resolve('../../..'+f)).pipe(res);return}
 if(f=='/daji'){res.setHeader('Content-Type','text/html');res.end('<link rel="icon" href="data:,"><style>body{margin:0}</style><div id="view" style="width:100vw;height:100vh"></div><script type=module>import {Stage} from "/src/engine/stage.ts"; window.s=new Stage();s.init(document.querySelector("#view"));window.ready=true</script>');return}
 if(f.startsWith('/model/')){let p=path.resolve(asset,f.slice(7));if(p.startsWith(asset+path.sep)&&fs.existsSync(p)){res.setHeader('Content-Type',p.endsWith('.png')?'image/png':p.endsWith('.json')?'application/json':'application/octet-stream');fs.createReadStream(p).pipe(res);return}}
 next()
})}}]})
await server.listen()
let browser
try{
browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--enable-unsafe-swiftshader','--disable-background-networking','--disable-dev-shm-usage','--no-first-run','--disk-cache-dir='+path.resolve('work/browser-cache')]})
let page=await browser.newPage({viewport:{width:720,height:920}})
page.on('response',r=>{if(r.status()>=400)console.log('http',r.status(),r.url())})
page.on('console',m=>{if(['warning','error'].includes(m.type())&&!m.text().includes('is not a property')) console.log(m.text().slice(0,500))})
page.on('pageerror',e=>console.log(e.message))
await page.goto('http://127.0.0.1:5247/daji')
await page.waitForFunction(()=>window.ready,null,{timeout:25000})
let load=async()=>console.log(await page.evaluate(async()=>{await s.loadModel('/model/Daji.pmx');s.setReviewCameraActive(true);s.setReviewPosePaused(true);s.setReviewOrbit(.92,1.08/Math.tan(s.camera.fov*Math.PI/360),0);let r=s.modelRoot;return [r.type,r.skeleton?.bones.length,r.geometry?.attributes.position.count,r.material?.filter(x=>x.isMeshPhysicalMaterial).length,s.camera.fov]}))
await load()
let snap=async n=>{await page.waitForTimeout(900);await page.screenshot({path:'review/stage-'+n+'.png',timeout:30000}); console.log('saved',n)}
await snap('front')
await page.evaluate(()=>s.setQuality({pbr:false}));await snap('toon')
await page.evaluate(()=>s.setQuality({pbr:true}))
await page.evaluate(()=>s.setReviewOrbit(.92,1.08/Math.tan(s.camera.fov*Math.PI/360),1.42,0,-.12))
await snap('side')
await page.evaluate(()=>{s.setReviewOrbit(1.664,.243/Math.tan(s.camera.fov*Math.PI/360),.12);s.setQuality({pbr:false})})
await snap('native')
await page.evaluate(()=>s.setQuality({pbr:true}))
await snap('face')
console.log(await page.evaluate(()=>{let m=s.modelRoot;for(let n of ['まばたき','あ'])m.morphTargetInfluences[m.morphTargetDictionary[n]]=1;return m.morphTargetDictionary}))
await snap('blink')
await page.evaluate(()=>{s.modelRoot.morphTargetInfluences.fill(0);s.setReviewOrbit(.924,1.09/Math.tan(s.camera.fov*Math.PI/360),.37);s.modelRoot.skeleton.getBoneByName('左ひじ').rotation.x=-1.07;s.modelRoot.skeleton.getBoneByName('頭').rotation.y=.29})
await snap('pose')
await page.evaluate(()=>{s.setQuality({physics:true});s.setReviewPosePaused(true,true)})
await page.waitForFunction(()=>!!s.physics,null,{timeout:19000})
await snap('physics')
await page.evaluate(()=>{s.modelRoot.skeleton.getBoneByName('左ひじ').rotation.x=0;s.modelRoot.skeleton.getBoneByName('頭').rotation.y=0})
await page.waitForTimeout(1750);await snap('settled')
await page.evaluate(()=>{s.setQuality({physics:false});s.setReviewPosePaused(false)})
await load();await snap('reload')
await page.evaluate(()=>{s.setReviewPosePaused(false);s.setQuality({physics:true})})
await page.waitForTimeout(1800);await snap('idle')
console.log('nod',await page.evaluate(()=>(s.triggerAction('nod'),'triggered')))
await page.waitForTimeout(287);await page.screenshot({path:'review/stage-nod.png'});await page.waitForTimeout(1230)
console.log('shake',await page.evaluate(()=>(s.triggerAction('shake'),'triggered')))
await page.waitForTimeout(247);await page.screenshot({path:'review/stage-shake.png'})
await page.waitForTimeout(1000);await page.evaluate(async()=>{await s.playMotion('/assets/motions/wave.xkmotion',{once:true})});await page.waitForTimeout(980);await page.screenshot({path:'review/stage-wave.png'});await page.evaluate(()=>s.stopMotion());await page.waitForTimeout(650)
console.log('validation',await page.evaluate(()=>{s.setReviewPosePaused(true);let r=s.modelRoot,D=r.morphTargetInfluences,ok=[];for(let [key,i] of Object.entries(r.morphTargetDictionary)){D.fill(0);D[i]=1;s.renderer.render(s.scene,s.camera);D[i]=0;ok.push(key)}return [ok,r.skeleton.boneMatrices.every(Number.isFinite),!!s.physics,!!s.magnoliaMaterials.tail]}))
}finally{await browser?.close();await server.close()}
