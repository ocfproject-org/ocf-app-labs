# OCF Labs visual practice — user guide

**Verified visual baseline:** [0.1.0-labs.15](https://github.com/ocfproject-org/ocf-app-labs/releases/tag/v0.1.0-labs.15) (Android ARM64, build 5015). This separate experimental edition is even more bleeding edge than [regular OCF Preview](https://github.com/ocfproject-org/ocf-app/releases). Use Preview for ordinary practice. Labs is not distributed in Google Play, F-Droid or Apple/desktop stores. All visual fields, colors and body centers are optional symbolic teaching aids, not anatomical measurements, physical effects or medical claims. No ability to visualize an image is required.

## Install or update

Back up your data first. Select the newest compatible signed ARM64 Labs APK from the [release list](https://github.com/ocfproject-org/ocf-app-labs/releases), compare its published SHA-256 checksum, and open it with Android's system installer. Labs has its own app identity and can be installed without removing Preview or Play. Do not uninstall to update. An x64 Labs APK has not been released.

For future public Labs releases, open **Settings → About OCF → App updates → Check now**. The verified newer APK can be downloaded in-app. If Android requires special permission, open the system's per-app install settings, allow OCF Labs as a source, return to OCF and explicitly start the verified download again. Android always asks you to confirm installation. On Android 10+, the **Save verified APK to Downloads** fallback verifies the file and lets you open it in Files; verify the exact manual release if the in-app route is unavailable. Automatic checks and notices are optional and off initially. [Detailed update behavior and acceptance boundaries](ANDROID_LABS_RELEASES.md).

## Find the visual studies

Stop an active playback session and open **Play → Visual practice (Labs)**. The installed .15 baseline selector offers these independent routes. Newer builds that show **Visual practice help** in this selector include the offline localized control guide:

- **Stillwater 3D:** detailed, locally bundled model and all visual fields, centers, and body-map layers, plus an optional 26-second visual cue example.
- **Learn Energy Bar Tool · Focus 10:** the separate original 16-step, 80-second captioned visual lesson.
- **Energy Ball**, **Energy Conversion Box**, **REBAL circulation**, **Seven chakra centers:** earlier standalone visual studies with simpler/alternative renderers. They remain available even when the richer 3D viewer is unsuitable.

<img src="screenshots/labs15/visual-practice.png" alt="The actual Labs visual study selector" width="300">

### Stillwater 3D

1. Drag to rotate. Pinch to zoom; the separate Orbit, Zoom and Reset view controls are also available. Select a **Seated**, **Standing** or **Lying down** posture. The three posed models and anchor points are bundled inside Labs, so no model download is needed.
2. Choose **Energy field → Off**, **REBAL** or **Energy Ball**. REBAL illustrates crown-out, outside-down, feet-return and inward circulation; Right to left and Flow speed control its visible movement. Energy Ball is the separate heart-centered expanding sphere; Expansion controls its size. The optional REBAL overlay can surround another visual. Choose your palette without changing your Focus bed.
3. Turn on Chakras and choose the named center: Root, Sacral, Solar plexus, Heart, Throat, Third eye or Crown. Each is an individually targetable outward symbolic vortex. Turn labels on/off; tint and other appearance settings are optional, not prescribed.
4. Turn on **Living Body Map** and choose Nerves (blue), Circulation (red), Muscles/bones (orange), Organs/glands (yellow), or Combined (white). Select a body region, or show all, using the explicit option list. These are stylized layers rather than a diagnostic or anatomical atlas.
5. **Play** runs the visual motion; Pause holds it. Choose rendering quality Auto, Detailed 3D or Balanced. Use the Layers icon for lightweight views, the eye icon to hide or restore imagery, and the Save icon to keep appearance locally. Reduced motion and the foreground/background lifecycle are respected. Frame-rate and battery performance vary by real device.
6. **Try timed visual cues** opens an illustrative 26-second sequence. Play/pause, seek, Reset, or Return to manual viewer. The sequence demonstrates heart expansion, body map selections, pose, Crown and REBAL. It is not timing inferred from any existing official recording.

<img src="screenshots/labs15/stillwater-body-map.png" alt="Standing Stillwater combined body map" width="280"> <img src="screenshots/labs15/stillwater-guided-energy-ball.png" alt="Paused seated Energy Ball scene in the cue example" width="280"> <img src="screenshots/labs15/stillwater-guided-rebal.png" alt="Paused supine Crown scene with REBAL overlay" width="280">

[Model, source credits, and cue contract](third-party/stillwater/INTEGRATION.md).

### Learn Energy Bar Tool · Focus 10

The original on-screen captions guide the 80-second teaching example. In 3D choose left or right hand, pose, Close-up, Reduced motion, rotate/pinch, and Play. Use the lesson-position slider or select a step directly; Previous step, Next step and Restart allow manual practice. The five colors are orange, yellow, green, blue and red in that order, each followed by a reset to white. The later sections demonstrate a gently dimmed/illuminated bar, accelerating current, steady white, release and float. This is symbolic learning, not rapid-flash instruction, a physical signal or a prescribed breathing schedule.

Choose the Layers icon for a static lightweight bar with every lesson step and caption, or the eye icon to hide/show imagery. Switch back to 3D for posture, hand, and close-up controls. The lesson's original captions and provisional Spanish, Brazilian Portuguese and French text are available; no narration recording is supplied.

<img src="screenshots/labs15/energy-bar-orange.png" alt="Actual Orange step at 24 seconds, with selectable step and play controls" width="300">

[Original kit attribution, typed cue timing and technical details](third-party/energy-bar/INTEGRATION.md).

## Optional audio is independent

Use **Audio settings** on either detailed visual route. Select an eligible Focus bed via Library, Focus presets or Choose file. Choose your own optional narration from the narration-filtered Library or a file; there is no bundled narration preset. Each source has its own volume. The selections are saved separately for Stillwater and Energy Bar; imports remain available in the local Library. A bed repeats for the session and narration plays once. Download a chosen official bed before going offline.

- Stillwater: choose a duration of 1–60 minutes (extended for longer narration); **Play optional audio** starts that session. Manual visuals remain independent. If timed visual cues are selected, the 26-second sample follows the absolute audio elapsed position and then holds its last state while audio continues, even when a bed repeats. Resume, seek or Stop audio in the outer viewer.
- Energy Bar: **Play lesson with audio** runs the ordinary native timeline, following its absolute elapsed position. If narration is longer than 80 seconds, the visual lesson scales proportionally; it does not align automatically to speech. Use the guided transport, explicit pause/resume/replay, seek, or Stop audio.
- Imagery and audio remain independent when using the lightweight option. Backgrounding pauses the owned timeline and preserves position; foreground requires explicit resume. Leaving the Stillwater or lesson route stops its owned audio. If the native audio engine is unavailable, the visual studies still work silently.

## Actual verification and limitations

The exact signed .15 (source `f80a875ffb7aa657bf0796f5d1313a739fafac79`, APK SHA-256 `cb61cdd7c23eff4c22f92316d7b98904abbac9f8a0ec47454ab66ea282532e79`) was installed offline on an isolated API 36 software-rendered guest. The prior signed .14 updated through its real public release offer and retained app identity and appearance; denial, explicit permission and Android confirmation were observed. The final .15 acceptance checked retained audio settings and actual Stillwater backward seek, final Crown/REBAL pose and Energy Bar orange/white reset under native audio timing. Its exact WebView HTML/native audio binaries matched the corrected candidate's broader actual color, pose, hand, fallback, background, lock/unlock and repeat-loop acceptance. Physical phone GPU, runtime of every individual locale and a genuine newer offer through the .15 permission button remain separate validation. No device performance, therapeutic outcome or public official guided-recording cue integration is claimed.

### Capture provenance

These five files are unedited PNG screenshots of the exact signed .15 guest after the installed upgrade or final signed acceptance. They show synthetic test data; no personal media or device data. Resolutions 800×1760 or 1080×2400. No new screenshot claims for the source-only help updates.

| Capture | SHA-256 |
| --- | --- |
| `visual-practice.png` | `86e24c2259054c6da5d461d5775da2503914da23a8ebcbe1772cb5f4ef806236` |
| `stillwater-body-map.png` | `8c49649a0d9fa3e1e7f3a92eb4b533cf94ac2f31fd63d777307e1ca82b47df37` |
| `energy-bar-orange.png` | `16faf34cc5b64c799f788be847f35b88e0034e318e53782796107f925f606cfa` |
| `stillwater-guided-energy-ball.png` | `bc59ccee6503471c5a505febcb027b694c11534ce808fb1983ff9b279afea992` |
| `stillwater-guided-rebal.png` | `b607cc9d5d1d9bbb7b99de146061753e46c97e1feb3cad6e77250175aa53fcf5` |

Source and assets: [Stillwater](third-party/stillwater/INTEGRATION.md), [Energy Bar](third-party/energy-bar/INTEGRATION.md), and [MPFB-derived fallback geometry](third-party/mpfb-humanoid/INTEGRATION.md). No new audio or render media is bundled in the documentation change.
