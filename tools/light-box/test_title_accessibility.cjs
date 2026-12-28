// SPDX-License-Identifier: Apache-2.0
// Validate actual Android header-localized viewer streams before and after renderer init.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');
const boxes = {en:'Energy Conversion Box · 3D',es:'Caja de conversión de energía · 3D',pt:'Caixa de conversão de energia · 3D',fr:'Boîte de conversion d’énergie · 3D',zh:'能量转换盒 · 3D'};
const models = {en:'Detailed 3D',es:'3D detallado',pt:'3D detalhado',fr:'3D détaillée',zh:'精细 3D'};
const bars = {en:'Learn Energy Bar Tool',es:'Aprende la barra de energía',pt:'Aprenda a barra de energia',fr:'Apprendre la barre d’énergie',zh:'学习能量棒工具'};
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
 try {
  const context=await browser.newContext({offline:true,viewport:{width:412,height:915},isMobile:true,hasTouch:true});
  for(const [locale,box] of Object.entries(boxes)) {
    for(const [mode,title] of [['box',box],['trip','Focus 15 → 21'],['model',models[locale]],['bar',bars[locale]]]){
      const page=await context.newPage(),remote=[],errors=[];
      page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
      page.on('pageerror',e=>errors.push(String(e)));
      const session=await context.newCDPSession(page);
      await session.send('Accessibility.enable');
      await page.goto(pathToFileURL(path.resolve(process.argv[2],mode+'-'+locale+'.html')).href);
      const root=async()=> (await session.send('Accessibility.getFullAXTree')).nodes.find(n=>n.role?.value==='RootWebArea')?.name?.value;
      assert.equal(await page.title(),title);
      assert.equal(await root(),title);
      if(mode==='box'||mode==='trip'){
        assert.equal(await page.evaluate(()=>document.documentElement.lang),locale==='zh'?'zh-Hans':locale);
        assert.equal(await page.evaluate(([m,l])=>OCFLightBox.init(m,l),[mode,locale]),true);
        await page.waitForFunction(()=>OCFLightBox.status().ready);
        assert.equal(await page.evaluate(()=>gl.getError()),0);
        assert.equal(await page.evaluate(()=>OCFLightBox.position(5)),true);
      } else {
        await page.waitForFunction(()=>window.OCF&&OCF.status().ready);
        // Same existing onPageFinished localization and branding visibility.
        await page.evaluate(([m,l])=>{
          const brand=document.querySelector('header .brand');
          if(brand)brand.style.setProperty('display','none','important');
          OCF.locale(l==='zh'?'en':l); // Original viewer locale fallback.
          if(m==='bar')OCF.energyBarMode();
        },[mode,locale]);
        assert.equal(await page.evaluate(()=>OCF.status().ready),true);
        assert.equal(await page.evaluate(()=>document.querySelector('header .brand')?.getBoundingClientRect().width||0),0);
      }
      assert.equal(await root(),title);
      assert.equal(await page.title(),title);
      assert.deepEqual(remote,[]);
      assert.deepEqual(errors,[]);
      console.log('OFFLINE_TITLE_AX_PASS',mode,locale,JSON.stringify(await root()));
      await page.close();
    }
  }
 } finally {await browser.close();}
})().catch(e=>{ console.error(e);process.exit(1);});
