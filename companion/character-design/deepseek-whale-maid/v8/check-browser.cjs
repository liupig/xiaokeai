const { chromium } = require(process.env.MAID_PLAYWRIGHT);
const assert = require('node:assert/strict');
const path = require('node:path');
const { readFile } = require('node:fs/promises');
const { createHash } = require('node:crypto');

(async () => {
  const browser = await chromium.launch({executablePath: process.env.MAID_CHROME});
  try {
    const page = await browser.newPage({viewport:{width:1360,height:900}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:8775/interactive');
    async function ready(angle, layer, zone, ref='小可爱原脸') {
      await page.waitForFunction(([angle, layer, zone, ref]) => {
        const img = document.querySelector('#mainview');
        const right = document.querySelector('#altview');
        const status = document.querySelector('#status').textContent;
        const caption = document.querySelector('#other').textContent;
        if (!img.naturalWidth || !right.naturalWidth || !caption.includes(ref) || !status.includes('拖动')) return false;
        const url = new URL(img.src);
        if (url.searchParams.get('angle') !== String(angle) || url.searchParams.get('layer') !== layer || url.searchParams.get('zone') !== zone) return false;
        if (ref !== '小可爱原脸') return true;
        const b = new URL(right.src).searchParams;
        return b.get('angle') === String(angle) && b.get('layer') === 'source-' + layer && b.get('zone') === zone;
      }, [angle, layer, zone, ref], {timeout:120000});
    }
    async function matches(id, file) {
      const response = await page.request.get(await page.locator('#'+id).getAttribute('src'));
      assert.equal(response.status(), 200);
      const digest = buf => createHash('sha256').update(buf).digest('hex');
      assert.equal(digest(await response.body()), digest(await readFile(path.join(__dirname,file))));
    }
    await ready(0,'base','head');
    await matches('mainview','base-head-0.png');
    await matches('altview','source-base-head-0.png');
    await page.getByRole('button',{name:'斜侧',exact:true}).click();
    await ready(32,'base','head');
    await matches('mainview','base-head-32.png');
    await matches('altview','source-base-head-32.png');
    await page.getByLabel('造型').selectOption('dressed');
    await ready(32,'dressed','head');
    await matches('mainview','dressed-head-32.png');
    await matches('altview','source-dressed-head-32.png');
    await page.screenshot({path:path.join(__dirname,'网页斜侧对照.jpg'),quality:92});
    await page.getByLabel('右图').selectOption('old');
    await ready(32,'dressed','head','上一版');await matches('altview','上一版正脸.png');
    await page.getByLabel('右图').selectOption('design');
    await ready(32,'dressed','head','输入设定图');await matches('altview','设定脸部.jpg');
    await page.getByRole('button',{name:'侧面',exact:true}).click();
    await ready(90,'dressed','head','输入设定图');await matches('mainview','dressed-head-90.png');
    await page.getByLabel('右图').selectOption('source');
    await ready(90,'dressed','head');
    await page.getByRole('button',{name:'全身',exact:true}).click();
    await ready(90,'dressed','full');await matches('mainview','dressed-full-90.png');await matches('altview','source-dressed-full-90.png');
    await page.getByRole('button',{name:'头部近景',exact:true}).click();
    await ready(90,'dressed','head');
    await page.getByLabel('旋转').evaluate(el=>{el.value='-21';el.dispatchEvent(new Event('change'));});
    await ready(-21,'dressed','head');assert.deepEqual(errors,[]);
    console.log('PASS synced portraits, both wardrobes, exact model frames and source comparison, prior version, design, profile, full body and live -21 degrees');
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
