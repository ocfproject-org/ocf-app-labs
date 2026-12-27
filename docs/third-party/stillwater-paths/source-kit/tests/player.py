#!/usr/bin/env python3
"""Touch UI, saved maps, transport and host integration using a local file."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

URI = (Path(__file__).resolve().parents[1]/'OCF-Paths.html').as_uri()
STEPS = ['part.body-comfort','part.preparation','part.relaxation',
         'part.resonant-tuning','part.energy-ball','part.focus-ten']


def test(page):
    page.goto(URI)
    js = page.evaluate
    def tap(selector):
        page.locator(selector).tap()
    def state():
        return js('OCFPaths.state()')
    def choose(key):
        page.locator('#cue').select_option(key)
    def check_layout():
        assert js("""() => ['cue','play','length','edit','full','seek'].every(id=>{
          const r=document.getElementById(id).getBoundingClientRect();
          return r.width>15 && r.x>=0 && r.right<=innerWidth+1 && r.y>=0 && r.bottom<=innerHeight+1;
        })""")
    js('OCFPaths.pause()')
    assert state()['view']['id']=='surf'
    assert js("document.querySelectorAll('#cue option').length") == 58
    check_layout()
    tap('#edit')
    tap('[data-page=pace]')
    page.select_option('#resolution','eco')
    tap('[data-time="1800"]')
    assert js('OCFPaths.getMap().duration')==1800
    tap('[data-time="1200"]')
    tap('[data-page=view]')
    tap('#tiles [data-id=beach]')
    tap('#stand')
    assert state()['view']['speed']==0 and state()['view']['flow']==1
    tap('#walk')
    tap('#applyPrep')
    tap('#done')
    choose('prep')
    for phase,key in zip([0,.1,.25,.55,.75,.9],STEPS):
        js('t=>OCFPaths.seek(t)',1200*phase)
        assert state()['slot']==key and state()['view']['id']=='beach'
    # Exercise a real advance across the timer loop and preserve position.
    js('()=>{OCFPaths.seek(1199.99);OCFPaths.play()}')
    page.wait_for_function('OCFPaths.state().elapsed < 100')
    js('OCFPaths.pause()')
    now=state()
    assert now['meters']>=900 and now['wind']>=1200 and now['slot']==STEPS[0]
    print('PASS continuous prep, six boundaries, timer loop, separate water speed',flush=True)
    tap('#loop')
    js('()=>{OCFPaths.seek(1199.99);OCFPaths.play()}')
    page.wait_for_function('!OCFPaths.state().running')
    assert state()['elapsed']==1200
    tap('#loop')
    choose('focus.18')
    assert state()['light']=='rose'
    tap('#edit')
    tap('#tiles [data-id=falls]')
    tap('#rainbow')
    assert state()['light']=='rainbow'
    tap('[data-shade=gold]')
    assert state()['light']=='gold'
    page.fill('#hex','#Ab121A')
    page.locator('#hex').blur()
    assert state()['view']['hex']=='#ab121a'
    tap('[data-page=map]')
    with page.expect_download() as download:
        tap('#save')
    contents=download.value.path().read_bytes()
    original=json.loads(contents)
    assert original==js('OCFPaths.getMap()')
    page.reload()
    js('OCFPaths.pause()')
    assert js('OCFPaths.getMap()')==original and state()['light']=='custom'
    tap('#edit')
    tap('#natural')
    tap('[data-page=map]')
    def import_file(buf):
        page.set_input_files('#file',{'name':'example.json','mimeType':'application/json','buffer':buf})
    import_file(contents)
    page.wait_for_function("document.querySelector('#feedback').textContent==='Map imported.'")
    assert js('OCFPaths.getMap()')==original
    bad=json.loads(contents)
    bad['views']['focus.18']['id']='no-such-scene'
    import_file(json.dumps(bad).encode())
    page.wait_for_function("document.querySelector('#feedback').textContent.startsWith('Could not')")
    assert js('OCFPaths.getMap()')==original
    print('PASS non-loop stop, rainbow, palette, custom color, reload, export, import and invalid file rejection',flush=True)
    tap('[data-page=pace]')
    tap('#reduced')
    tap('#done')
    js('OCFPaths.sync("part.body-comfort",2,true)')
    page.wait_for_function('OCFPaths.state().elapsed>2.1')
    assert state()['meters']==0 and state()['wind']==0
    js('OCFPaths.setMap(OCFPaths.getMap())')
    js('()=>{const a=OCFPaths,m=a.getMap();m.reduced=false;a.setMap(m);a.pause()}')
    for i,k in enumerate(STEPS):
        js('([k,t])=>OCFPaths.sync(k,t,false)',[k,i*101])
        v=state()
        assert v['meters']==i*101*.75 and v['wind']==i*101 and v['slot']==k
    js("OCFPaths.sync('part.preparation',20,false)")
    assert state()['meters']==15
    # Compare every route swatch against the factory palette without overwriting a saved map.
    result=js("""()=>{const v=OCFPaths,before=v.getMap(),fresh=v.getMap();
      fresh.views={};v.setMap(fresh);v.choose('journey');
      const tones=Array.from({length:7},(_,i)=>{v.seek((i+.2)*fresh.duration/7);return v.state().light});
      const all=Array.from({length:49},(_,i)=>{v.sync(i+1,4,false);return v.state().slot});
      v.setMap(before);v.pause();return [tones,all]}""")
    assert result[0]==['blue','red','yellow','rose','green','violet','white']
    assert result[1]==[f'focus.{i}' for i in range(1,50)]
    print('PASS reduced motion, absolute host clock, seeking, color route and all 49 numbered slots',flush=True)
    choose('free')
    page.set_viewport_size({'width':844,'height':390})
    check_layout()
    page.mouse.move(240,147)
    page.mouse.down()
    page.mouse.move(365,145,steps=3)
    page.mouse.up()
    assert state()['yaw']<0
    tap('#hide')
    assert page.is_hidden('#ui')
    page.touchscreen.tap(340,150)
    assert page.is_visible('#ui')
    tap('#full')
    page.wait_for_function("document.querySelector('#ui').hidden")
    assert js("!!document.fullscreenElement")
    js("document.exitFullscreen()")
    page.wait_for_function("!document.querySelector('#ui').hidden")
    page.set_viewport_size({'width':360,'height':744})
    check_layout()
    assert js('gl.getError()')==0
    print('PASS mobile layout, drag, tap, full screen, orientation and WebGL state',flush=True)


if __name__=='__main__':
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
                                 args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        page=browser.new_page(viewport={'width':412,'height':915},has_touch=True,
                              is_mobile=True,offline=True,reduced_motion='no-preference')
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.on('request',lambda req:errors.append(req.url) if req.url.startswith('http') else None)
        try:
            test(page)
            assert not errors,errors
        finally:
            browser.close()
