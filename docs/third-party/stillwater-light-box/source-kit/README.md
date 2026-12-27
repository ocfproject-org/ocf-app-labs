# Stillwater • Light and Box

Open **OCF-Light-and-Box.html** in a browser with WebGL 2. The page works offline. All 3D assets it needs, scalar fields, code and fonts are embedded. The player is silent so an OCF session can supply audio separately. No sign-in, tracking, internet access, sensor or microphone is needed.

## Through the colors

Press Play. Select a numbered light to begin at any point. The duration button or top settings control changes the length of the selected scene. The flight starts at five minutes and the box at 90 seconds. Both offer a 28-second quick look, presets including 20 and 30 minutes, and custom durations from 15 seconds to 60 minutes. Loop restarts a scene. Reduced motion holds the star field in place, removes travel through the ribbons, and simplifies the box movements.

Tap the expansion icon for an unobstructed view. Tap the scene to leave it. Browsers that lack native full screen can still hide the player controls. Drag to change where you are looking. Double tap to center the camera. Selecting the other practice stops the current one. The page pauses the local player when hidden.

The [transcribed meditation in the Monroe Institute Archives collection](https://archive.org/stream/miranon-focus-levels-erickson/Focus%20Levels-%20Seven%20Resonant%20Colors%20Described%20by%20Miranon_djvu.txt) describes traveling through successive colors from 15 into white at 21. Search within the text for “move through the colors”. [The Monroe Institute's Wave VI description](https://www.monroeinstitute.org/products/gateway-experience-wave-vi-odyssey) describes Focus 21 as a bridge. The colors below follow the transcribed exercise. Different recordings may follow other routes.

| Focus | Color | Preview starts | Five-minute practice starts |
|---|---|---|---|
| 15 | Blue | 0:00 | 0:00 |
| 16 | Red | 0:04 | 0:43 |
| 17 | Yellow | 0:08 | 1:26 |
| 18 | Rose | 0:12 | 2:09 |
| 19 | Green | 0:16 | 2:51 |
| 20 | Purple | 0:20 | 3:34 |
| 21 | White | 0:24 | 4:17 |

The clouds, perspective, light ribbons, speed, original short prompts and approximate chapter lengths are design choices. These times refer to this visual practice only. Five-minute times round to the nearest second. There is no tape audio. A visual step at 20 makes no change to audio, DSP or the Focus bed.

## Energy Conversion Box

- **Symbols**. Tap any miniature to place it. Tap it again to take it out. You can place 12 at once. Drag to orbit, pinch or use a mouse wheel to zoom, and use the circular arrow to return home. Close and open the lid whenever you wish. Empty clears your selections.
- **Finishes**. Start with Celestial, Walnut, Moonstone, Jade, Obsidian or Rosewood. Change shell, metal and lining colors. Try mineral, wood or marble grain. A local JPEG, PNG or WebP can replace the surface. Images tile over the shell and inset panels. Opaque textures cover the underlying shell color.
- **Personalize**. Select any built-in symbol to rename or tint it. For example, turn Job into “Monday presentation” and give it a new color. Choose New medallion to add short initials, a glyph or an image. A picture takes priority over a mark. Square pictures work best. The collection can hold 12 extra medallions. Reset restores a standard item. Remove deletes a custom one.
- **Play**. The lid opens and your chosen symbols settle in order. The lid closes and the exercise rests. With no selection, Play demonstrates Thoughts, Distractions, Money and Stress. Manual taps interrupt guided playback.
- **Save design**. Export a JSON file containing finishes, symbols, local pictures and current selections. Load design replaces the active collection. Save first if you want to keep the current one. Keep exported designs private. The viewer keeps no automatic history. The design disappears on reload unless you save it. Local input images are limited to 12 MB each and re-encoded for use in the viewer.

## Files for editing

| File | Purpose |
|---|---|
| models/flight.blend | Editable 24 fps animation. Render 0 through 671 for 28 seconds. Frame 672 is the endpoint. |
| models/flight.glb | Use the Ascent camera and play Flight. Seven ribbon sculptures, dust and light on a dark background. Blended transparency and emissive materials are important. |
| models/box.blend | Camera, lighting, hinged lid and editable surface mapping. Scrub to frame 100 to view the open chest. See the Start here text in Blender. |
| models/box.glb | Closed lid with separate Body_ and Lid_ nodes. The player animates the hinge. |
| models/tokens.blend and models/tokens.glb | All 12 sculptures laid out for review. |
| models/symbols | Twelve independent glTF binaries, centered horizontally with the base at Y = 0. |
| src/cues.json | Color route, short prompts, named finishes and stable symbol IDs. |
| src/cosmos.js | Procedural player flight with depth layers, a moving star field and a brightening destination. |
| src/chest.js | Model loader, skin shaders, medallion, shadow pass, camera, hinge and placement. |
| src/player.js | Timer, controls, personalization, offline import and export, and host interface. |
| Supervisor.md | Full Labs handoff, tests to perform and host examples. |

The Blender and GLB flight is an editable geometric interpretation. The HTML and flight MP4 show the procedural version. The box film demonstrates a short sequence with six symbols and changes finish at the end. The final player also adds a small latch glow and keeps an applied texture attached as the lid turns.

## Build and tests

The ready-to-use HTML does not require a build. To reproduce it from these files, run from this directory. The model checks need NumPy. Browser tests need Python Playwright with Chromium and WebGL 2 enabled. Use a Playwright-managed Chromium or set CHROMIUM to an installed browser executable. Blender 4.3.2, Python 3.12 and FFmpeg 7.1 were used in development.

```bash
python3 src/pack.py
python3 tests/models.py
python3 tests/player.py
python3 tests/rotation.py
```

Optional geometry and visual rebuilds use the following commands. Run them in a fresh copy to keep your original models. The film renderer caches frames under build/light and build/box. Use an empty build directory to regenerate every frame after a change. FFmpeg needs the libx264 encoder.

```bash
blender -b -t 3 --python-exit-code 1 -P src/box.py
blender -b -t 3 --python-exit-code 1 -P src/tokens.py
blender -b -t 3 --python-exit-code 1 -P src/flight.py
python3 src/separate.py
python3 src/noise.py
python3 src/pack.py
python3 src/contact.py
python3 src/film.py light
python3 src/film.py box
```

## Provenance and test scope

The geometry, teaching cues, flight effects and application code were created for this OCF project. The only supplied external artwork resources are the DM Sans and Cormorant Garamond typefaces. Their OFL notices are in assets and included in the standalone HTML. There is no proprietary audio, transcript or borrowed 3D asset. No personal design file or user image is in this package.

Tests cover the model structure, bounds and animation data, software WebGL 2 in local Chromium, file handling and touch emulation. They do not establish actual Android device performance, installed WebView behavior or synchronization to a specific recording. Both MP4s are distributed separately from the source kit.
