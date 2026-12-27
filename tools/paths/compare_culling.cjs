// SPDX-License-Identifier: Apache-2.0
// Rehearsal-only comparison against an explicitly supplied pre-change runtime.
// Frames are real WebGL PNGs; geometry submission is counted at the GL boundary.
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 if(!process.env.BASELINE_PATHS_HTML)throw Error('Set BASELINE_PATHS_HTML to the reviewed pre-change HTML.');
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
  args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:545},hasTouch:true,isMobile:true,offline:true});
  await context.addInitScript(()=>{
   let callbacks=[];
   window.requestAnimationFrame=fn=>{callbacks.push(fn);return callbacks.length;};
   window.stepFrame=now=>{const next=callbacks;callbacks=[];next.forEach(fn=>fn(now));};
  });
  const states=[];
  for(const html of [process.env.BASELINE_PATHS_HTML,path.resolve(__dirname,'../../android/app/src/stillwater/assets/stillwater-paths/index.html')]){
   const page=await context.newPage();
   await page.goto(pathToFileURL(html).href);
   await page.waitForFunction(()=>Boolean(window.OCFPathsHost),{},{polling:50});
   const result=await page.evaluate(()=>{
    const map=OCFPaths.getMap();map.resolution='eco';
    let now=1000,vertices=0;
    const original=gl.drawArrays.bind(gl);
    gl.drawArrays=(kind,first,count)=>{vertices+=count;return original(kind,first,count);};
    OCFPathsHost.init(map,'free',0);
    const results=[];
    for(const id of ['passage','cave','falls']){
     map.views.free={id,speed:.75,flow:1,light:'rainbow',hex:'#76d9ff'};
     OCFPathsHost.setMap(map);
     for(const seconds of [0,5.333333333333333,17.1,41.5,84.66666666666667,173.2]){
      OCFPathsHost.sync('free',seconds,false);
      vertices=0;stepFrame(now+=1000/60);gl.finish();
      results.push({id,seconds,yaw:0,pitch:0,vertices,png:canvas.toDataURL(),error:gl.getError()});
     }
     // Exercise extreme touch camera near left/right/pitched frustum edges.
     for(const [dx,dy] of [[-400,250],[400,-250]]){
      OCFPathsHost.resetCamera();
      canvas.onpointerdown({isPrimary:true,clientX:200,clientY:200,pointerId:1});
      canvas.onpointermove({isPrimary:true,clientX:200+dx,clientY:200+dy,pointerId:1});
      canvas.onpointerup({isPrimary:true});
      vertices=0;stepFrame(now+=1000/60);gl.finish();
      const {yaw,pitch}=OCFPathsHost.state();
      results.push({id,seconds:173.2,yaw,pitch,vertices,png:canvas.toDataURL(),error:gl.getError()});
     }
     OCFPathsHost.resetCamera();
    }
    return results;
   });
   states.push(result.map(({png,...rest})=>({...rest,sha:crypto.createHash('sha256').update(png).digest('hex')})));
   await page.close();
  }
  let oldVertices=0,newVertices=0;
  for(let i=0;i<states[0].length;i++){
   const a=states[0][i],b=states[1][i];
   assert.equal(a.error,0);assert.equal(b.error,0);
   assert.equal(a.sha,b.sha,`Pixel difference in ${a.id} at ${a.seconds}, yaw ${a.yaw}`);
   assert.ok(b.vertices<=a.vertices);
   oldVertices+=a.vertices;newVertices+=b.vertices;
   console.log(JSON.stringify({id:a.id,seconds:a.seconds,yaw:a.yaw,pitch:a.pitch,old:a.vertices,new:b.vertices,sha:a.sha}));
  }
  console.log(JSON.stringify({frames:states[0].length,oldVertices,newVertices,reduction:1-newVertices/oldVertices}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
