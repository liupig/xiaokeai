// Use the browser to export the four models, re-import them and run the real PMX actions.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const base=path.resolve(__dirname,'../out/v30'),web=path.resolve(__dirname,'../../frontend');
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || require.resolve('playwright',{paths:[web,__dirname]}));
const esbuild=require(require.resolve('esbuild',{paths:[web]}));
const loader=esbuild.buildSync({stdin:{contents:`
 import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
 import {Box3,Vector3} from 'three';
 window.inspectAsset=async data=>{
   const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));
   const {scene}=await new GLTFLoader().parseAsync(bytes.buffer,'');
   const size=new Box3().setFromObject(scene).getSize(new Vector3()).toArray();
   let tris=0, maps=0;
   scene.traverse(o=>{
     if(!o.isMesh)return;
     tris+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;
     if(o.material.map?.image.width)maps++;
     o.geometry.dispose();o.material.map?.dispose();o.material.dispose();
   });
   return {size,tris,maps}
 };`,resolveDir:web},bundle:true,write:false,format:'iife',minify:true}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',
   headless:true,args:['--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
 try{
  const page=await browser.newPage({viewport:{width:1100,height:795}});
  page.setDefaultTimeout(100000);
  const errors=[],report={};
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
  await page.goto('http://127.0.0.1:18330/');
  await page.addScriptTag({content:loader});
  const ready=()=>page.waitForSelector('#status[hidden]',{state:'attached'});
  const shot=async name=>{
    await page.waitForTimeout(140);
    await page.locator('.board').screenshot({path:path.join(base,name+'.jpg'),quality:96});
  };
  const props=['chair','phone','watch','cup'],ids=new Set();
  for(const name of props){
    await page.click('[data-id="'+name+'"]');
    await ready();await shot(name);
    const [file]=await Promise.all([page.waitForEvent('download'),page.click('#export')]);
    const p=path.join(base,name+'.glb');await file.saveAs(p);
    const result=await page.evaluate(d=>window.inspectAsset(d),fs.readFileSync(p).toString('base64'));
    assert.ok(result.tris<30000&&result.tris>500&&result.maps>=1);
    assert.ok(result.size.every(n=>n>.009&&n<.52));
    console.log(name,result);report[name]=result;
  }
  await page.click('#act');await ready();
  for(const name of props){
    await page.click('[data-id="'+name+'"]');await ready();
    const moves=await page.locator('#motions option').evaluateAll(opts=>opts.map(o=>o.value));
    report[name].actions=moves;
    for(const id of moves){
      ids.add(id);
      await page.selectOption('#motions',id);await ready();
      assert.ok((await page.locator('#stamp').innerText()).startsWith('#'+id));
      await shot(name+id);
    }
  }
  assert.equal(ids.size,21);
  assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(base,'verify.json'),JSON.stringify(report,null,2));
  console.log('PASS',ids.size,'motions');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});