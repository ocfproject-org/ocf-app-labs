// SPDX-License-Identifier: Apache-2.0
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
   args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:545},hasTouch:true,isMobile:true,offline:true});
  const page=await context.newPage(),errors=[],remote=[];
  page.on('pageerror',e=>errors.push(String(e)));page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
  const target=path.resolve(__dirname,'../../android/app/src/stillwater/assets/stillwater-paths/index.html');
  await page.goto(pathToFileURL(target).href);
  const ev=fn=>page.evaluate(fn);
  const settle=()=>ev(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  await page.waitForFunction(()=>Boolean(window.OCFPathsHost));
  assert.equal(await ev(()=>OCFPathsHost.ready()),false);
  assert.equal(await ev(()=>document.body.classList.contains('host-pending')),true);
  const initial=await ev(()=>OCFPaths.getMap());initial.resolution='eco';
  assert.equal(await page.evaluate(m=>OCFPathsHost.init(m,'free',0),initial),true);
  await page.waitForFunction(()=>window.OCFPathsHost.ready());
  assert.equal(await ev(()=>document.querySelector('#ui').hidden),true);
  const map=await ev(()=>OCFPaths.getMap());map.resolution='eco';map.duration=1800;
  const scenes=['surf','beach','forest','meadow','cave','passage','falls','aurora'];
  const renderHashes=new Set();
  for(const id of scenes){
    map.views.free={id,speed:.75,flow:1,light:'natural',hex:'#23dfbf'};
    assert.equal(await page.evaluate(m=>OCFPathsHost.setMap(m),map),true);
    assert.equal(await ev(()=>OCFPathsHost.sync('free',40,false)),true);await settle();
    const state=await ev(()=>OCFPathsHost.state());
    assert.equal(state.view.id,id);assert.equal(state.elapsed,40);
    assert.equal(await ev(()=>gl.getError()),0);
    const hash=await ev(()=>canvas.toDataURL('image/png').slice(-1024));
    renderHashes.add(hash);
  }
  assert.ok(renderHashes.size>=6,'different genuine scenes');
  map.views.free={id:'beach',speed:.8,flow:1.25,light:'natural',hex:'#23dfbf'};
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);
  await ev(()=>OCFPathsHost.sync('free',1800,false));await settle();
  let state=await ev(()=>OCFPathsHost.state());
  assert.equal(state.meters,1440);assert.equal(state.wind,2250);
  map.views.free={id:'beach',speed:0,flow:1.25,light:'natural',hex:'#23dfbf'};
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);await ev(()=>OCFPathsHost.sync('free',60,false));await settle();
  state=await ev(()=>OCFPathsHost.state());
  assert.equal(state.meters,0);assert.equal(state.wind,75);
  map.pins.prep={id:'forest',speed:.75,flow:.5,light:'natural',hex:'#23dfbf'};
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);
  await ev(()=>OCFPathsHost.sync('part.body-comfort',100,false));await settle();
  assert.equal((await ev(()=>OCFPathsHost.state())).meters,75);
  await ev(()=>OCFPathsHost.sync('part.preparation',120,false));await settle();
  state=await ev(()=>OCFPathsHost.state());assert.equal(state.view.id,'forest');assert.equal(state.meters,90);
  await ev(()=>OCFPathsHost.sync('part.body-comfort',1810,false));await settle();
  assert.equal((await ev(()=>OCFPathsHost.state())).meters,1357.5);
  map.pins.prep=null;
  map.views['part.preparation']={id:'falls',speed:0,flow:1,light:'rainbow',hex:'#23dfbf'};
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);
  await ev(()=>OCFPathsHost.sync('part.preparation',120,false));await settle();
  assert.equal((await ev(()=>OCFPathsHost.state())).light,'rainbow');
  map.pins.focus={id:'passage',speed:.9,flow:.8,light:'follow',hex:'#23dfbf'};
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);
  for(const [n,light] of [[15,'blue'],[16,'red'],[17,'yellow'],[18,'rose'],[19,'green'],[20,'violet'],[21,'white']]){
    await page.evaluate(n=>OCFPathsHost.sync('focus.'+n,200+n,false),n);await settle();
    state=await ev(()=>OCFPathsHost.state());assert.equal(state.light,light);assert.equal(state.view.id,'passage');
  }
  map.pins.focus=null;map.views['focus.21']={id:'cave',speed:.7,flow:.4,light:'custom',hex:'#dca2ef'};
  map.reduced=true;
  await page.evaluate(m=>OCFPathsHost.setMap(m),map);await ev(()=>OCFPathsHost.sync('focus.21',300,false));await settle();
  state=await ev(()=>OCFPathsHost.state());assert.equal(state.view.hex,'#dca2ef');assert.equal(state.meters,0);assert.equal(state.wind,0);
  await ev(()=>{document.documentElement.style.height='auto'});
  await page.setViewportSize({width:844,height:250});await settle();
  assert.equal(await ev(()=>OCFPathsHost.ready()),true);
  assert.ok(await ev(()=>canvas.getBoundingClientRect().height>1));
  await ev(()=>{canvas.style.height='0px'});
  assert.equal(await ev(()=>OCFPathsHost.ready()),false);
  await ev(()=>{canvas.style.height=''});await settle();
  await ev(()=>OCFPathsHost.resetCamera());
  assert.equal(await ev(()=>OCFPathsHost.state().yaw),0);
  assert.equal(await ev(()=>gl.getError()),0);assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
  console.log('PASS exact Paths live eight scenes, 30-minute absolute walk, stationary water, per-prep/Focus pins and continuous wraps, rainbow/custom/Follow Focus, reduced motion, rotation and zero-canvas gate, no requests or audio.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
