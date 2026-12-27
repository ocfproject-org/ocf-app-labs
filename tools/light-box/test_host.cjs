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
  const checkNames=async(selector,count)=>{
    const result=await page.evaluate(sel=>[...document.querySelectorAll(sel)].map(button=>{
      const name=button.querySelector('.symbol-name');
      const r=button.getBoundingClientRect(),b=name.getBoundingClientRect();
      return {name:name.textContent,readable:b.width>0&&b.height>0&&
        b.left>=r.left-1&&b.right<=r.right+1&&b.top>=r.top-1&&b.bottom<=r.bottom+1&&
        parseFloat(getComputedStyle(name).fontSize)>=14&&r.height>=44&&r.width>=44&&
        button.scrollWidth<=button.clientWidth+1&&button.scrollHeight<=button.clientHeight+1};
    }),selector);
    assert.equal(result.length,count);
    for(const entry of result)assert.ok(entry.name&&entry.readable,selector+' '+JSON.stringify(entry));
  };
  const trayNames=()=>ev(()=>[...document.querySelectorAll('#chosenSymbols .symbol-name')].map(n=>n.textContent));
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
  await page.waitForFunction(()=>document.querySelectorAll('#gallery img').length===13&&[...document.querySelectorAll('#gallery img')].every(x=>x.complete&&x.naturalWidth));
  assert.equal(await ev(()=>OCFLightBox.duration(1200)),true);
  for(let i=0;i<13;i++)await page.locator('#gallery button').nth(i).tap();
  assert.equal(await ev(()=>OCFLightBox.status().chosenCount),13);
  assert.equal(await ev(()=>OCFLightBox.status().phaseCount),16);
  assert.equal(await ev(()=>OCFLightBox.position(1200*13.5/15.5)),true);
  await settle();
  assert.equal(await ev(()=>OCFLightBox.status().phaseLabel),'Expectations');
  // Readable labels stay associated with the same objects after resize.
  // Current-item reveal is independent of the host clock and reduced motion.
  for(const viewport of [{width:320,height:490},{width:640,height:300},{width:844,height:250},{width:412,height:684}]){
    await page.setViewportSize(viewport);await settle();
    await checkNames('#gallery button',13);
    await checkNames('#chosenSymbols button',13);
    assert.deepEqual(await trayNames(),await ev(()=>chosen.map(itemLabel)));
    assert.equal(await ev(()=>document.querySelector('#chosenSymbols [aria-current=true] .symbol-name').textContent),'Expectations');
    assert.ok(await ev(()=>{
      const row=$('chosenSymbols').getBoundingClientRect();
      const active=$('chosenSymbols').lastElementChild.getBoundingClientRect();
      return active.left>=row.left-1&&active.right<=row.right+1&&
        [...$('chosenSymbols').children].every((chip,i)=>
          chip.querySelector('img').naturalWidth>0&&chip.querySelector('.symbol-order').textContent===String(i+1)&&
          $('gallery').children[i].dataset.order===String(i+1))&&
        document.body.scrollWidth<=innerWidth&&canvas.clientHeight>1;
    }));
  }
  const beforeReview=await ev(()=>[OCFVisual.design().chosen,OCFLightBox.status().progress]);
  await click('#chosenSymbols [aria-current=true]');
  assert.equal(await ev(()=>document.activeElement===$('gallery').lastElementChild),true);
  assert.deepEqual(await ev(()=>[OCFVisual.design().chosen,OCFLightBox.status().progress]),beforeReview);
  await ev(()=>OCFLightBox.position(1200*1.5/15.5));await settle();
  assert.equal(await ev(()=>$('chosenSymbols').firstElementChild.getAttribute('aria-current')),'true');
  assert.equal(await ev(()=>$('chosenSymbols').scrollLeft),0);
  await page.setViewportSize({width:412,height:915});await settle();
  assert.equal(await ev(()=>gl.getError()),0);
  assert.equal(await ev(()=>OCFLightBox.status().manualRevision)>0,true);
  await click('#clear');assert.equal(await ev(()=>OCFLightBox.status().chosenCount),0);
  assert.ok(await ev(()=>$('chosenSymbols').hidden&&!$('chosenSymbols').childElementCount));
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
  assert.equal(await ev(()=>OCFVisual.design().catalog[13].glyph),'CK');
  await click('[data-tab=custom]');await page.fill('#label','Photo');
  await click('#choosePicture');assert.equal(await ev(()=>OCFLightBox.takeRequest()),'picture');
  await receive('picture',photo);await click('#make');
  assert.equal(await ev(()=>OCFVisual.design().catalog[14].label),'Photo');
  await click('[data-tab=custom]');await click('#object + details summary');await page.locator('#object + details button').filter({hasText:'Job'}).tap();
  await page.fill('#label','Work project');await page.check('#recolor');await click('#make');
  await click('[data-tab=custom]');await click('#save');assert.equal(await ev(()=>OCFLightBox.takeRequest()),'save');
  const len=await ev(()=>OCFLightBox.snapshotDesign());
  let saved='';for(let i=0;i<len;i+=20000)saved+=await page.evaluate(i=>OCFLightBox.designChunk(i,20000),i);
  await ev(()=>{OCFLightBox.clearSnapshot();OCFLightBox.operationDone(true,'')});
  const spec=JSON.parse(saved);assert.equal(spec.catalog[6].label,'Work project');assert.ok(spec.catalog[6].color);
  assert.equal(spec.version,2);
  assert.equal(spec.catalog[12].id,'expectations');
  assert.ok(spec.catalog[14].image);assert.deepEqual(spec.chosen,[13,14]);
  await click('#clear');await click('[data-tab=custom]');await click('#load');
  assert.equal(await ev(()=>OCFLightBox.takeRequest()),'restore');await receive('design',saved);
  assert.equal(await ev(()=>OCFLightBox.status().chosenCount),2);
  // A legacy personal item at index 12 is never the new built-in. Exercise
  // the host's actual chunked import, then re-import the upgraded snapshot.
  const legacy=JSON.parse(saved);
  legacy.version=1;legacy.catalog.splice(12,1);legacy.chosen=[13,6,12,11];
  // Real v1 exports predate the optional geometry and lettering fields.
  for(const item of legacy.catalog.slice(12)){delete item.shape;delete item.inscription;}
  await receive('design',JSON.stringify(legacy));
  const upgraded=await ev(()=>OCFVisual.design());
  assert.equal(upgraded.version,2);
  assert.deepEqual(upgraded.chosen,[14,6,13,11]);
  assert.equal(upgraded.catalog[6].label,'Work project');
  assert.equal(upgraded.catalog[6].customLabel,true);
  assert.equal(upgraded.catalog[12].id,'expectations');
  assert.equal(upgraded.catalog[13].glyph,'CK');
  assert.ok(upgraded.catalog[14].image);
  upgraded.catalog[12].label='My outcome';
  upgraded.catalog[12].customLabel=true;
  upgraded.catalog[12].color='#6d50e8';
  upgraded.chosen.unshift(12);
  await receive('design',JSON.stringify(upgraded));
  const roundTrip=await ev(()=>OCFVisual.design());
  assert.deepEqual(roundTrip.chosen,[12,14,6,13,11]);
  assert.deepEqual(roundTrip.catalog[12],upgraded.catalog[12]);
  assert.equal(roundTrip.catalog.length,15);
  // Combined migration/locale/playback witness: the old slot12 personal item
  // remains different from newly inserted built-in Expectations at index12.
  const combined=structuredClone(upgraded);
  combined.catalog[12].label='Expectations';
  combined.catalog[12].customLabel=false;
  const oldPersonal=combined.catalog[13];
  oldPersonal.label='Old keys';oldPersonal.shape='card';oldPersonal.inscription='Keep calm';
  oldPersonal.color='#4080c0';
  combined.catalog.push({...oldPersonal,color:'#d07050',label:'Old keys copy'});
  combined.chosen=[12,13,15];
  await page.goto(pathToFileURL(target).href);
  assert.equal(await ev(()=>OCFLightBox.init('box','fr')),true);
  await receive('design',JSON.stringify(combined));await settle();
  const translated=await ev(()=>OCFVisual.design());
  assert.deepEqual(translated.chosen,[12,13,15]);
  assert.equal(translated.catalog[12].id,'expectations');
  assert.deepEqual(translated.catalog[13],combined.catalog[13]);
  assert.deepEqual(translated.catalog[15],combined.catalog[15]);
  assert.equal(await ev(()=>document.querySelector('#gallery button:nth-child(13) .symbol-name').textContent),'Attentes');
  assert.deepEqual(await trayNames(),['Attentes','Old keys','Old keys copy']);
  await ev(()=>{OCFLightBox.duration(1200);OCFLightBox.motion(false);});
  for(const [ordinal,index,label] of [[1,12,'Attentes'],[2,13,'Old keys'],[3,15,'Old keys copy']]){
    await page.evaluate(ordinal=>{OCFLightBox.position(1200*(ordinal+.5)/5.5);OCFLightBox.play();},ordinal);
    await settle();
    assert.ok(await ev(()=>OCFLightBox.status().playing));
    assert.deepEqual(await ev(()=>{
      const chip=$('chosenSymbols').querySelector('[aria-current=true]');
      return [Number(chip.querySelector('.symbol-order').textContent),Number(chip.dataset.index),chip.querySelector('.symbol-name').textContent];
    }),[ordinal,index,label]);
    await ev(()=>OCFLightBox.pause());
    assert.equal(await ev(()=>OCFLightBox.status().playing),false);
  }
  assert.deepEqual(await ev(()=>OCFVisual.design().chosen),[12,13,15]);
  console.log('PASS slot12→13 migration, built-in Expectations localized independently, personal label/inscription/tints preserved, numbered entering chips follow real timed placement');
  await page.setViewportSize({width:844,height:390});await settle();
  assert.equal(await ev(()=>document.body.scrollWidth<=innerWidth),true);
  await ev(()=>OCFLightBox.presentationFullscreen(true));await settle();
  assert.equal(await ev(()=>getComputedStyle(document.querySelector('aside')).display),'none');
  assert.equal(await ev(()=>getComputedStyle($('chosenSymbols')).display),'none');
  assert.equal(await ev(()=>document.querySelector('#stage').getBoundingClientRect().width),844);
  await ev(()=>OCFLightBox.presentationFullscreen(false));await settle();
  assert.equal(await ev(()=>gl.getError()),0);
  assert.deepEqual(remote,[]);assert.deepEqual(errors,[]);
  // Each locale gets a new immutable native page; no personal label is translated.
  const copy={
    en:['Blue','Bogeyman','Finishes','Saved privately on this device.','Expectations'],
    es:['Azul','Monstruo del miedo','Acabados','Guardado de forma privada en este dispositivo.','Expectativas'],
    pt:['Azul','Bicho-papão','Acabamentos','Salvo de forma privada neste dispositivo.','Expectativas'],
    fr:['Bleu','Croquemitaine','Finitions','Enregistré en privé sur cet appareil.','Attentes'],
    zh:['蓝色','恐惧怪兽','饰面','已私密保存在此设备上。','期待']
  };
  const objectCopy={
    en:['Card','Plans'],es:['Tarjeta','Planes'],pt:['Cartão','Planos'],
    fr:['Carte','Projets'],zh:['卡片','计划']
  };
  for(const [locale,expected] of Object.entries(copy)){
    await page.goto(pathToFileURL(target).href);
    assert.equal(await page.evaluate(locale=>OCFLightBox.init('trip',locale),locale),true);
    await settle();
    assert.equal(await ev(()=>document.querySelector('#tone').textContent),expected[0]);
    assert.equal(await ev(()=>Object.keys(localeCatalog.en).length),await page.evaluate(locale=>Object.keys(localeCatalog[locale]).length,locale));
    await page.evaluate(locale=>OCFLightBox.init('box',locale),locale);await settle();
    assert.equal(await ev(()=>document.querySelectorAll('#gallery button')[8].textContent),expected[1]);
    assert.equal(await ev(()=>document.querySelectorAll('#gallery button')[12].textContent),expected[4]);
    await page.setViewportSize({width:320,height:490});await settle();
    await checkNames('#gallery button',13);
    await ev(()=>{OCFLightBox.motion(true);$('gallery').children[8].click();$('gallery').children[12].click();});
    await settle();
    assert.deepEqual(await trayNames(),[expected[1],expected[4]]);
    assert.ok(await ev(()=>$('chosenSymbols').getAttribute('aria-label')===tr('chosen_symbols')&&
      [...$('chosenSymbols').children].every((button,i)=>button.getAttribute('aria-label')===
        tr('show_symbol')+' · '+(i+1)+' · '+itemLabel(chosen[i]))));
    await ev(()=>$('clear').click());
    assert.ok(await ev(()=>tr('tray_full').includes('13')));
    assert.equal(await ev(()=>document.querySelector('[data-tab=materials]').textContent),expected[2]);
    await ev(()=>OCFLightBox.operationDone(true,'private_saved'));
    assert.equal(await ev(()=>document.querySelector('#toast').textContent),expected[3]);
    const design=await ev(()=>OCFVisual.design());
    design.catalog[8].label='Bogeyman';design.catalog[8].customLabel=true;
    await page.evaluate(d=>OCFVisual.importDesign(d),design);await settle();
    assert.equal(await ev(()=>document.querySelectorAll('#gallery button')[8].textContent),'Bogeyman');
    assert.equal(await ev(()=>OCFVisual.design().catalog[8].customLabel),true);
    // The editor must use the selected language, while personal text stays
    // literal during editing, duplication and a full Android bridge round trip.
    const [card,plans]=objectCopy[locale];
    assert.ok(await ev(()=>$('textObject').textContent.includes(tr('text_object'))));
    await ev(()=>{$('textObject').click();});await settle();
    assert.equal(await ev(()=>$('custom').hidden),false);
    assert.equal(await ev(()=>$('inscription').maxLength),32);
    assert.ok(await ev(()=>document.querySelectorAll('#shapes [data-shape]').length>=10));
    await checkNames('#shapes button',await ev(()=>guide.objects.shapes.length));
    assert.equal(await ev(()=>document.querySelector('#shapes [data-shape="card"]').textContent.trim()),card);
    assert.equal(await ev(()=>document.querySelector('#suggestions button').textContent.trim()),plans);
    await ev(()=>document.querySelector('#suggestions button').click());
    assert.equal(await ev(()=>$('inscription').value),plans);
    await ev(()=>document.querySelector('#shapes [data-shape="card"]').click());
    await page.fill('#inscription','Expectations & <tomorrow>');
    await page.fill('#label','Budget');
    await ev(()=>$('make').click());await settle();
    assert.equal(await ev(()=>$('symbols').hidden),false);
    assert.deepEqual(await ev(()=>OCFVisual.design().chosen),[13]);
    assert.equal(await ev(()=>OCFVisual.design().catalog[13].shape),'card');
    await ev(()=>{
      document.querySelector('[data-tab=custom]').click();
      $('object').value='13';$('object').dispatchEvent(new Event('change',{bubbles:true}));
    });
    assert.equal(await ev(()=>$('duplicate').hidden),false);
    await ev(()=>$('duplicate').click());
    assert.equal(await ev(()=>$('inscription').value),'Expectations & <tomorrow>');
    await page.fill('#inscription',plans);
    await page.fill('#label','Revised budget');
    await ev(()=>$('make').click());await settle();
    const payload=await ev(()=>{
      const length=OCFLightBox.snapshotDesign();
      const text=OCFLightBox.designChunk(0,length);
      OCFLightBox.clearSnapshot();return text;
    });
    await receive('design',payload);await settle();
    const after=await ev(()=>OCFVisual.design());
    assert.equal(after.version,2);
    assert.deepEqual(after.chosen,[13,14]);
    assert.deepEqual(after.catalog.slice(13).map(it=>[it.id,it.shape,it.label,it.inscription]),[
      ['personal','card','Budget','Expectations & <tomorrow>'],
      ['personal','card','Revised budget',plans]
    ]);
    assert.deepEqual(await trayNames(),['Budget','Revised budget']);
    await checkNames('#chosenSymbols button',2);
    // Repeated user labels are plain text. Identity follows the selected
    // catalog entry even for two visually identical, mixed-direction names.
    const duplicate='تجربة <b> WWWWWWWWWWWWWWWWWWWW';
    for(const personal of after.catalog.slice(13))personal.label=duplicate;
    await page.evaluate(d=>OCFVisual.importDesign(d),after);await settle();
    assert.deepEqual(await trayNames(),[duplicate,duplicate]);
    assert.equal(await ev(()=>document.querySelectorAll('.symbol-name b').length),0);
    await checkNames('#gallery button',15);
    await checkNames('#chosenSymbols button',2);
    await ev(()=>$('gallery').children[13].click());await settle();
    assert.deepEqual(await ev(()=>OCFVisual.design().chosen),[14]);
    assert.equal(await ev(()=>$('chosenSymbols').firstElementChild.dataset.index),'14');
    assert.equal(await ev(()=>document.body.scrollWidth<=innerWidth),true);
    assert.equal(await ev(()=>gl.getError()),0);
  }
  assert.deepEqual(remote,[]);assert.deepEqual(errors,[]);
  console.log('PASS locale en/es/pt/fr/zh stable IDs, authored colors and default symbols, UI labels and native messages, exact personalized label retained');
  console.log('PASS icon names, localized ordered tray, current-item reveal, narrow phone, rotation, literal duplicate labels and fullscreen');
  console.log('PASS localized object shapes and suggestions, text overlay, independent duplicate and Android bridge snapshot/restore in all five languages');
  console.log('PASS exact embedded browser: seven authored colors, 30/20 minutes, single host clock, 13 symbols, six finishes, local texture, picture and initials, rename/tint, v1 migration, v2 snapshot/restore, rotation, fullscreen and no requests');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
