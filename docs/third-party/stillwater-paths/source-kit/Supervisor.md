# OCF Supervisor · Android Labs background collection

Please integrate Paths into the experimental Android Labs guided visuals alongside the Stillwater figure, energy tools, flight and box work. Keep unrelated releases moving. Please confirm receipt of this kit and the motion preview, then report a verified Labs build, install link and navigation steps when available.

## Integration request

1. Offer **Background** in the visual practice controls, including **Off**, the eight interactive environments, and an option to follow saved choices for the current step or Focus level. Preserve existing fallbacks and the foreground practices. The short movie is for review only. Use the live renderer for movement and color. For a composited scene, draw the landscape first, then the foreground practice, clearing only its depth buffer. Avoid running multiple full-resolution WebViews behind one another.
2. Use a shared ocean surf default across preparation. Keep the six independent step choices, a continuous override, camera speed including zero, independent water and wind speed, and the option to keep walking across cues and loops. Allow separate per-level assignments and optional **Follow Focus** color. Keep both seated and walk-through waterfalls, plus the crystal cave with falls to the side. Include the natural, rainbow, eleven preset and custom colors.
3. The public slot list is in src/cues.json and src/settings.js. Bind actual OCF cue markers to the IDs below. Localize new controls and prompts using the app's locale system. Hide unsupported numbered slots in the ordinary guided picker. Extra numbers are user-configurable visual slots. These visuals must never enable a tone or change playback. Preserve existing Focus audio, including the absence of a Focus 20 bed.
4. Keep adjustable timing, 20 and 30 minute options, loop, reduced motion, pause and resume, full screen, manual practice and hidden guidance. Use the existing real session clock for supported guided recordings. The standalone cue weights and movie timing are preview settings only.
5. Package the single offline HTML or port the source into the app. Use a trusted local WebView asset origin. Store the map privately with the app's settings. Use the platform document picker for JSON import and export. No network or microphone is needed. The bundled font notices are in assets and in the single HTML file. Keep the two preview files, build scripts and tests out of the APK.

| Host preparation marker | Display |
|---|---|
| part.body-comfort | Settle in |
| part.preparation | Transmutation Box / Energy Conversion Box |
| part.relaxation | Relaxation |
| part.resonant-tuning | Resonant Tuning |
| part.energy-ball | Energy Ball |
| part.focus-ten | Focus 10 entry |

## Host example

After the page emits **ocfpathsready**, the host can pass a numeric Focus level or a stable string such as **focus.21**. Call **sync** with absolute seconds from the same session clock across every cue. Pass the real transport state on play, pause, resume, seek, loop and cue changes. While playing, the viewer advances between calls. At non-unit speeds, use externally sampled time with the running flag false. For uninterrupted loops the host can send cumulative session time, including completed loop durations.

```js
const paths = window.OCFPaths;
const savedMap = paths.getMap();
paths.controls(false);
paths.sync("part.body-comfort", 0, true);
paths.sync("part.preparation", 34.5, true);
paths.sync("part.relaxation", 87.3, false);
paths.sync(15, 980, true);
paths.sync("focus.21", 1230, false);
console.log(paths.state());
paths.setMap(savedMap);
paths.choose("free");
paths.controls(true);
paths.play();
```

The timestamps above illustrate the API. Replace them with actual markers and the current playback time. **sync** changes visual state only. Passing the same time, speed and cue restores a reproducible position. Changing the configured speed in external mode recalculates the position from session time. Use the same pinned recipe for uninterrupted movement. The standalone player integrates live speed changes without a position reset.

**getMap()** returns a validated JSON-compatible copy. **setMap(object)** validates a complete version 1 object before replacing the local map and returning to standalone mode. Reapply **sync** after restoring a map or rebuilding a WebView. **ocfpathschange** on window has a copy of the current map in event.detail. The optional **controls(false)** hides the local controls. If the app owns touch, forward the gestures or disable the built-in tap toggle in the host build.

## Android acceptance

- Airplane mode on first launch and after restart, no tracking or permission prompts. Verify WebGL 2 availability and the lightweight fallback on unsupported devices.
- Test portrait, landscape, Back, full screen, touch pan, low-power mode, sustained frame rate, memory and temperature. Confirm app audio continues across sleep, rotation and focus changes. Pause GPU work when obscured. Restore the real cue after returning.
- Check a 30-minute beach walk, the forest, meadow and cave wraps, waterfall crossing, light changes, a stationary view with moving water, reduced motion, seek, and looping without a cut. Test separate per-step and per-level settings, both pin overrides and restoration after unpinning.
- Verify actual guided markers, backup and restore, malformed JSON rejection and preference retention across an upgrade. Check localized layout and accessibility labels.
- The supplied tests use desktop Chromium WebGL and touch emulation. Device verification and host integration are still outstanding.
