#!/usr/bin/env python3
"""Optional. Capture scene thumbnails from a previously packed WebGL build."""
import base64
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
                                args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page = browser.new_page()
    page.goto(Path('OCF-Paths.html').resolve().as_uri()+'#film')
    for scene in ('surf','beach','forest','meadow','cave','passage','falls','aurora'):
        url = page.evaluate("""id=>{
            canvas.width=256; canvas.height=176;
            render({id,t:3.5,aspect:256/176,bob:0,sway:0,dist:id==='passage'?8.8:id==='cave'?4:0,
                yaw:id==='cave'?.16:0,pitch:0,tint:[.99,.6,.05],mix:0,rainbow:id==='passage'||id==='falls'});
            return canvas.toDataURL('image/jpeg',.86);
        }""",scene)
        Path(f'assets/{scene}.jpg').write_bytes(base64.b64decode(url.split(',')[1]))
    browser.close()
