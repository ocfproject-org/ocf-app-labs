#!/usr/bin/env python3
"""Enter full screen, exit and then rotate an emulated touch viewport."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
    page=browser.new_page(viewport={'width':412,'height':915},has_touch=True,is_mobile=True,offline=True)
    page.goto(Path('OCF-Light-and-Box.html').resolve().as_uri())
    page.locator('#wide').tap()
    page.wait_for_function('document.fullscreenElement && document.body.classList.contains("immersed")')
    page.touchscreen.tap(200,345)
    page.wait_for_function('!document.fullscreenElement && !document.body.classList.contains("immersed")')
    # Change the virtual device display without changing the desktop window
    # manager, whose full screen state is independent in headless Chromium.
    device=page.context.new_cdp_session(page)
    for width,height in [(915,412),(412,915)]:
        device.send('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,mobile=True,deviceScaleFactor=1))
        page.wait_for_function('w=>innerWidth===w&&document.getElementById("scene").clientWidth===w',arg=width)
        assert page.evaluate('document.body.scrollWidth<=innerWidth && gl.getError()===0')
    print('OK · Full screen exit and rotation in both directions')
    browser.close()
