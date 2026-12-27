#!/usr/bin/env python3
"""Render a reference sheet using the interactive 3D renderer."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
import os
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    p=b.new_page()
    p.goto(Path('OCF-Light-and-Box.html').resolve().as_uri()+'#film')
    p.add_script_tag(path='src/objects-sheet.js')
    output=p.evaluate('catalogue()')
    Path('OCF-Expectations.jpg').write_bytes(base64.b64decode(output.split(',')[1]))
    b.close()
