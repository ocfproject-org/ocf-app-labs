#!/usr/bin/env python3
"""Render one of the short demos in a headless local browser using the actual player."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
import os
import subprocess
import sys
import time

mode = sys.argv[1]
assert mode in ('light','box')
clip = 'OCF-Focus-15-21' if mode=='light' else 'OCF-Conversion-Box'
fps = 24
total = (28 if mode=='light' else 30) * fps
out = Path('build') / mode
out.mkdir(parents=True, exist_ok=True)
executable = os.getenv('CHROMIUM')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=executable, args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page = browser.new_page()
    page.on('pageerror',lambda err:print(err,flush=True))
    page.goto(Path('OCF-Light-and-Box.html').resolve().as_uri()+'#film')
    page.add_script_tag(path=str(Path('src/titles.js').resolve()))
    page.evaluate('document.fonts.ready')
    start=time.monotonic()
    for i in range(total):
        frame=out / f'{i:04d}.jpg'
        if not frame.exists():
            url=page.evaluate('args=>filmFrame(...args)',[mode,i/total])
            frame.write_bytes(base64.b64decode(url.split(',')[1]))
        if i%48==0:
            print(i,'of',total,'elapsed',round(time.monotonic()-start,1),flush=True)
    browser.close()
subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate',str(fps),'-i',str(out/'%04d.jpg'),
    '-frames:v',str(total),'-c:v','libx264','-preset','medium','-pix_fmt','yuv420p',
    '-threads','4','-crf','16','-movflags','+faststart',clip+'.mp4'],check=True)
