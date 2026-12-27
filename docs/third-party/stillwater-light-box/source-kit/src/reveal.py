#!/usr/bin/env python3
"""Render the ten-second Expectations demo from the live WebGL renderer."""
import base64
import os
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

dest=Path('build/reveal')
dest.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
        args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page=browser.new_page(offline=True)
    page.goto(Path('OCF-Light-and-Box.html').resolve().as_uri()+'#film')
    page.add_script_tag(path='src/reveal.js')
    page.evaluate("Promise.all([document.fonts.load('14px DM'),document.fonts.load('bold 44px CG')])")
    for i in range(240):
        frame=page.evaluate('t=>reveal(t)',i/24)
        (dest/f'{i:04d}.jpg').write_bytes(base64.b64decode(frame.split(',')[1]))
        if i%24==0:
            print(i,'of 240',flush=True)
    browser.close()
subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i',str(dest/'%04d.jpg'),
    '-frames:v','240','-c:v','libx264','-preset','medium','-pix_fmt','yuv420p',
    '-threads','4','-crf','16','-movflags','+faststart','OCF-Expectations.mp4'],check=True)
