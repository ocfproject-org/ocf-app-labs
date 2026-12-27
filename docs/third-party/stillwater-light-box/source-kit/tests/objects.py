#!/usr/bin/env python3
"""Exercise the form registry, printed faces and persistence in mobile Chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
        args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    p=browser.new_page(viewport={'width':412,'height':915},is_mobile=True,has_touch=True,offline=True)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
    p.goto(Path('OCF-Light-and-Box.html').resolve().as_uri()+'#expectations')
    p.wait_for_function("document.querySelector('#shapes img')?.naturalWidth>0")
    p.tap('#textObject')
    p.fill('#inscription','Friday deadline')
    assert p.evaluate("""()=>{
      const field=$('inscription').getBoundingClientRect(),button=$('make').getBoundingClientRect();
      return editingObject&&currentShape==='card'&&field.bottom<=button.top&&field.top>=0;
    }""")
    p.tap('#make')
    p.tap('[data-tab=custom]')
    p.select_option('#object','13')
    p.tap('#duplicate')
    p.fill('#label','Travel')
    p.tap('#useLabel')
    p.tap('#make')
    p.evaluate(r"""async()=>{
      const check=(ok,msg)=>{if(!ok)throw Error(msg);};
      const wait=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      const v=OCFVisual,base=v.design(),a=base.catalog[13],b=base.catalog[14];
      check(a.label==='Friday deadline'&&a.inscription===a.label,'fallback label');
      check(b.inscription==='Travel'&&b.label==='Travel'&&b.shape===a.shape,'duplicate');
      check(base.chosen.join(',')==='12,13,14','selected order');
      const pictures=new Set();
      for(const {id} of v.templates()){
        const item={id:'personal',shape:id,glyph:'',inscription:'My words'};
        const model=modelFor(item);
        check(model.parts.every(p=>p.vertices.every(Number.isFinite)),'finite vertices');
        chamber({solo:item});pictures.add(canvas.toDataURL());
        check(gl.getError()===0,'WebGL '+id);
      }
      check(pictures.size===forms.size&&pictures.size>=10,'different shapes');
      check(objectSurface(a).toDataURL()!==objectSurface(b).toDataURL(),'different inscriptions');
      const altered=structuredClone(base);
      altered.catalog[14].shape='future_type-2';
      altered.catalog[14].inscription='😌 期待 <test> café';
      altered.catalog[13].image=$('gallery').firstChild.firstChild.src;
      await v.importDesign(altered);await wait();
      const out=v.design();
      check(out.catalog[14].shape==='future_type-2'&&modelFor(catalog[14])===objectMeshes.get('card'),'future fallback');
      check(out.catalog[14].inscription===altered.catalog[14].inscription&&!document.querySelector('test'),'literal Unicode');
      check(catalog[13].picture&&out.catalog[13].inscription===a.inscription,'picture with words');
      const before=JSON.stringify(out);
      for(const mutate of [s=>s.catalog[0].shape='card',s=>s.catalog[13].shape='../card',s=>s.catalog[14].inscription='X'.repeat(33),
          s=>s.catalog[14].inscription='tab\t',s=>s.catalog[14].inscription=1,s=>s.catalog[14].shape=null,
          s=>{s.version=1;s.catalog.splice(12,1);s.chosen=[];}]){
        const invalid=structuredClone(out);mutate(invalid);
        let rejected=false;
        try{await v.importDesign(invalid);}catch{rejected=true;}
        check(rejected&&before===JSON.stringify(v.design()),'invalid file acceptance');
      }
      for(let i=0;i<30;i++)stampFor({...a,inscription:'Sample '+i});
      check(prints.size<=20,'texture cache limit');
      const full=structuredClone(base);
      for(const {id} of v.templates().slice(0,10))full.catalog.push({...a,shape:id,inscription:'abcdefgh'.repeat(4)});
      full.chosen=Array.from({length:13},(_,i)=>i+12);
      await v.importDesign(full);await wait();
      check(v.design().catalog.length===25&&gl.getError()===0,'full tray');
      selectPanel('custom');objects(16);$('prompts').open=true;
      for(const [i,button] of [...$('suggestions').children].entries()){
        button.click();
        const word=guide.objects.suggestions[i];
        check(draft().shape===word[0]&&draft().inscription===word[1],'suggestion '+i);
      }
      check(document.body.scrollWidth<=innerWidth,'overflow');
    }""")
    assert not errors,errors
    print('PASS printed faces, text editing, selection, duplicate, all suggestions, future ID, pictures, Unicode, malformed files, cache and full tray')
    browser.close()
