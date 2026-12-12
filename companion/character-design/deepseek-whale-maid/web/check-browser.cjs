const {chromium} = require(process.env.MAID_PLAYWRIGHT);
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs/promises');
const {createHash} = require('node:crypto');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.MAID_CHROME,args:['--enable-unsafe-swiftshader','--no-proxy-server']});
  const out = path.join(__dirname,'../work/tmp');
  try {
    const page = await browser.newPage({viewport:{width:1000,height:800},deviceScaleFactor:1});
    const errors=[], requests=[];
    page.on('pageerror',e=>{console.log('pageerror',e.message); errors.push(e.message);});
    page.on('console',m=>{if(m.type()==='error') errors.push(m.text());});
    page.on('response',r=>{if(r.status()>=400){console.log(r.status(),r.url());errors.push(r.url());}});
    page.on('request',r=>requests.push(r.url()));
    await page.goto('http://127.0.0.1:'+(process.argv[2] || '8775')+'/interactive?v=pmx',{waitUntil:'domcontentloaded'});
    await page.waitForFunction(()=>document.querySelector('canvas[data-format=pmx]') || document.querySelector('#status').textContent.includes('失败'),null,{timeout:240000});
    assert.equal(await page.locator('canvas[data-format=pmx]').count(),1,await page.locator('#status').textContent());
    const model = path.join(__dirname,'model');
    const manifest = JSON.parse(await fs.readFile(path.join(model,'xiaokeai-pbr.json'),'utf8'));
    assert.match(manifest.strandGroom,/^hair-[a-f0-9]{16}\.bin$/);
    const groom = await fs.readFile(path.join(model,manifest.strandGroom));
    const strands = groom.readUInt32LE(4);
    assert(strands > 0);
    assert.equal(await page.locator('canvas').getAttribute('data-strands'),String(strands));
    assert(requests.some(u=>/hair-[a-f0-9]{16}\.bin$/.test(u)));
    const fiberState = await page.evaluateHandle(async () => {
      const module = await import(document.querySelector('script[type="module"]').src);
      const stage = Object.values(module).find(value=>value?.playReviewShot);
      return stage.avatarRoot.getObjectByName('单根发丝');
    });
    assert.deepEqual(await fiberState.evaluate(h=>[h.parent.name,h.geometry.instanceCount,h.material.uniforms.rows.value]),['頭',strands,58]);
    await page.locator('#compare').click();
    await page.waitForFunction(()=>document.querySelector('#reference').naturalWidth>0);
    await page.locator('#compare').click();
    await page.context().setOffline(true);
    const count=requests.length;
    async function capture(name) {
      await page.evaluate(()=>new Promise(resolve=>{
        let frames=0;
        function settle(){if(++frames===12) resolve(); else requestAnimationFrame(settle);}
        requestAnimationFrame(settle);
      }));
      const png=await page.screenshot({path:path.join(out,'web-'+name+'.png'),timeout:60000});
      return createHash('sha256').update(png).digest('hex');
    }
    const front=await capture('front');
    await page.locator('button[data-angle="90"]').click();
    const side=await capture('side');
    assert.notEqual(side,front);
    await page.mouse.move(590,385); await page.mouse.down(); await page.mouse.move(460,410,{steps:5}); await page.mouse.up();
    assert.notEqual(side,await capture('orbit'));
    await page.locator('button[data-angle="0"]').click();
    await page.locator('#shot').selectOption('bust');
    await capture('upper');
    await page.locator('#shot').selectOption('hair');
    await capture('hair-front');
    await page.locator('button[data-angle="90"]').click();
    await capture('hair-side');
    await page.locator('button[data-angle="35"]').click();
    await capture('hair-three-quarter');
    const crop={x:210,y:150,width:575,height:525};
    const rest=await page.screenshot({clip:crop});
    await page.locator('#wind').click();
    assert.equal(await page.locator('#wind').getAttribute('aria-pressed'),'true');
    await page.waitForTimeout(550);
    await capture('hair-breeze');
    assert(!(await page.screenshot({clip:crop})).equals(rest),'Breeze did not move the visible hair');
    assert(await fiberState.evaluate(h=>h.material.uniforms.breeze.value.length()>0));
    await page.locator('#wind').click();
    await page.waitForTimeout(350);
    assert.deepEqual(await fiberState.evaluate(h=>h.material.uniforms.breeze.value.toArray()),[0,0]);
    assert.equal(requests.length,count,'Camera movement requested a resource');
    assert(!requests.some(u=>new URL(u).pathname==='/view'));
    assert.deepEqual(errors,[]);
    console.log('PASS WebGL2',await page.locator('canvas').evaluate(c=>!!c.getContext('webgl2')),'offline navigation, clothing close-up, wind; requests',requests.length);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
