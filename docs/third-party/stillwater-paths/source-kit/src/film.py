#!/usr/bin/env python3
"""Record full-motion WebGL frames and build a proof sheet with the same shaders."""
import base64
import os
from pathlib import Path
import subprocess
import sys
import time
from playwright.sync_api import sync_playwright

frames = Path('build/reel')
frames.mkdir(parents=True,exist_ok=True)
fps = 20
still = '--still' in sys.argv
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
                                args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page = browser.new_page()
    page.on('pageerror',lambda err: print(err,flush=True))
    page.goto(Path('OCF-Paths.html').resolve().as_uri()+'#film')
    page.add_script_tag(path=str(Path('src/titles.js').resolve()))
    page.evaluate("""Promise.all([document.fonts.load('14px DM'),document.fonts.load('bold 41px CG')])""")
    def capture(path, expression):
        result = page.evaluate(expression)
        path.write_bytes(base64.b64decode(result.split(',')[1]))
    capture(Path('OCF-Paths.jpg'), 'proof()')
    if still:
        browser.close()
        sys.exit()
    count = 4*fps*page.evaluate("shots.length")
    start = time.monotonic()
    for i in range(count):
        dest = frames/f'{i:04d}.jpg'
        if not dest.exists():
            capture(dest, f'reel({i/fps})')
        if i%20 == 0:
            print(i,count,round(time.monotonic()-start,1),flush=True)
    browser.close()
subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate',str(fps),'-i',str(frames/'%04d.jpg'),
                '-frames:v',str(count),'-c:v','libx264','-preset','medium','-pix_fmt','yuv420p',
                '-threads','4','-crf','17','-movflags','+faststart','OCF-Paths.mp4'],check=True)
