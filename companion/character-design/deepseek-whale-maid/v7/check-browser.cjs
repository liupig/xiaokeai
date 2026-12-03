const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const assert=require('node:assert/strict');
const path=require('node:path');
const {readFile}=require('node:fs/promises');
const {createHash}=require('node:crypto');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME});
  try{
    const page=await browser.newPage({viewport:{width:1360,height:900}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8775/interactive');
    async function ready(s,other){
      await page.waitForFunction(([s,other])=>document.querySelector('#status')?.textContent.includes(s)
        &&document.querySelector('#other')?.textContent.includes(other)&&document.querySelector('#mainview').naturalWidth>0,[s,other],{timeout:120000});
    }
    async function matches(id,file){
      const res=await page.request.get(await page.locator('#'+id).getAttribute('src'));
      assert.equal(res.status(),200);
      const digest=b=>createHash('sha256').update(b).digest('hex');
      assert.equal(digest(await res.body()),digest(await readFile(path.join(__dirname,file))));
    }
    await ready('头部近景 · 0°','新版斜侧');await matches('mainview','base-head-0.png');await matches('altview','base-head-32.png');
    await page.screenshot({path:path.join(__dirname,'网页头部实拍.jpg'),quality:93});
    await page.getByLabel('造型').selectOption('dressed');await ready('头部近景 · 0°','新版斜侧');await matches('mainview','dressed-head-0.png');
    await page.getByLabel('右图').selectOption('design');await ready('头部近景 · 0°','输入设定图');await matches('altview','设定脸部.jpg');
    await page.getByLabel('右图').selectOption('old');await ready('头部近景 · 0°','上一版');await matches('altview','上一版正脸.png');
    await page.getByRole('button',{name:'侧面',exact:true}).click();await ready('头部近景 · 90°','上一版');await matches('mainview','dressed-head-90.png');
    await page.getByRole('button',{name:'全身',exact:true}).click();await ready('全身 · 90°','上一版');await matches('mainview','dressed-full-90.png');
    await page.getByRole('button',{name:'头部近景',exact:true}).click();await ready('头部近景 · 90°','上一版');
    await page.getByLabel('旋转').evaluate(el=>{el.value='-21';el.dispatchEvent(new Event('change'))});await ready('头部近景 · -21°','上一版');
    assert.deepEqual(errors,[]);console.log('PASS new front and three-quarter, dressed, old and design references, profile, full body, live -21-degree render');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
