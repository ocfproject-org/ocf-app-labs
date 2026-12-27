// SPDX-License-Identifier: Apache-2.0
// Optional offline browser submission-cadence diagnostic. This measures
// software WebGL on the selected computer, not physical Android presentation;
// no telemetry, external requests or device identity.
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
   args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:545},hasTouch:true,isMobile:true,offline:true});
  await context.addInitScript(()=>{
   window.paintTimes=[];
   const original=WebGLRenderingContext.prototype.clear;
   WebGLRenderingContext.prototype.clear=function(...a){window.paintTimes.push(performance.now());return original.apply(this,a);};
   const viewport=WebGL2RenderingContext.prototype.viewport;
   WebGL2RenderingContext.prototype.viewport=function(...a){window.paintTimes.push(performance.now());return viewport.apply(this,a);};
  });
  const page=await context.newPage();
  const root=path.resolve(__dirname,'../android/app/src/stillwater/assets');
  const measure=async(init,kind,id,quality)=>{
   const result=await page.evaluate(async({kind,id,quality})=>{
    let timer;
    if(kind==='paths'){
     const map=OCFPaths.getMap();map.resolution=quality;
     map.views.free={id,speed:.75,flow:1,light:'rainbow',hex:'#76d9ff'};
     OCFPathsHost.init(map,'free',0);
     OCFPathsHost.setMap(map);OCFPathsHost.sync('free',0,true);
     const origin=performance.now();
     timer=setInterval(()=>OCFPathsHost.sync('free',(performance.now()-origin)/1000,true),200);
    }else{
     OCF.manual();OCF.set({pose:'seated',field:id,overlay:false,play:true,expansion:.8,
       chakra:'off',system:'off',labels:false,quality,tint:'lilac'});
    }
    await new Promise(r=>setTimeout(r,800)); // shader warm-up
    paintTimes.length=0;
    const start=performance.now();
    const raf=[];
    await new Promise(resolve=>{
     function frame(now){raf.push(now);if(performance.now()-start<2200)requestAnimationFrame(frame);else resolve();}
     requestAnimationFrame(frame);
    });
    const frames=paintTimes.slice();
    clearInterval(timer);
    if(kind==='paths')OCFPathsHost.pause();else OCF.set({play:false});
    function stats(xs){
     const d=xs.slice(1).map((x,i)=>x-xs[i]).filter(x=>x>1).sort((a,b)=>a-b);
     const q=p=>d[Math.min(d.length-1,Math.floor(d.length*p))]??null;
     return {samples:d.length,p50:q(.5),p95:q(.95),p99:q(.99),over50ms:d.filter(x=>x>50).length};
    }
    return {kind,id,quality,raf:stats(raf),drawSubmission:stats(frames)};
   },{kind,id,quality});
   console.log(JSON.stringify(result));
  };
  await page.goto(pathToFileURL(process.env.PATHS_HTML||path.join(root,'stillwater-paths/index.html')).href);
  await page.waitForFunction(()=>Boolean(window.OCFPathsHost));
  for(const quality of ['eco','normal','high'])await measure(null,'paths','passage',quality);
  await page.goto(pathToFileURL(process.env.STILLWATER_HTML||path.join(root,'stillwater/index.html')).href);
  await page.waitForFunction(()=>Boolean(window.OCF&&window.OCF.status().ready));
  for(const field of ['sphere','rebal'])for(const quality of ['balanced','full'])await measure(null,'stillwater',field,quality);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
