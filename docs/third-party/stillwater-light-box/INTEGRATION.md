# Stillwater Light and Box (experimental Android Labs)

Input: maintainer-supplied `OCF-Light-and-Box-Kit.zip`, SHA-256
`d04fa03e6212cb21b423b79e91ea1b1d34c4c9f3c9aea1343bdb5208801564ee`.
The source kit includes 15 GLBs, editable Blender scenes and the self-contained
interactive viewer. The runtime retains the **actual** combined authored box and
token meshes (all 12 symbols), scalar noise field, procedural star/cloud/ribbon
flight, camera, palette, textures, shader code, fonts and their OFL licenses.
No preview MP4 is packaged, and no audio is generated, downloaded or played by
the viewer. The maintainer has authorized public open-source Labs distribution
of the authored models, editable Blender files, runtime and source. The exact
source kit is preserved under `source-kit/` with its original per-file hashes
in `public-source-receipt.json`; the project license applies to authored
project material, with the included OFL font terms preserved. User-created
designs, maps, imported pictures and textures remain private on-device.

Rebuild the exact asset with `python3 tools/prepare_light_box_viewer.py <verified ZIP>`.
The script verifies ZIP and manifest digests, checks the embedded mesh identities,
applies narrow host-adapter changes, and emits a runtime receipt. The APK admission
scanner rejects the asset in ordinary builds and missing/changed assets in Labs.

## Host contract

* AndroidView `org.ocfproject.ocf.labs/light-and-box`, create with `mode` equal
  to `trip` or `box`; per-view MethodChannel appends `/<view id>`.
* `ready`, `status` (bounded JSON string with mode, playing, progress, seconds,
  loop, reduced, level, manual, ready, manualRevision, phaseIndex/count/label,
  chosenCount and pickerActive). Native renderer failure emits `unavailable`.
* `duration` (seconds 15..3600), `position` (absolute seconds), `loop`,
  `motion`, `presentationFullscreen`, `play`, `pause`, `suspend`,
  `resume`, `resetCamera`, `step` (-1/+1), and `focus` (map with level
  15..21 and fractional progress). Flutter owns the actual clock; embedded JS
  never advances its own playback time. `resume` never starts playback.
* Manual box choices increment manualRevision; native file operations emit
  `manual` and `pickerActive`. Flutter may hold visual transport while preserving
  its independent selected audio. Actual cue synchronization requires verified
  timestamp metadata for the exact audio; the source demo durations and phase
  descriptions are not a timestamp map.
* The box editor's private Save/Restore and explicit Export/Import use bounded
  native storage and Android Storage Access Framework; texture and medallion
  import use native raster decoding/re-encoding. Native file operations never
  expose arbitrary content/file URI access to the WebView. Flutter can also
  request `saveDesign`, `restoreDesign`, `exportDesign`, `importDesign`.
  Save is one versioned private design snapshot in no-backup app storage,
  restored explicitly; export requires user selection of a target file.
  Pictures are re-encoded to remove source metadata. No browser storage,
  uploads, network requests, JS interface or script controlled by caller.

The separate synthetic HTTPS origin responds only to the packaged index.
All other navigation/requests, permissions, WebView file selection, downloads,
and remote connectivity are denied. The CSP allows only self-contained inline
script/style, data images/fonts and no connections or media. The display
continues to use native WebGL2, with explicit fallback when unavailable.

The viewer receives the app locale at creation (en/es/pt-BR/fr/zh-Hans).
Stable translation IDs cover visible controls, authored color prompts, default
symbol names, finish names and native file-operation messages. The English
source words are unchanged. Default symbols keep canonical English data IDs
and labels for interoperability with the original kit; translated display
names are selected by stable ID. An explicitly edited personal label is
stored verbatim (including an English name identical to a default), preserved
by the optional boolean `customLabel` flag. Imported picture/texture pixels and
initials are never translated or transmitted.
