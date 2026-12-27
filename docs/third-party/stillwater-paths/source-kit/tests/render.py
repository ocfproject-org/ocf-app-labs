#!/usr/bin/env python3
"""Offline WebGL smoke and continuity checks for the self-contained Paths build.

Run from any directory with Python 3 and Playwright for Python. A Chromium
installation is required. Set CHROMIUM to its executable path to override
Playwright's bundled browser. No web server, downloads, or image tools are used.
"""
import os
from pathlib import Path
from urllib.parse import urldefrag

from playwright.sync_api import sync_playwright


DOCUMENT = (Path(__file__).resolve().parents[1] / "OCF-Paths.html").as_uri()
SCENES = ("surf", "beach", "forest", "meadow", "cave", "passage", "falls", "aurora")
SIZES = ((160, 96), (96, 160))

# Keep all pixel arrays inside the browser. Compare frames produced on the
# same GPU, avoiding brittle reference hashes tied to one graphics driver.
CHECK_SCENE = r"""
([id, width, height]) => {
  const tag = id + ' at ' + width + 'x' + height;
  const check = (ok, message) => {
    if (!ok) throw new Error(tag + ' ' + message);
  };
  canvas.width = width;
  canvas.height = height;
  const base = {
    id, aspect: width / height, t: 3.75, dist: 0,
    yaw: 0, pitch: 0, bob: 0, sway: 0,
    tint: [1, .045, .21], mix: 0, rainbow: false
  };
  let frames = 0;
  function frame(overrides = {}) {
    render({...base, ...overrides});
    const rgba = new Uint8Array(width * height * 4);
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
    const error = gl.getError();
    check(!gl.isContextLost() && error === gl.NO_ERROR,
          'WebGL error 0x' + error.toString(16) + ' on ' + JSON.stringify(overrides));
    frames++;
    return rgba;
  }
  // Mean absolute RGB difference on the [0, 255] channel scale.
  function difference(a, b) {
    let total = 0;
    for (let i = 0; i < a.length; i += 4) {
      total += Math.abs(a[i]-b[i]) + Math.abs(a[i+1]-b[i+1]) + Math.abs(a[i+2]-b[i+2]);
    }
    return total / (3 * width * height);
  }

  const first = frame();
  let sum = 0, squared = 0;
  for (let i = 0; i < first.length; i += 4) {
    const luma = .2126*first[i] + .7152*first[i+1] + .0722*first[i+2];
    sum += luma;
    squared += luma * luma;
  }
  const area = width * height;
  const contrast = Math.sqrt(squared/area - (sum/area)**2);
  check(contrast > 3, 'empty or flat image, luma std dev ' + contrast);

  const period = {forest: 192, meadow: 192, cave: 64, passage: 64}[id];
  const walking = Boolean(period) || id === 'beach';
  // Isolate travel on walking paths and time on stationary views.
  const movement = difference(first, frame(walking ? {dist: 8.25} : {t: 8.25}));
  check(movement > .15, 'motion did not change frame, RGB delta ' + movement);
  const tint = difference(first, frame({mix: .9}));
  check(tint > .08, 'tint did not affect frame, RGB delta ' + tint);
  const stats = {contrast, movement, tint};

  if (id === 'falls' || id === 'aurora') {
    const prism = frame({rainbow: true});
    stats.rainbow = difference(first, prism);
    check(stats.rainbow > .08, 'rainbow inactive, RGB delta ' + stats.rainbow);
  }
  if (period || id === 'beach') {
    // The beach streams fresh 21 m sections. It should cross a section
    // boundary smoothly, but its scenery is not expected to repeat.
    const boundary = period || 21;
    stats.seam = difference(frame({dist: boundary-.003}), frame({dist: boundary+.003}));
    check(stats.seam < 6, 'abrupt jump across travel boundary, RGB delta ' + stats.seam);
    if (period) {
      stats.wrap = difference(first, frame({dist: period * 10001}));
      check(stats.wrap < .05, 'full-cycle mismatch, RGB delta ' + stats.wrap);
    }
  }

  // Disturb the state before replaying the starting frame. For the streamed
  // beach this also evicts the initial sections and exercises regeneration.
  frame({dist: 761.25, t: 90, yaw: .44, pitch: -.23, sway: .025, bob: -.018});
  stats.repeat = difference(first, frame());
  check(stats.repeat < .05, 'returning to start changed image, RGB delta ' + stats.repeat);
  return {frames, stats};
}
"""


def main():
    executable = os.environ.get("CHROMIUM") or None
    blocked = set()
    failures = []

    def allow_local_file(route):
        url = urldefrag(route.request.url).url
        if url == DOCUMENT or url.startswith(("data:", "blob:")):
            route.continue_()
        else:
            blocked.add(url)
            route.abort()

    def block_socket(socket):
        blocked.add(socket.url)
        socket.close()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=executable,
            headless=True,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                  "--disable-background-networking"],
        )
        try:
            context = browser.new_context(offline=True, service_workers="block")
            context.route("**/*", allow_local_file)
            if hasattr(context, "route_web_socket"):
                context.route_web_socket("**/*", block_socket)
            page = context.new_page()
            page.on("pageerror", lambda exc: failures.append(str(exc)))
            page.on("websocket", lambda socket: blocked.add(socket.url))
            page.goto(DOCUMENT + "#film", wait_until="load")
            if failures:
                raise RuntimeError("Startup errors\n" + "\n".join(failures))
            page.wait_for_function(
                "typeof render === 'function' && typeof gl !== 'undefined' && !!gl",
                timeout=10000,
            )
            frames = 0
            for width, height in SIZES:
                for scene in SCENES:
                    result = page.evaluate(CHECK_SCENE, [scene, width, height])
                    frames += result["frames"]
                    summary = " ".join(
                        f"{key}={value:.3f}" for key, value in result["stats"].items()
                    )
                    print(f"{scene:8} {width}x{height}  {summary}", flush=True)
            context.close()
        finally:
            browser.close()

    if failures:
        raise RuntimeError("Unhandled page errors\n" + "\n".join(failures))
    if blocked:
        raise RuntimeError("Unexpected requests\n" + "\n".join(sorted(blocked)))
    print(f"PASS  {len(SCENES)} scenes  {frames} frames  no external requests or GL errors")


if __name__ == "__main__":
    main()
