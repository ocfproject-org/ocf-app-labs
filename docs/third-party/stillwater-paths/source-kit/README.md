# Paths · OCF Labs

Paths is a silent, offline collection of eight real-time WebGL 2 landscapes. Open **OCF-Paths.html** in a current browser with WebGL 2 enabled. Everything needed for playback is in that file. There is no sign-in, network dependency, audio request or media permission. The HTML requires a browser that runs JavaScript. Some Android file preview apps only display the file as text.

## Try it

1. For an uninterrupted beach walk, choose **Full preparation** at the top. Pick **Beach**. Open **Customize** using the sliders icon, choose **Use this view for all six prep steps** and tap **Done**. To use separate backgrounds again, turn off **Throughout preparation** in **My map**.
2. For moving water, choose **Waterfall** for the pool or **Crossing** to walk through repeated curtains of water. In **Scene**, try **Rainbow**, a swatch, the color picker or a six-digit hex color. The same controls affect cave falls and reflected light. **Stand still** stops the camera and lets the water continue. The **Water & wind speed** slider changes environmental motion. **Reduce motion** holds both still.
3. For a personalized transition, select **Focus 15 → 21**, choose **Waterfall**, then select **Follow Focus** and enable **Across Focus levels** in **My map**. That pins the grotto while its light changes with each level. Unpin it to recover your previous assignments.
4. Tap the duration or open **Timing** for 20, 30 or 60 minutes, or set a custom length from 15 seconds to 180 minutes in 15-second steps. The default is 20 minutes with looping on. A loop starts the cue schedule again without returning you to the beginning of the path. Use **Restart preview** to return to the beginning. Adjust the six step weights to divide the total time differently.
5. Drag the scene to look around. Tap the landscape to hide or show the controls. The full-screen button hides the controls when the browser permits full screen. Tap to restore them. On desktop, when the landscape has focus, H toggles controls, C centers the view, and Space toggles playback.

**My map** lets you choose a preparation step or a numbered slot. Changes to the scene, color, walking speed and environmental speed save automatically in local browser storage when available. Export a JSON copy before clearing storage, changing browser or moving the file. File-origin storage varies by browser. Importing a valid copy replaces the current map. Invalid files are rejected.

## Backgrounds

| Scene | ID | View |
|---|---|---|
| Ocean surf | surf | Seated shore view with breaking waves, reflections and birds |
| Tide line | beach | Forward along the wet sand, with streamed stretches of palms, stones, dunes and shells |
| Sunlit forest | forest | Ferns, moss, sunbeams and floating pollen along a woodland trail |
| Wildflower meadow | meadow | Winding path, swaying flowers, grasses and a layered mountain skyline |
| Crystal cave | cave | Walk alongside falls, pools and illuminated crystals |
| Through the veil | passage | Follow a stone path through falling curtains of water |
| Waterfall grotto | falls | Stationary pool beneath a broad cascade with mist, ripples and colored reflections |
| Aurora lake | aurora | Night sky with moving bands, a moon and star reflections |

## Timing and art direction

The six preparation stages share ocean surf by default. Each can be changed independently. Focus slots 1 through 49 are available for customization. The **More custom slots** group gives the app room to support additional cues. A numbered slot does not imply the existence of a recording or an audio preset. All background assignments are editable artistic suggestions.

The Focus 15–21 sequence uses blue, red, yellow, rose, green, violet and white light in order. This is a preview of background changes. The separate Stillwater space flight remains its own visual. The standalone preparation weights and equal-length Focus previews are demonstrations. Use the app's real cue timestamps for guided playback. The display leaves all sound and session content to the host.

The forest and meadow repeat after 192 m. The cave routes repeat after 64 m and have cascades spaced 16 m apart. The shoreline generates new stretches as you travel. Plants use a mix of geometry and transparent cutouts. Sky, distant terrain and water surfaces use procedural shaders. All lighting and scenery are rendered locally. This is a source and WebGL kit, with no requirement for Blender or a separate model download.

## Updated Code

The packaged files contain the complete source of this build.

1. **src/core.js, src/sea.js, src/woods.js, src/falls.js and src/sky.js** implement the graphics and landscape generation.
2. **src/cues.json and src/settings.js** define prompts, editable defaults, cue keys, timing, colors and map validation.
3. **src/index.html, src/style.css and src/player.js** implement the offline viewer, gesture handling, transport, persistence and host interface.
4. **src/pack.py** embeds the visual resources and both fonts into one file. The packed version includes both license notices. Keep the original notices in **assets** when adapting the code.
5. **tests/render.py and tests/player.py** exercise live rendering, offline operation, continuity, touch controls, persistence, timing and synchronization. **Supervisor.md** contains a complete host example and Android acceptance checks.

### Rebuild and test

Use Python 3.10 or later from the extracted folder. Building the HTML only requires the standard library. For tests, install the Python Playwright package and its Chromium browser. If you already have Chromium, set the CHROMIUM environment variable to its executable.

```sh
python3 src/pack.py
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/render.py
python3 tests/player.py
```

### Optional asset regeneration

The supplied assets are ready to use. The following sequence regenerates the scalar field with NumPy, then captures the eight selector tiles from the player. The film utility renders the proof sheet and a silent, 36-second H.264 demonstration. FFmpeg with libx264 is needed for the video. Use a fresh build/reel directory after changing the renderer, as existing frames are reused.

```sh
python3 -m pip install numpy
python3 src/noise.py
python3 src/pack.py
python3 src/tiles.py
python3 src/pack.py
python3 src/film.py --still
python3 src/film.py
```

The test environment uses Chromium with software WebGL and simulated touch. Device-specific Android WebView handling, app audio sync and sustained GPU performance still require Android testing.
