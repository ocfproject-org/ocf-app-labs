// SPDX-License-Identifier: Apache-2.0
// Compare real offline WebGL pixels against an explicitly supplied pre-change runtime.
const path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url'),{chromium}=require('playwright');
(async()=>{
 if(!process.env.BASELINE_STILLWATER_HTML)throw Error('Set BASELINE_STILLWATER_HTML to the reviewed pre-change HTML.');
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:545},hasTouch:true,isMobile:true,offline:true});
  await context.addInitScript(()=>{let callbacks=[];window.requestAnimationFrame=fn=>{callbacks.push(fn);return callbacks.length};window.stepFrame=now=>{let c=callbacks;callbacks=[];c.forEach(fn=>fn(now))}});
  const paths=[process.env.BASELINE_STILLWATER_HTML,path.resolve(__dirname,'../android/app/src/stillwater/assets/stillwater/index.html')];
  const receipts=[];
  for(const file of paths){
   const page=await context.newPage();await page.goto(pathToFileURL(file).href);
   await page.waitForFunction(()=>Boolean(window.OCF&&window.OCF.status().ready),{},{polling:50});
   const values=await page.evaluate(()=>{
    let now=1000;const results=[];
    const canvas=document.getElementById('view');
    for(const pose of ['seated','standing','supine'])for(const quality of ['balanced','full'])for(const [field,overlay] of [['sphere',false],['sphere',true],['rebal',false]]){
      OCF.manual();OCF.set({pose,quality,field,overlay,play:false,expansion:.8,chakra:'off',system:'off',labels:false,tint:'lilac'});
      OCF.seek(13.25);stepFrame(now+=16.667);
      results.push({pose,quality,field,overlay,png:canvas.toDataURL('image/png')});
    }
    return results;
   });
   receipts.push(values.map(({png,...rest})=>({...rest,sha:crypto.createHash('sha256').update(png).digest('hex')})));
   await page.close();
  }
  for(let i=0;i<receipts[0].length;i++)assert.deepEqual(receipts[0][i],receipts[1][i]);
  assert.ok(new Set(receipts[0].map(r=>r.sha)).size>10,'Distinct nonblank real images expected');
  console.log('PASS',receipts[0].length,'exact SHA-256-identical offline real WebGL Stillwater field frames, 3 poses × 2 quality × 3 field/overlay');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});
