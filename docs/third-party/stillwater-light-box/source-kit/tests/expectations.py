#!/usr/bin/env python3
"""Check the live 13-slot tray, the lighting and v1 to v2 design migration."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
        args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page=browser.new_page(offline=True,has_touch=True,is_mobile=True,viewport={'width':412,'height':915})
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
    page.goto(Path('OCF-Light-and-Box.html').resolve().as_uri()+'#expectations')
    page.wait_for_function("document.querySelector('#gallery button:last-child img').naturalWidth>0")
    ev=page.evaluate
    assert ev("OCFVisual.status().mode==='box' && OCFVisual.design().chosen[0]===12")
    assert ev("sequence(.38).caption==='Expectations' && miniatures.expectations.parts.length===8")
    assert ev("tokenParts(catalog[12],[0,0,0],identity,1).map(x=>x.kind).includes(11)")
    ev("""async()=>{
      const v=OCFVisual;
      const check=(ok,msg)=>{if(!ok)throw new Error(msg);};
      const tick=()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)));
      const d=v.design(),ids=d.catalog.map(x=>x.id);
      check(d.version===2&&ids.length===13&&ids.at(-1)==='expectations','catalog');
      check(v.box(ids,13.36/15.5),'all symbols');
      await tick();
      check($('boxCaption').textContent==='Expectations','guided caption');
      v.progress(.904);
      await tick();
      check(gl.getError()===0&&$('count').textContent==='13 / 13','tray');
      check(!gl.isEnabled(gl.CULL_FACE)&&!gl.isEnabled(gl.BLEND)&&gl.getParameter(gl.DEPTH_WRITEMASK),'leaked blending');
      const v1=structuredClone(d);
      v1.version=1;v1.catalog.pop();v1.chosen=[];
      await v.importDesign(v1);
      check(v.design().catalog.length===13,'no personal items');
      v1.catalog[6].label='Tuesday';
      await tick();const image=document.querySelector('#gallery img').src;
      for(let i=0;i<12;i++){
        const personal={id:'personal',label:'Medallion '+i,glyph:String(i),color:'#12fca1'};
        if(i===0)personal.image=image;
        v1.catalog.push(personal);
      }
      v1.chosen=[12,23,6,0,2,1,9,5,3,4,7,8];
      await v.importDesign(v1);
      await tick();
      const m=v.design();
      check(m.version===2&&m.catalog.length===25,'full catalog');
      check(m.catalog[13].image&&m.catalog[13].glyph==='0'&&m.catalog[24].glyph==='11','personal data');
      check(m.catalog[6].label==='Tuesday'&&m.catalog[12].label==='Expectations','labels');
      check(m.chosen.join(',')==='13,24,6,0,2,1,9,5,3,4,7,8','index migration');
      check(v1.catalog.length===24&&v1.chosen[0]===12,'input mutated');
      m.catalog[12].label='My result';m.catalog[12].color='#71bcc4';m.chosen.push(12);
      await v.importDesign(m);await tick();
      const again=v.design();
      check(again.catalog[12].label==='My result'&&again.catalog[12].color==='#71bcc4','customization');
      check(again.chosen.join(',')===m.chosen.join(','),'double migration');
      check(!place(catalog[11])&&chosen.length===13,'overfull tray');
      const before=JSON.stringify(v.design());
      for(const mutate of [x=>x.version=3,x=>x.version=1,x=>x.catalog[12].id='personal',
          x=>x.chosen.push(11),x=>x.catalog.pop(),x=>x.chosen=[12,12]]){
        const bad=structuredClone(again);mutate(bad);
        let rejected=false;
        try{await v.importDesign(bad);}catch{rejected=true;}
        check(rejected&&JSON.stringify(v.design())===before,'invalid file changed active design');
      }
      objects(12);removeSymbol();
      check(catalog[12].label==='Expectations'&&catalog.length===25,'reset must not delete');
      check(gl.getError()===0,'graphics');
    }""")
    assert not errors,errors
    print('PASS Expectations, full tray and catalog, v1 migration, personal picture, v2 round trip, rejection and reset')
    browser.close()
