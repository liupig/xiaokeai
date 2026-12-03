const {chromium}=require(process.env.MAID_PLAYWRIGHT);
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.MAID_CHROME,headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1300,height:890},deviceScaleFactor:1});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://127.0.0.1:8773/');
    async function loaded(){
      await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('已渲染')&&
        document.querySelector('#result').naturalWidth===660,{},{timeout:90000});
    }
    await loaded();await page.screenshot({path:path.join(__dirname,'网页实拍-全身.jpg'),quality:92});
    for(const [name,file] of [['头脸','头脸'],['服饰','衣装']]){
      await page.getByRole('button',{name,exact:true}).click();await loaded();
      await page.screenshot({path:path.join(__dirname,'网页实拍-'+file+'.jpg'),quality:92});
    }
    await page.getByRole('button',{name:'侧面',exact:true}).click();await loaded();
    await page.getByLabel('材质',{exact:true}).selectOption('clay');await loaded();
    console.log('Reference, rendered model, face, dress, profile and clay controls checked;',errors);
    if(errors.length) process.exitCode=1;
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
