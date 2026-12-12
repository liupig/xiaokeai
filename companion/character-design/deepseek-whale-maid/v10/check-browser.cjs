const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const assert=require('node:assert/strict');
const path=require('node:path');
const {readFile}=require('node:fs/promises');
const {createHash}=require('node:crypto');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME});
  try {
    const page=await browser.newPage({viewport:{width:1340,height:840}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8775/interactive?v=10');
    async function pair(left,right,status,caption){
      await page.waitForFunction(([s,c])=>document.querySelector('#status')?.textContent.includes(s)
        &&document.querySelector('#other')?.textContent.includes(c),[status,caption],{timeout:150000});
      for(const [id,file] of [['mainview',left],['altview',right]]){
        const el=page.locator('#'+id);
        assert.ok(await el.evaluate(i=>i.naturalWidth>0));
        const res=await page.request.get(await el.getAttribute('src'));
        assert.equal(res.status(),200);
        const hash=x=>createHash('sha256').update(x).digest('hex');
        assert.equal(hash(await res.body()),hash(await readFile(path.join(__dirname,file))),file);
      }
    }
    await pair('dressed-upper-0.png','上衣设定正面.jpg','上衣近景 · 0°','上衣设定图 · 正面');
    await page.getByRole('button',{name:'侧面',exact:true}).click();
    await pair('dressed-upper-90.png','上衣设定侧面.jpg','上衣近景 · 90°','上衣设定图 · 侧面');
    await page.getByLabel('右图').selectOption('prior');
    await pair('dressed-upper-90.png','prior-dressed-upper-90.png','上衣近景 · 90°','修改前上衣');
    await page.getByRole('button',{name:'斜侧',exact:true}).click();
    await pair('dressed-upper-32.png','prior-dressed-upper-32.png','上衣近景 · 32°','修改前上衣');
    await page.getByLabel('右图').selectOption('outfit');
    await page.getByRole('button',{name:'播放微风 · 正面'}).click();
    await pair('发丝微风.webp','上衣设定正面.jpg','微风循环','上衣设定图 · 正面');
    await page.getByRole('button',{name:'暂停微风'}).click();
    await pair('dressed-bust-0.png','上衣设定正面.jpg','半身 · 0°','上衣设定图 · 正面');
    await page.getByRole('button',{name:'全身',exact:true}).click();
    await pair('dressed-full-0.png','上衣设定正面.jpg','全身 · 0°','上衣设定图 · 正面');
    await page.getByRole('button',{name:'上衣近景',exact:true}).click();
    await page.getByLabel('造型').selectOption('base');
    await pair('base-upper-0.png','上衣设定正面.jpg','上衣近景 · 0° · 试衣底模','上衣设定图 · 正面');
    assert.deepEqual(errors,[]);
    console.log('PASS browser: matched front and profile references, same-angle prior garment, oblique, full figure, fitting base and updated breeze.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
