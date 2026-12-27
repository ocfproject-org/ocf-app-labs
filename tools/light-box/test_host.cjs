// SPDX-License-Identifier: Apache-2.0
// Browser rehearsal of exact authored runtime and data-only host adapter.
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',
   args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:915},hasTouch:true,isMobile:true,offline:true});
  const page=await context.newPage(),errors=[],remote=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
  const target=path.resolve(__dirname,'../../android/app/src/stillwater/assets/stillwater-light-box/index.html');
  await page.goto(pathToFileURL(target).href);
  const ev=fn=>page.evaluate(fn);
  const settle=()=>ev(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const click=sel=>page.locator(sel).first().tap();
  assert.equal(await ev(()=>document.body.classList.contains('host-pending')),true);
  assert.equal(await ev(()=>getComputedStyle(document.querySelector('main')).visibility),'hidden');
  assert.equal(await ev(()=>paintedFrame),false);
  assert.equal(await ev(()=>rendererStarted),false);
  assert.equal(await ev(()=>OCFLightBox.status().ready),false);
  assert.equal(await ev(()=>OCFLightBox.init('trip')),true);
  assert.equal(await ev(()=>rendererStarted),true);
  assert.equal(await ev(()=>document.body.classList.contains('host-pending')),false);
  // Android WebView may start with an indefinite root height. The embedded
  // viewport is explicitly fixed and must never report a zero-height canvas.
  await ev(()=>{document.documentElement.style.height='auto';});
  for(const viewport of [{width:412,height:540},{width:844,height:250},{width:412,height:915}]){
    await page.setViewportSize(viewport);await settle();
    const extent=await ev(()=>({w:canvas.getBoundingClientRect().width,h:canvas.getBoundingClientRect().height,ready:OCFLightBox.status().ready}));
    assert.ok(extent.w>1&&extent.h>1&&extent.ready,JSON.stringify(extent));
    assert.ok(await ev(()=>canvas.width*canvas.height<=281000 && paintedFrame));
  }
  await ev(()=>{canvas.style.height='0px';});
  assert.equal(await ev(()=>OCFLightBox.status().ready),false);
  await ev(()=>{canvas.style.height='';});await settle();
  assert.equal(await ev(()=>OCFLightBox.status().ready),true);
  await ev(()=>{paintedFrame=false;});assert.equal(await ev(()=>OCFLightBox.status().ready),false);
  await ev(()=>resize());await settle();assert.equal(await ev(()=>OCFLightBox.status().ready),true);

  assert.equal(await ev(()=>OCFLightBox.duration(1800)),true);
  assert.equal(await ev(()=>OCFLightBox.loop(true)),true);
  for(let i=0;i<7;i++){
    await page.evaluate(i=>OCFLightBox.position((i+.3)*1800/7),i);await settle();
    assert.equal(await ev(()=>OCFLightBox.status().level),15+i);
  }
  assert.equal(await ev(()=>OCFLightBox.status().seconds),1800);
  await ev(()=>{OCFLightBox.position(600);OCFLightBox.play()});await page.waitForTimeout(600);
  assert.equal(await ev(()=>OCFLightBox.status().progress),1/3,'Flutter clock only');
  assert.equal(await ev(()=>OCFLightBox.motion(true)),true);
  await ev(()=>OCFLightBox.pause());assert.equal(await ev(()=>OCFLightBox.status().playing),false);
  assert.equal(await ev(()=>gl.getError()),0);
  await ev(()=>OCFLightBox.init('box'));await settle();
  await page.waitForFunction(()=>document.querySelectorAll('#gallery img').length===12&&[...document.querySelectorAll('#gallery img')].every(x=>x.complete&&x.naturalWidth));
  assert.equal(await ev(()=>OCFLightBox.duration(1200)),true);
  for(let i=0;i<12;i++)await page.locator('#gallery button').nth(i).tap();
  assert.equal(await ev(()=>OCFLightBox.status().chosenCount),12);
  assert.equal(await ev(()=>OCFLightBox.status().manualRevision)>0,true);
  await click('#clear');assert.equal(await ev(()=>OCFLightBox.status().chosenCount),0);
  await click('[data-tab=materials]');
  for(let i=0;i<6;i++){
    await page.locator('#swatches button').nth(i).tap();
    assert.equal(await page.evaluate(i=>paint.title===guide.skins[i][0],i),true);
  }
  await page.fill('[aria-label="Shell hexadecimal color"]','#aabbcc');
  assert.equal(await ev(()=>paint.shell),'#aabbcc');
  await click('#chooseSkin');assert.equal(await ev(()=>OCFLightBox.takeRequest()),'texture');
  const photo=await ev(()=>document.querySelector('#gallery img').src);
  const receive=async(kind,raw)=>{
    assert.equal(await page.evaluate(kind=>OCFLightBox.receiveStart(kind),kind),true);
    for(let i=0;i<raw.length;i+=20000)assert.equal(await page.evaluate(chunk=>OCFLightBox.receiveChunk(chunk),raw.slice(i,i+20000)),true);
    assert.equal(await ev(()=>OCFLightBox.receiveFinish()),true);
    await page.waitForFunction(()=>OCFLightBox.receiveResult()!=='pending');
    assert.equal(await ev(()=>OCFLightBox.receiveResult()),'ok');
    await ev(()=>OCFLightBox.operationDone(true,''));
  };
  await receive('texture',photo);assert.equal(await ev(()=>paint.grain),'custom');
  await click('[data-tab=custom]');
  await page.fill('#label','Car keys');
  await page.fill('#glyph','CK');await click('#make');
  assert.equal(await ev(()=>OCFVisual.design().catalog[12].glyph),'CK');
  await click('[data-tab=custom]');await page.fill('#label','Photo');
  await click('#choosePicture');assert.equal(await ev(()=>OCFLightBox.takeRequest()),'picture');
  await receive('picture',photo);await click('#make');
  assert.equal(await ev(()=>OCFVisual.design().catalog[13].label),'Photo');
  await click('[data-tab=custom]');await click('#object + details summary');await page.locator('#object + details button').filter({hasText:'Job'}).tap();
  await page.fill('#label','Work project');await page.check('#recolor');await click('#make');
  await click('[data-tab=custom]');await click('#save');assert.equal(await ev(()=>OCFLightBox.takeRequest()),'save');
  const len=await ev(()=>OCFLightBox.snapshotDesign());
  let saved='';for(let i=0;i<len;i+=20000)saved+=await page.evaluate(i=>OCFLightBox.designChunk(i,20000),i);
  await ev(()=>{OCFLightBox.clearSnapshot();OCFLightBox.operationDone(true,'')});
  const spec=JSON.parse(saved);assert.equal(spec.catalog[6].label,'Work project');assert.ok(spec.catalog[6].color);
  assert.ok(spec.catalog[13].image);assert.deepEqual(spec.chosen,[12,13]);
  await click('#clear');await click('[data-tab=custom]');await click('#load');
  assert.equal(await ev(()=>OCFLightBox.takeRequest()),'restore');await receive('design',saved);
  assert.equal(await ev(()=>OCFLightBox.status().chosenCount),2);
  await page.setViewportSize({width:844,height:390});await settle();
  assert.equal(await ev(()=>document.body.scrollWidth<=innerWidth),true);
  await ev(()=>OCFLightBox.presentationFullscreen(true));await settle();
  assert.equal(await ev(()=>getComputedStyle(document.querySelector('aside')).display),'none');
  assert.equal(await ev(()=>document.querySelector('#stage').getBoundingClientRect().width),844);
  await ev(()=>OCFLightBox.presentationFullscreen(false));await settle();
  assert.equal(await ev(()=>gl.getError()),0);
  assert.deepEqual(remote,[]);assert.deepEqual(errors,[]);
  // Each locale gets a new immutable native page; no personal label is translated.
  const copy={
    en:['Blue','Bogeyman','Finishes','Saved privately on this device.'],
    es:['Azul','Monstruo del miedo','Acabados','Guardado de forma privada en este dispositivo.'],
    pt:['Azul','Bicho-papão','Acabamentos','Salvo de forma privada neste dispositivo.'],
    fr:['Bleu','Croquemitaine','Finitions','Enregistré en privé sur cet appareil.'],
    zh:['蓝色','恐惧怪兽','饰面','已私密保存在此设备上。']
  };
  for(const [locale,expected] of Object.entries(copy)){
    await page.goto(pathToFileURL(target).href);
    assert.equal(await page.evaluate(locale=>OCFLightBox.init('trip',locale),locale),true);
    await settle();
    assert.equal(await ev(()=>document.querySelector('#tone').textContent),expected[0]);
    assert.equal(await ev(()=>Object.keys(localeCatalog.en).length),await page.evaluate(locale=>Object.keys(localeCatalog[locale]).length,locale));
    await page.evaluate(locale=>OCFLightBox.init('box',locale),locale);await settle();
    assert.equal(await ev(()=>document.querySelectorAll('#gallery button')[8].textContent),expected[1]);
    assert.equal(await ev(()=>document.querySelector('[data-tab=materials]').textContent),expected[2]);
    await ev(()=>OCFLightBox.operationDone(true,'private_saved'));
    assert.equal(await ev(()=>document.querySelector('#toast').textContent),expected[3]);
    const design=await ev(()=>OCFVisual.design());
    design.catalog[8].label='Bogeyman';design.catalog[8].customLabel=true;
    await page.evaluate(d=>OCFVisual.importDesign(d),design);await settle();
    assert.equal(await ev(()=>document.querySelectorAll('#gallery button')[8].textContent),'Bogeyman');
    assert.equal(await ev(()=>OCFVisual.design().catalog[8].customLabel),true);
    assert.equal(await ev(()=>gl.getError()),0);
  }
  assert.deepEqual(remote,[]);assert.deepEqual(errors,[]);
  console.log('PASS locale en/es/pt/fr/zh stable IDs, authored colors and default symbols, UI labels and native messages, exact personalized label retained');
  console.log('PASS exact embedded browser: seven authored colors, 30/20 minutes, single host clock, 12 symbols, six finishes, local texture, picture and initials, rename/tint, private design snapshot/restore, rotation, fullscreen and no requests');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
