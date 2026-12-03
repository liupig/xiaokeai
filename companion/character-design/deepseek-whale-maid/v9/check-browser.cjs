const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const assert=require('node:assert/strict');
const path=require('node:path');
const {readFile}=require('node:fs/promises');
const {createHash}=require('node:crypto');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME});
  try {
    const page=await browser.newPage({viewport:{width:1320,height:850}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8775/interactive');
    async function pair(leftFile,rightFile,status){
      await page.waitForFunction(text=>document.querySelector('#status')?.textContent.includes(text),
        status,{timeout:150000});
      for(const [id,file] of [['mainview',leftFile],['altview',rightFile]]){
        const image=page.locator('#'+id);
        const url=await image.getAttribute('src');
        assert.ok(await image.evaluate(el=>el.naturalWidth>0));
        const response=await page.request.get(url);
        const sha=x=>createHash('sha256').update(x).digest('hex');
        assert.equal(response.status(),200);
        assert.equal(sha(await response.body()),sha(await readFile(path.join(__dirname,file))),file);
      }
    }
    await pair('dressed-bust-0.png','old-dressed-bust-0.png','半身 · 0° · 女仆着装 · 拖动');
    await page.getByRole('button',{name:'斜侧',exact:true}).click();
    await pair('dressed-bust-32.png','old-dressed-bust-32.png','半身 · 32° · 女仆着装 · 拖动');
    await page.getByRole('button',{name:'背面',exact:true}).click();
    await pair('dressed-bust-180.png','old-dressed-bust-180.png','半身 · 180° · 女仆着装 · 拖动');
    await page.getByRole('button',{name:'播放微风 · 正面'}).click();
    await pair('发丝微风.webp','old-dressed-bust-0.png','微风循环');
    assert.equal(await page.locator('#breeze').getAttribute('aria-pressed'),'true');
    await page.getByRole('button',{name:'暂停微风'}).click();
    await pair('dressed-bust-0.png','old-dressed-bust-0.png','半身 · 0° · 女仆着装 · 拖动');
    await page.getByRole('button',{name:'发丝近景'}).click();
    await pair('dressed-head-0.png','old-dressed-head-0.png','发丝近景 · 0° · 女仆着装 · 拖动');
    await page.getByLabel('造型').selectOption('base');
    await pair('base-head-0.png','old-base-head-0.png','发丝近景 · 0° · 试衣底模 · 拖动');
    await page.getByLabel('右图').selectOption('design');
    await page.waitForFunction(()=>document.getElementById('other').textContent.includes('设定图'));
    await pair('base-head-0.png','设定脸部.jpg','发丝近景 · 0° · 试衣底模 · 拖动');
    assert.deepEqual(errors,[]);
    console.log('PASS browser: exact side-by-side studio frames for front, three-quarter, back, face, both wardrobes; real breeze playback, pause and design.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
