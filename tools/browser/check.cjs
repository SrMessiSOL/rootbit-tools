const { chromium }=require('playwright-core');
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{
 const url='https://local.invalid/',browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:true});
 try{
 const context=await browser.newContext();
 let offline=false;const bad=[];
 await context.route('**/*',route=>{
  const u=route.request().url(),name=u.slice(url.length)||'index.html';
  if(offline||!u.startsWith(url)||!/^[-.\w]+$/.test(name)||!fs.existsSync(path.join(process.argv[2],name))){
   bad.push(u);return route.abort();
  }
  return route.fulfill({path:path.join(process.argv[2],name)});
 });
 const page=await context.newPage();
 page.on('pageerror',console.error);
 await page.goto(url);
 await page.waitForSelector('#save:enabled,#status.bad',{timeout:50000});
 if(await page.isDisabled('#save'))throw Error(await page.innerText('#out'));
 offline=true;
 await context.setOffline(true);
 for(const width of [1440,390,320]){
 await page.setViewportSize({width,height:870});
 for(const example of ['bounded','counter','fees']){
 await page.selectOption('#example',example);
 await page.waitForSelector('#save:enabled',{timeout:8000});
 await page.click('#run');
 await page.waitForFunction(()=>document.querySelector('#tab').value==='simulation'&&!document.querySelector('#save').disabled,null,{timeout:8000});
 const r=JSON.parse(await page.innerText('#out'));
 assert.equal(r.status,0);
 assert.ok(r.steps.length);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 const output=await page.evaluate(()=>({source:$('src').value,fixture:$('fixture').value,elf:compiled.elf,simulation:compiled.simulation}));
 fs.writeFileSync(path.join(process.argv[3],example+'.json'),JSON.stringify(output));
 }
 console.log(width,'OK');
 }
 assert.deepEqual(bad,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
