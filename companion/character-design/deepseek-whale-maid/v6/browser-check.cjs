const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const {readFile}=require('node:fs/promises');
const path=require('node:path');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME,headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1320,height:910}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8775/interactive');
    async function ready(label){
      await page.waitForFunction(s=>document.querySelector('#caption').textContent.includes(s)&&document.querySelector('#side').naturalWidth===620,label,{timeout:120000});
    }
    async function frame(id,mode,angle){
      const url=await page.locator('#'+id).getAttribute('src');
      const res=await page.request.get(url);
      const hash=b=>createHash('sha256').update(b).digest('hex');
      assert.equal(hash(await res.body()),hash(await readFile(path.join(__dirname,mode+'-'+angle+'.png'))));
    }
    await ready('试衣底模 · 0°');await frame('main','base',0);await frame('side','base',90);
    await page.screenshot({path:path.join(__dirname,'底模网页实拍.jpg'),quality:94});
    await page.getByRole('button',{name:'贴合后衣装'}).click();await ready('贴合后衣装 · 0°');
    await frame('main','dressed',0);await frame('side','dressed',90);
    await page.getByRole('button',{name:'背面'}).click();await ready('贴合后衣装 · 180°');await frame('main','dressed',180);
    await page.getByRole('button',{name:'试衣底模'}).click();await ready('试衣底模 · 180°');
    await page.locator('input').evaluate(el=>{el.value='32';el.dispatchEvent(new Event('change'))});
    await ready('试衣底模 · 32°');assert.deepEqual(errors,[]);
    console.log('PASS default front and profile, fitted clothing, back, live 32-degree camera; served bytes match saved frames');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
