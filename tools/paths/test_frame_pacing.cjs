// SPDX-License-Identifier: Apache-2.0
// Actual offline renderer with a deterministic, jittered native host clock.
// Rendering uses real WebGL; artificial RAF times isolate the pacing contract
// from desktop GPU throughput. No network/audio/phone telemetry.
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
   args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:545},hasTouch:true,isMobile:true,offline:true});
  await context.addInitScript(()=>{
   let callbacks=[];
   window.requestAnimationFrame=fn=>{callbacks.push(fn);return callbacks.length;};
   window.stepFrame=now=>{const next=callbacks;callbacks=[];next.forEach(fn=>fn(now));};
  });
  const page=await context.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));
  const target=process.env.PATHS_HTML||path.resolve(__dirname,'../../android/app/src/stillwater/assets/stillwater-paths/index.html');
  await page.goto(pathToFileURL(target).href);
  await page.waitForFunction(()=>Boolean(window.OCFPathsHost),{},{polling:50});
  const results=await page.evaluate(()=>{
   const map=OCFPaths.getMap();
   map.views.free={id:'passage',speed:.75,flow:1,light:'rainbow',hex:'#76d9ff'};
   map.pins.focus={...map.views.free,light:'follow'};
   const result=[];
   let now=1000,draws=0;
   const viewport=gl.viewport.bind(gl);
   gl.viewport=(...a)=>{draws++;return viewport(...a);};
   OCFPathsHost.init(map,'free',0);
   for(const [quality,hz] of [['eco',60],['normal',60],['normal',90],['high',120]]){
    map.resolution=quality;
    OCFPathsHost.setMap(map);
    OCFPathsHost.sync('free',0,false);
    OCFPathsHost.sync('free',0,true);
    stepFrame(now+=1000/hz);
    const start=now,first=OCFPathsHost.state(),paint=[],deltas=[];
    let prior=first.meters,lastHost=0,previousPaint=now;
    const frameCount=hz*2;
    for(let i=1;i<=frameCount;i++){
      now=start+i*1000/hz;
      // Coarse host ticks arrive on a varying boundary, sometimes repeated.
      // Delays are < 80 ms and host sample time remains monotonic.
      if(i%Math.round(hz*.2)===3){
       lastHost=Math.max(0,(now-start)/1000-(i%2?.055:.025));
       OCFPathsHost.sync('free',lastHost,true);
      }
      if(i%Math.round(hz*.25)===7)OCFPathsHost.sync('free',lastHost,true);
      const before=draws;
      stepFrame(now);
      const state=OCFPathsHost.state();
      deltas.push(state.meters-prior);prior=state.meters;
      if(draws>before){paint.push(now-previousPaint);previousPaint=now;}
    }
    const sorted=paint.slice().sort((a,b)=>a-b);
    const percentile=p=>sorted[Math.min(sorted.length-1,Math.floor(p*sorted.length))];
    result.push({quality,hz,draws:paint.length,p95PaintMs:percentile(.95),p99PaintMs:percentile(.99),
      zeroOrReverse:deltas.filter(x=>x<=0).length, minStep:Math.min(...deltas),
      maxStep:Math.max(...deltas),distance:prior-first.meters});
    // Pause and explicit seek must still be exact rather than interpolated.
    OCFPathsHost.sync('free',9.25,false);stepFrame(now+=1000/hz);
    const paused=OCFPathsHost.state();
    stepFrame(now+=1000/hz);
    const stopped=OCFPathsHost.state();
    if(paused.elapsed!==9.25||paused.meters!==9.25*.75||stopped.meters!==paused.meters)
      throw Error('Pause/seek is no longer exact');
   }
   // Continuous pinned view across a cue changes colour only, not trajectory.
   OCFPathsHost.sync('focus.15',10,true);stepFrame(now+=16.667);
   stepFrame(now+=16.667);
   const before=OCFPathsHost.state();
   OCFPathsHost.sync('focus.16',before.elapsed+.01,true);
   stepFrame(now+=16.667);
   const after=OCFPathsHost.state();
   OCFPathsHost.sync('focus.16',3,true);stepFrame(now+=16.667);
   const seek=OCFPathsHost.state();
   map.reduced=true;OCFPathsHost.setMap(map);OCFPathsHost.sync('focus.16',3,false);
   stepFrame(now+=16.667);
   const reduced=OCFPathsHost.state();
   return {result,pinDelta:after.meters-before.meters,pinLight:after.light,
     seekMeters:seek.meters,reducedMeters:reduced.meters,reducedWind:reduced.wind,glError:gl.getError()};
  });
  console.log(JSON.stringify(results,null,2));
  assert.equal(results.glError,0);
  assert.deepEqual(errors,[]);
  if(!process.env.BASELINE){
   for(const r of results.result){
    assert.equal(r.zeroOrReverse,0,`${r.quality} camera phase snapped or stalled`);
    assert.ok(r.maxStep<=.75/r.hz*1.16,`${r.quality} camera phase jumped`);
    assert.ok(r.distance>1.3&&r.distance<1.6);
    assert.ok(r.p99PaintMs<=1000/(r.quality==='eco'?30:r.hz===90?45:60)+.5);
   }
   assert.ok(results.pinDelta>0&&results.pinDelta<.02);
   assert.equal(results.pinLight,'red');
   assert.equal(results.seekMeters,3*.75);
   assert.equal(results.reducedMeters,0);
   assert.equal(results.reducedWind,0);
  }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
