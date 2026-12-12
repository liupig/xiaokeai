const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {readFile}=require('node:fs/promises');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME,headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
    const errors=[];page.on('pageerror',err=>errors.push(err.message));
    await page.goto('http://127.0.0.1:8774/interactive?outfit=5');
    await page.getByRole('heading',{name:'深蓝鲸女仆 · 靛蓝礼裙'}).waitFor();
    async function ready(width){
      await page.waitForFunction(w=>document.querySelector('#status').textContent.includes('模型实渲')&&document.querySelector('#result').naturalWidth===w,width,{timeout:90000});
    }
    async function imageDigest(){
      return page.locator('#result').evaluate(async el=>{
        const data=await (await fetch(el.src)).arrayBuffer();
        return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),x=>x.toString(16).padStart(2,'0')).join('');
      });
    }
    async function verifyFrame(name){
      const file=await readFile(path.join(__dirname,name+'.png'));
      assert.equal(await imageDigest(),createHash('sha256').update(file).digest('hex'),name);
    }
    await ready(720);assert.equal(await page.locator('canvas').evaluate(el=>el.getContext('2d').getImageData(350,350,1,1).data[3]),255);
    await verifyFrame('front');
    await page.screenshot({path:path.join(__dirname,'网页实拍.jpg'),quality:92});
    await page.getByRole('button',{name:'侧面',exact:true}).click();await ready(720);await verifyFrame('profile');
    await page.getByRole('button',{name:'斜侧',exact:true}).click();await ready(720);
    const oblique=await imageDigest();
    await page.getByLabel('材质',{exact:true}).selectOption('clay');await ready(720);
    assert.notEqual(await imageDigest(),oblique);
    await page.getByLabel('材质',{exact:true}).selectOption('color');await ready(720);
    await page.getByRole('button',{name:'正面',exact:true}).click();await ready(720);
    await page.getByRole('button',{name:'全身',exact:true}).click();await ready(660);await verifyFrame('full');
    assert.deepEqual(errors,[]);console.log('PASS v5 full outfit, comparison reference, live oblique camera, clay and full-length controls');
  } finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
