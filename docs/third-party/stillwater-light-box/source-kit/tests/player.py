#!/usr/bin/env python3
"""Offline behavior tests for the exported player. Run from the project root."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
import json
import tempfile

def verify(page):
    ev=page.evaluate
    def click(query):
        page.locator(query).first.click()
    def render():
        ev('()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
        assert ev('gl.getError()')==0
    render()
    assert ev('document.fonts.check("12px DM") && document.fonts.check("32px CG")')
    assert ev('OCFVisual.status().seconds')==300
    for i,name in enumerate(['Blue','Red','Yellow','Rose','Green','Purple','White']):
        assert ev('n=>OCFVisual.focus(n,.35)',15+i)
        render()
        assert page.locator('#tone').inner_text()==name
    assert ev('!OCFVisual.focus(8)&&!OCFVisual.progress(NaN)&&!OCFVisual.duration(1)')
    click('#levels button')
    click('#pace')
    page.select_option('#length','1200')
    page.check('#repeat')
    page.check('#reduce')
    click('#apply')
    assert ev('OCFVisual.status().seconds===1200&&OCFVisual.status().reduced&&OCFVisual.status().loop')
    ev('OCFVisual.duration(15); OCFVisual.progress(.9999); OCFVisual.play()')
    page.wait_for_function('OCFVisual.status().progress < .5')
    click('#play')
    assert not ev('OCFVisual.status().playing')
    click('#next');render()
    assert ev('OCFVisual.status().level')==16
    click('#prev');render()
    assert ev('OCFVisual.status().level')==15
    print('OK · Seven colors, 20 min mode, looping, pause, step',flush=True)
    click('#coffer')
    render()
    assert ev('document.querySelectorAll("#gallery img").length===12 && [...document.querySelectorAll("#gallery img")].every(x=>x.complete&&x.naturalWidth)')
    for i in range(12):
        page.locator('#gallery button').nth(i).tap()
    assert ev('OCFVisual.design().chosen.length')==12
    click('#lid');render()
    assert ev('lid')==0
    click('#lid');render()
    assert ev('lid')==1
    click('#clear')
    click('#gallery button')
    click('#gallery button')
    assert ev('OCFVisual.design().chosen.length')==0
    click('[data-tab=materials]')
    for i in range(6):
        page.locator('#swatches button').nth(i).tap()
        render()
        assert ev('paint.title===guide.skins['+str(i)+'][0]')
    reference=page.locator('#gallery img').first.evaluate('(im)=>im.src.split(",")[1]')
    from base64 import b64decode
    image={'name':'tile.png','mimeType':'image/png','buffer':b64decode(reference)}
    page.set_input_files('#skinUpload',image)
    page.wait_for_function('paint.grain==="custom"')
    render()
    print('OK · 12 touch selections, lid, empty, removal, 6 finishes and texture upload',flush=True)
    click('[data-tab=custom]')
    page.fill('#label','Car keys')
    page.fill('#glyph','CK')
    click('#make')
    render()
    assert ev('OCFVisual.design().catalog[12].glyph==="CK"')
    click('[data-tab=custom]')
    page.fill('#label','My picture')
    page.set_input_files('#picture',image)
    page.wait_for_function('!document.getElementById("sample").hidden')
    click('#make')
    render()
    click('[data-tab=custom]')
    page.select_option('#object','6')
    page.fill('#label','Work project')
    page.check('#recolor')
    click('#make')
    render()
    click('[data-tab=custom]')
    with tempfile.TemporaryDirectory() as td:
        with page.expect_download() as d:
            click('#save')
        f=Path(td)/'design.json'
        d.value.save_as(str(f))
        spec=json.loads(f.read_text())
        assert spec['catalog'][6]['label']=='Work project' and spec['catalog'][6]['color']
        assert spec['chosen']==[12,13] and spec['catalog'][13]['image']
        click('#clear')
        page.set_input_files('#loadFile',f)
        page.wait_for_function('OCFVisual.design().chosen.length===2')
        render()
    assert ev('OCFVisual.design().catalog[13].image.length>80')
    assert ev('async()=>{try{await OCFVisual.importDesign({version:0});return false}catch{return true}}')
    assert ev('OCFVisual.design().catalog.length===14 && OCFVisual.design().chosen.length===2')
    print('OK · Custom label, tint, glyph, picture, file export and reimport, invalid input rejection',flush=True)
    assert ev('!OCFVisual.box(["bogus"]) && !OCFVisual.box(["work","work"])')
    ev('OCFVisual.motion(false);OCFVisual.box(["thought","pain","fear"],0)')
    for i in range(11):
        ev('u=>OCFVisual.progress(u)',i/10)
        render()
    assert ev('lid===0')
    ev('OCFVisual.position(45)');render()
    assert ev('OCFVisual.status().progress===.5')
    page.set_viewport_size({'width':844,'height':390})
    render()
    assert ev('document.body.scrollWidth<=innerWidth')
    page.locator('#home').click()
    click('#wide')
    page.wait_for_function('document.body.classList.contains("immersed")')
    render()
    page.touchscreen.tap(110,200)
    page.wait_for_function('!document.body.classList.contains("immersed") && !document.fullscreenElement')
    click('#play')
    ev('Object.defineProperty(document,"hidden",{value:true,configurable:true});document.dispatchEvent(new Event("visibilitychange"))')
    assert not ev('OCFVisual.status().playing')
    print('OK · Guided controls, 11 animated box states, resize, full screen, tap to exit, stop on hide',flush=True)

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        context=browser.new_context(viewport={'width':412,'height':915},has_touch=True,is_mobile=True,offline=True)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.on('request',lambda r:errors.append('Remote request') if r.url.startswith('http') else None)
        page.goto(Path('OCF-Light-and-Box.html').resolve().as_uri())
        verify(page)
        assert not errors,errors
        browser.close()
