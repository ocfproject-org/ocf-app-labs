// SPDX-License-Identifier: Apache-2.0
// Actual offline WebGL canvas and model geometry, not a duplicate mock sphere.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),os=require('node:os'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
   args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'ocf-envelope-probe-'));
 try {
  const context=await browser.newContext({viewport:{width:412,height:915},hasTouch:true,isMobile:true,offline:true});
  await context.addInitScript(()=>{let callbacks=[];window.requestAnimationFrame=fn=>{callbacks.push(fn);return callbacks.length};
    window.stepFrame=now=>{const list=callbacks;callbacks=[];list.forEach(fn=>fn(now))}});
  const page=await context.newPage(),errors=[],requests=[];
  page.on('pageerror',e=>errors.push(String(e)));page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
  const target=path.resolve(__dirname,'../android/app/src/stillwater/assets/stillwater/index.html');
  // Expose read-only renderer internals in a temporary test fixture only.
  // All production HTML, model bytes, WebGL functions and canvas are unchanged
  // except for this inspection accessor before the original IIFE closes.
  const original=fs.readFileSync(target,'utf8'),anchor="pose('seated');requestAnimationFrame(animate);";
  assert.equal(original.split(anchor).length,2);
  const fixture=path.join(scratch,'viewer.html');
  fs.writeFileSync(fixture,original.replace(anchor,anchor+`
window.__probe=()=>({encoded,ballEnvelope,camera,render,canvas,$,
    get right(){return right},get above(){return above},get scale(){return scale},get chakraIDs(){return chakraIDs}});
`));
  await page.goto(pathToFileURL(fixture).href);
  await page.waitForFunction(()=>Boolean(window.OCF&&window.OCF.status().ready),{},{polling:50});
  for(const viewport of [{width:412,height:915},{width:915,height:412}]){
    await page.setViewportSize(viewport);
    const results=await page.evaluate(()=>{
      let now=1000, cases=0, pixels=0;
      const probe=window.__probe(),{encoded,ballEnvelope,camera,render,canvas,$}=probe;
      const check=(pass,msg)=>{if(!pass)throw Error(msg)};
      function draw(){window.stepFrame(now+=1000/60);render();return canvas.toDataURL('image/png')}
      function vertices(pose){
        const bytes=Uint8Array.from(atob(encoded[pose]),c=>c.charCodeAt(0));
        const len=new DataView(bytes.buffer).getUint32(12,true);
        const doc=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+len)));
        return doc.meshes.flatMap(m=>{
          const a=doc.accessors[m.primitives[0].attributes.POSITION],v=doc.bufferViews[a.bufferView];
          const data=new Float32Array(bytes.buffer,28+len+v.byteOffset,v.byteLength/4),points=[];
          for(let i=0;i<data.length;i+=3)points.push([data[i],data[i+1],data[i+2]]);
          return points;
        });
      }
      for(const pose of ['seated','standing','supine']){
        const points=vertices(pose);
        for(const quality of ['full','balanced'])for(const overlay of [false,true]){
          OCF.manual();OCF.set({pose,quality,field:'sphere',overlay,play:false,expansion:.78,chakra:'off',system:'off',labels:false,tint:'gold'});
          const first=ballEnvelope(.78),later=ballEnvelope(1),seed=ballEnvelope(0);
          check(later.radius>=first.radius*1.17,'Later expansion visibly grows');
          check(JSON.stringify(first.origin)===JSON.stringify(later.origin),'Established center remains fixed');
          check(Math.abs(seed.radius-.041)<1e-9,'Heart seed remains local');
          const maxVertex=Math.max(...points.map(v=>Math.hypot(...v.map((p,i)=>p-first.origin[i]))));
          check(first.radius>=maxVertex*1.099,pose+' first surround missed a vertex');
          for(const zoom of [.6,1,2.7])for(const [yaw,pitch] of [[0,0],[1.2,.8],[-1.4,-1.1]]){
            OCF.set({yaw,pitch,play:false});$('zoom').value=zoom;$('zoom').oninput();camera();
            // Orthogonal projection of each model vertex stays inside the
            // projected sphere at any orbit and explicitly selected zoom.
            for(const v of points){
              const d=v.map((p,i)=>p-first.origin[i]);
              const x=d.reduce((s,p,i)=>s+p*probe.right[i],0)*probe.scale;
              const y=d.reduce((s,p,i)=>s+p*probe.above[i],0)*probe.scale;
              check(Math.hypot(x,y)<=first.radius*probe.scale/1.09,'Projected body outside sphere');
            }
            if(zoom===1)check(later.radius*probe.scale<Math.min(canvas.width,canvas.height)/2,'Default full sphere clipped');
            cases++;
          }
          OCF.set({yaw:0,pitch:0});$('zoom').value=1;$('zoom').oninput();
          const sample=(motion,playing,reducedMotion=false,expansion=.78)=>({pose,position_ms:9204,field:'sphere',expansion,overlay,
            selected:'chakra-heart',system:'off',labels:false,region:'all',centers:probe.chakraIDs.map(id=>({id,strength:0,color:'#ffffff',elapsed_ms:0})),motion_ms:motion,playing,reducedMotion});
          OCF.frame(sample(1000,true));const live=draw();
          for(let i=0;i<20;i++)draw();
          check(draw()!==live,pose+' active held particles did not move');
          check(ballEnvelope(.78).radius===first.radius,'Held shell radius changed with time');
          OCF.frame(sample(4500,false));const paused=draw();check(draw()===paused,'Paused pixels changed');
          OCF.frame(sample(9000,false));check(draw()!==paused,'Seek had no effect');
          OCF.frame(sample(4500,false));check(draw()===paused,'Seek not deterministic');
          OCF.frame(sample(1234,true,true));const still=draw();check(draw()===still,'Reduced-motion pixels moved');
          OCF.frame(sample(8900,false,true));check(draw()===still,'Reduced motion depends on time');
          OCF.frame(sample(4500,false,false,1));check(draw()!==paused,'Second expansion not visibly larger');
          pixels++;
        }
      }
      return {cases,pixels};
    });
    console.log('PASS',viewport,results);
  }
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
 }finally{await browser.close();fs.rmSync(scratch,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
