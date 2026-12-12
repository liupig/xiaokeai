const { chromium } = require(process.env.MAID_PLAYWRIGHT);
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.MAID_CHROME,headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1400,height:900},deviceScaleFactor:1});
    const errors = [];
    page.on('pageerror',e => errors.push(e.message));
    await page.goto('http://127.0.0.1:8774/');
    const buttons = page.getByRole('navigation').getByRole('button');
    assert.equal(await buttons.count(),12);
    for (const btn of await buttons.all()) {
      const key = await btn.getAttribute('data-key');
      await btn.click();
      await page.waitForFunction(async key => {
        const img=document.querySelector('#comparison');
        if(!img.src.endsWith('/'+key+'.jpg')) return false;
        try {await img.decode();return img.naturalWidth>500} catch {return false}
      },key);
    }
    await page.getByRole('button',{name:'领结与胸襟'}).click();
    await page.locator('#comparison').evaluate(el=>el.decode());
    await page.screenshot({path:path.join(__dirname,'网页实拍.jpg'),quality:90});
    await page.getByRole('link',{name:'旋转模型与灰模检查'}).click();
    async function rendered() {
      await page.waitForFunction(()=>document.querySelector('#status')?.textContent.includes('已渲染')&&document.querySelector('#result').naturalWidth===660,undefined,{timeout:90000});
    }
    await rendered();
    await page.getByRole('button',{name:'侧面',exact:true}).click();await rendered();
    await page.getByLabel('材质',{exact:true}).selectOption('clay');await rendered();
    assert.deepEqual(errors,[]);
    console.log('PASS 12 comparison panels, frontal and profile Blender views, clay material.');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
