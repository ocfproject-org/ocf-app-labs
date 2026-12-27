# Android Labs • Stillwater follow-up

Integrate these two interactive practices in the experimental OCF Labs app. Preserve work already in flight, the ordinary release channels and the current lightweight fallback. The source archive contains the full offline reference implementation. The short MP4s demonstrate the intended motion. Keep the runtime interactive.

1. Add **Focus 15 → 21**. Use the procedural flight in src/cosmos.js. The separate flight GLB and Blender scene are available for native experiments. Use blue, red, yellow, rose, green, purple and white in that order for the documented color route. Preserve the other routes and use the existing script markers for supported guided recordings. Map the real audio clock to the cue spans. Keep this visual independent of DSP. In particular purple is a visual transition and does not select a Focus 20 bed.
2. Add the new **Energy Conversion Box** as a selectable style for the existing prep step. Keep the light option. Include the actual chest, six finishes, tints, local texture, all 12 models, renaming, personal image and glyph medallions, selection order, and saving and restoring a private design. The camera, hinge, motion and placement are in src/chest.js. The glTF axes are Y up and +Z toward the user. Animate Lid_ nodes by up to −105° around X at [0,1.16,−1.01]. The body stays fixed.
3. Support touch orbit, zoom, full screen, pause/resume, replay, manual steps, loop, reduced motion and user-selected duration. Keep independent audio and script controls. Allow longer practices including 20 and 30 minutes. Preserve the existing translations and localize new strings using stable identifiers. No hard-coded dependency on a particular tape edition.
4. Use the standalone HTML for standalone testing or adapt src directly. The combined GLBs are already embedded in the HTML. Avoid duplicating assets, bundling source scenes, or including the previews in the APK. Use the app's normal local asset loading and file picker. Only accept user-selected raster files. Keep pictures and design exports private, exclude them from diagnostics, and test saving via Android's document picker. Ensure the WebView handles full screen and deliberate Back navigation. Test a no-WebGL path.
5. Please report the actual Labs version, APK or Labs release link, and navigation steps when ready. Test offline launch, both rotations, pause, audio continuity, seeking, all seven colors, timing and loop, all twelve symbols, texture and medallion round trip, personalization across an upgrade, and memory behavior on a real device or emulator. Keep unrelated build work moving. Follow the established Labs testing and update path.

## Host example

The following example assumes the page is loaded in the active WebView. For native timing, leave the internal player paused and send the current cue progress. A normalized value of one reaches the next boundary. The final endpoint holds white. Use local playback only for standalone practice.

```js
const v = window.OCFVisual;
v.scene("trip");
v.duration(1200);
v.loop(false);
v.motion(false);
v.focus(18, 0.5);
v.pause();
```

This displays rose at the midpoint of the Focus 18 cue. To drive the example box, the next script supplies the ordered selection and sets the timeline to 50 percent.

```js
const box = window.OCFVisual;
box.box(["thought", "concern", "distraction", "money", "work", "fear"], 0.5);
box.duration(120);
box.position(60);
box.pause();
```

Use progress(fraction) for a normalized position, position(seconds) for the configured local duration, and status() to inspect playback. Use play(), pause(), loop(boolean), resetCamera() and motion(reduceMotion). design() returns a plain object and importDesign(object) returns a Promise. Preserve the user's saved selections by using progress() after restoring a design. box(ids, fraction) deliberately replaces the active selection with built-in IDs. Multiple personal medallions need their saved catalog indices.

The player is a working standalone reference. The host app still needs its own localization, WebView integration, Android picker, lifecycle and device validation. The visual assets and source were made for this project. Keep the bundled font notices when using the typefaces.
