# OCF app changelog

This changelog lists user-facing changes in the native OCF app. **Private
preview** means a home-network build, not Google Play or F-Droid publication.
Phone-specific verification is called out when it is still pending.

## Unreleased

- App backups ask where to save before preparing the archive, then save automatically and show the verified filename and destination. Android posts a silent completion notification when already allowed.

## 0.1.0-labs.30 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

Fixes

- Guided relaxation highlights the body region from reviewed caption cues in all 178 recordings, holding it through pauses and moving only at the next mapped cue. Grouped captions do not imply word-level timing; custom timed blocks remain illustrative.

## 0.1.0-labs.29 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Guided preparation now uses reviewed recording-specific timing for 178 sessions (356 exact audio encodings). Supported comfort, Conversion Box, relaxation and Focus 10 cues follow playback; only the verified v0.3 Energy Ball recording adds resonant tuning and Energy Ball cues.

- Typed preparation blocks and Focus Journey holds follow clip-fit or fixed timing. Versioned Labs recipes retain identities on save and ZIP import. Older untyped blocks remain playable; unsupported timing is explicitly illustrative when selected.

- Open the full offline Energy Conversion Box editor directly from guided playback, including fullscreen controls. Personalize all 13 symbols and 10 text-object shapes, save the private design and return to the active visual practice without restarting audio.

Fixes

- Energy Ball and REBAL first-surround visuals now enclose the whole body in each supported posture, with a larger later expansion. Detailed 3D and lightweight views preserve the selected posture and use one body.

- Held Energy Ball and REBAL spheres keep moving while playback runs without growing their radius. Pausing and reduced motion freeze the effect; discontinuous seeks update the visual stage instead of leaving the previous overlay behind.

- Android document imports now recognize valid files selected through the system picker, including session ZIP and JSON, Focus Journey and custom function recipes, and cover artwork. Imports still use only a validated private temporary copy.

## 0.1.0-labs.28 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Fullscreen visual practice controls fade after three idle seconds and return on touch or supported keyboard input. 3D and lightweight scenes and playback retain their position; active gestures, dialogs, accessible navigation and reduced motion are respected.

- Fullscreen visual practices use immersive Android edge-to-edge space instead of reserved top and bottom bar bands. The scene keeps its position, controls remain available on reveal, and normal system bars return on exit or when needed by accessibility or the keyboard.

- A new original synthesized waterfall ambience preset is generated offline on the device, with no audio download. Choose it in visual practice Presets or reuse it from the Library; it loops independently alongside the Focus bed and narration, with separate saved levels.

Fixes

- Visual practice controls, help and accessible viewer titles use localized practice names or Detailed 3D instead of internal Stillwater kit names; original model attribution remains unchanged.

- Visual practice audio settings account for Android navigation and keyboard space so Save stays reachable with all three sources selected, larger text or rotation. Energy Bar, 3D Box, Focus flight and lightweight controls use bounded or scrollable layouts.

- Fullscreen reveal uses an independent interaction guard: the first touch shows controls without issuing media or mixer commands. Playback, volume and other control actions require a subsequent deliberate input; late taps during reveal are blocked.

Installation and updates

- Future Labs update offers require exact reviewed public notes before release and an actual published-body readback. The updater still rejects missing or invalid notes; corrected public .27 metadata restores its concrete changes without replacing the APK.

Verification

- Offline 3D features still include the model data they need. Standalone duplicate model files and demonstration videos are not separate APK assets; editable source models remain publicly available.

## 0.1.0-labs.27 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Auto and Simple now share three offline seated, standing and lying illustrations with aligned seven-center landmarks. Detailed 3D, saved colors, abstract and no-image choices remain available.

- REBAL completes a circuit every 12 seconds at 1× independently of the practice duration. Speed and direction remain adjustable; the guided overlay shares one Energy Ball figure without drawing a duplicate.

- Overall Volume remains visible during visual practice playback, including full screen. Open Live audio mix and expand Individual audio levels to adjust the three separate sources; the sliders start collapsed and adjustments do not restart playback.

- Stillwater 3D and Detailed 3D now use sculpted seated, standing and lying Opal bodies, with softer facial contours, indigo satin and matching 63 attachment points per pose. Seven centers use small rings, and an individually selected center retains its 3D spiral.

- Guided Visualization now depicts Settle in, Relaxation, Resonant Tuning and Focus 10 entry from their typed blocks over the assigned landscape. Pause and seek follow the existing audio transport; no new recording timing is inferred. Unguided gaps use Stars, with Nebula and Light Tunnel available manually and still frames for reduced motion.

- The 3D Energy Conversion Box now labels all thirteen symbols and ten personal shapes. Numbered selection chips identify the active object; names remain separate from inscriptions and the tray hides during editing and immersive fullscreen.

Fixes

- Improves the hinged lightweight box, Energy Bar lesson, Focus 15 to 21 flight, and eight distinct still landscapes. Pause, seek, reduced motion, background colors, and existing local preferences remain available.

- All six pose and sky WebPs are bundled offline only in Labs. Original Opal models and anchor source remain available in the repository but raw model and video files are not packaged. Existing personal designs, source selections and saved preferences are retained.

Verification

- See this release's exact package and Android test evidence. Physical-device performance is reported separately.

## 0.1.0-labs.26 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Visual practice audio settings now offer a separate optional background ambience layer alongside the Focus bed and narration. Pick existing rain, ocean and sea presets, a compatible Library item or your own local file; the bed and ambience loop for the full timeline, while narration plays once.

- Open Live audio mix during a visual practice, including full screen, to adjust Focus bed, narration, background and overall volume without restarting audio or changing the current visual position.

Fixes

- Source roles remain independent, with separate saved levels and choices for each practice. An explicitly adjusted overall level is recalled when practice audio starts. Existing audio preferences are retained when migrating to the new format. No sound source is enabled automatically.

Verification

- Synthetic native output tests cover every source combination, actual emitted gain changes, loop, one-shot narration and pause, seek, resume and stop.

## 0.1.0-labs.25 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Guided Visualization now opens from Now Playing for any active meditation. Switch live between automatic cues, Star field, Nebula and Light tunnel without changing the recording or its playback controls.

- The official English Energy Ball v0.3.0 original MP3 and FLAC recordings now have individually verified cue maps: the Energy Conversion Box opens, receives items and closes, and the Energy Ball forms, expands, circulates and illustrates optional withdrawal at reviewed narration times.

Fixes

- Unmapped passages and other recordings use a clearly labeled ambient visual instead of blocking the guided route or guessing cue timing. Automatic mode shows the next verified cue when known; manual scene choice is remembered while the current playback continues, including after reopening the visual.

- Audio, paused seeks, full screen, reduced motion, existing typed Focus Journey blocks and saved private 3D box designs remain independent. Unknown editions, voices and local files do not acquire inferred recording cues.

Verification

- Measured published captions, exact selected encoding identity, focused Flutter and host native-route fixture tests passed. Exact Android installation and physical-phone acceptance remain pending.

## 0.1.0-labs.24 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- The 3D Energy Conversion Box adds Expectations: a translucent blue crystal ball, stars and a glowing question mark. Select up to 13 symbols together; the original 12 remain available.

- Create personal text objects with ten reusable shapes and fourteen editable suggestions. Preview live lettering, tint and local pictures, set an independent guided caption, and duplicate objects without changing the original.

Fixes

- Private design save, restore, import and export support both v1 and v2. Existing pictures, selection order, labels and tints are preserved; older personal items shift once to make space for Expectations. Audio and the Focus 15 → 21 flight remain independent.

Verification

- Geometry, offline browser rendering, Kotlin validation, Flutter and package admission passed; native box editing, v1/v2 migration and independent playback passed on the provisional QA build. Physical-phone acceptance remains unverified.

## 0.1.0-labs.23 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

Fixes

- Labs update offers show substantive published release notes since your installed version, including long-form visual practice changes from skipped builds. Maintenance and repeated entries remain accessible separately.

- Supports the actual published Labs .20, .21 and .22 release-note formats. Already-installed builds, later releases and ordinary Alpha notes are excluded; incomplete history is identified rather than presented as no changes.

- The update dialog retains the exact Labs GitHub release and history links, verified download controls and explicit installer permission. The in-app changelog highlights recent substantive changes.

Verification

- Published release-body and update receipt regressions, localized Settings update dialogs and bundled-note checks passed. Native .23 acceptance remains pending.

## 0.1.0-labs.22 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

Fixes

- The Energy Ball now progresses from the heart to a full surrounding sphere, holds, then returns to the heart automatically over the selected standalone visual duration or the actual explicitly typed Energy Ball preparation block. Native Stillwater 3D and lightweight Guided Visualization share the same phase and expansion progress. The optional REBAL field circulates alongside the established sphere rather than replacing it. These are original visual phases, not inferred recording or narration cues.
- Native guided expansion controls reflect the active visual phase and cannot compete with guided playback; returning to manual view restores the user's own sphere setting. Lightweight rendering repaints as the sphere radius changes, including between phase boundaries. Audio selection, volume, seek, pause, loop, full-screen and reduced-motion controls remain independent.

Verification

- Scoped phase, native transport, actual renderer geometry and manual override regressions. Physical phone visual performance remains unverified.

## 0.1.0-labs.21 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Now Playing offers Guided Visualization for timelines with explicitly typed preparation and Focus blocks. Visual block selection follows the actual resolved native playback position, including pause and seek. Choose the real Stillwater 3D Energy Ball/REBAL or saved hinged 3D box for supported preparation blocks, or Lightweight + Paths for the continuous background and simpler foreground; only one native viewport is active. Unmarked or unsupported recording intervals remain unmarked; the app does not guess timestamps for arbitrary audio recordings.
- Clear dedicated Energy Ball and REBAL guided practice entry points, separate self-paced guidance from optional playback-linked timing, and show the current practice cue. Keep the existing manual controls, independent audio, configurable 20/30-minute timing, looping, full screen, reduced motion and lightweight fallback.
- Paths settings are grouped into clearer controls for the chosen background, assignments, speed, colors, pinning and guidance.

Fixes

- Paths no longer restarts its animation clock or snaps the camera backwards on each coarse native clock update. Motion follows stable display-refresh deadlines; off-screen cave and veil geometry is skipped without changing authored scenery, colors or quality.
- Energy Ball animates independently with or without the REBAL overlay. Timed REBAL circulation uses real elapsed seconds rather than the normalized cue timeline, so long practices do not stretch the circulation into a near-static image. Pause, resume, loop, seek, quality and reduced-motion controls remain effective.
- Optional visual-practice audio can reuse compatible verified downloaded Focus beds, including existing packed signal beds, and appropriately typed managed audio without forcing a second download. Incorrect-role or failed audio resolution is shown rather than silently appearing to play; active visual practice provides access to the shared app volume controls.
- Saved-session notices dismiss normally and do not obstruct returning from the guided view or stopping playback.

Verification

- Release gated on source regression, real offline WebGL frame/geometry, exact asset checks and isolated native Android acceptance. Physical Pixel 9 Pro XL presentation and sustained GPU performance remain unverified.

## 0.1.0-labs.20 — public experimental prerelease
Experimental Labs. Use regular OCF Preview for normal use.

New features

- Stillwater Focus 15 → 21 interactive seven-color flight with stars, clouds and ribbons.
- Hinged 3D Energy Conversion Box: six finishes, custom colors and local textures, twelve symbolic models (including the bogeyman), custom medallions, and private saved designs. Lightweight fallback retained.
- OCF Paths: ocean surf, beach, forest, meadow, crystal cave, falling water, waterfall grotto and aurora lake. Assign backgrounds by preparation step or Focus level, or pin one across cues. Independent walking and water speeds, stationary camera and configurable colors.
- Adjustable timing including 20 and 30 minutes, looping, full screen, manual controls and reduced motion. Visuals remain optional and independent of audio; timing follows supported authored cues, not an automatic claim of synchronization to arbitrary recordings.
- Open-source editable Stillwater and Paths kits are included in the repository and as original source ZIPs. Private user designs and local pictures are not included.

Verification

- Signed ARM64 update from public Labs .16 passed the real in-app download, Android install-source permission, Play Protect scan, and installer confirmation. Actual native visual features were tested on isolated Android guests; physical phone performance remains unverified.

## 0.1.0-alpha.139 — public prerelease
Test release.

New features

- Function chains show learned steps when expanded and a learned icon once all required steps are known.

Fixes

- Official recording lists explain the learned and favorite symbols and show which functions are favorites.
- On Android, whole-edition downloads can keep running when you switch apps. If interrupted, Resume keeps completed recordings and requests only missing bytes of a partial recording when supported by the server.
- Resume remembers the interrupted edition, audio format and Smart Play choice after reopening OCF. It checks your connection again without carrying forward permission to use mobile data.
- Whole-edition downloads keep progress and Pause visible while the options scroll. If a connection is metered and mobile data is not allowed, the reason is highlighted beside Download.

## 0.1.0-alpha.135 — public prerelease
Test release.

Fixes

- Function details show Play and Keep offline, both using the audio format selected in Settings. Removed alternate-format buttons and duplicate download text; existing downloads are kept.
- Recording details now lead with the cue, purpose, and playback, show short documented instructions and recommended first functions without digging, and move file information into More recording details.

## 0.1.0-alpha.133 — public prerelease
Test release.

New features

- When recording affirmations, read your saved My Morning lines in order, enter your own script, or record without one. With a script, the reading text scrolls while recording controls stay visible.

Fixes

- The in-app changelog shows the installed version and restores missing entries from earlier OCF previews.
- Official recording cards show their cues and a short description at a glance. The detail page keeps cues and purpose visible and groups recording metadata and release notes under More recording details.
- Find and play named timelines and mixes in Create → Saved sessions without pinning them in My Morning.
- Stereo check now matches the other Settings menu buttons. Its Left and Right tests work the same way.

## 0.1.0-alpha.128 — private preview

- Find and play named timelines and mixes in Create → Saved sessions without pinning them in My Morning. The timeline save confirmation also links there.

## 0.1.0-alpha.127 — private preview

- When recording an affirmation track, read your ordered My Morning affirmations, enter your own script, or record without one. The script scrolls while recording controls stay visible.

## 0.1.0-alpha.126 — private preview

- Settings → App language can follow your device or use English. Spanish and Brazilian Portuguese are not selectable in this build. Create uses the standard Personal Function flow without the Nutricia test shortcut.

## 0.1.0-alpha.121 — GitHub Linux prerelease

- A downloadable Linux x86-64 Debian package is available on GitHub Releases with a SHA-256 checksum. This release did not include public Windows, Android or Apple installers.

## 0.1.0-alpha.120 — private preview

- Desktop download progress and Cancel stay directly under Play and Keep, even when the rest of the recording detail page scrolls.

## 0.1.0-alpha.119 — private preview

- Refines the stereo check into a compact Left/Right row with matching buttons and narrower help text.

## 0.1.0-alpha.118 — private preview

- Desktop preview of the side-by-side stereo-check controls.

## 0.1.0-alpha.117 — private preview · 2026-12-09

- **See downloads without scrolling.** Download progress, cancellation and
  final status stay under the heading while browsing an official recording.
- **Stereo check is easier to hear.** Left and Right sit side by side; each
  still plays only in the matching channel. OCF respects mute and caps both
  test tones at a modest level.

## 0.1.0-alpha.116 — private preview · 2026-12-09

- **Play finished recordings at the intended level.** Official originals,
  imported audio and finished Smart Play now follow OCF volume directly,
  with no second reduction for mix headroom. At 100% there is no app gain
  or attenuation. Custom mixing and test-tone headroom are unchanged.
  Start with low device volume on first playback; recordings can be louder
  than before at the same OCF setting.

- **Choose whether to include Smart Play in an offline edition.** The
  checkbox is off to start. Originals and transcripts stay downloadable
  and copyable; adding Smart Play later reuses your verified FLACs.

- **Download a smaller FLAC edition.** The complete 0.3.0 pack is 4.71 GiB
  with Smart Play and transcripts. Smart Play reuses verified identical
  FLAC originals instead of downloading them twice. Existing packs are
  left in place. MP3 downloads still exclude FLAC Smart Play.

## 0.1.0-alpha.115 — private preview

- Adds a Safe Graphics option for the Linux first-click freeze and local stall diagnostics. Logs are not sent automatically.

## 0.1.0-alpha.113 — private preview

- Smart Play is optional when downloading a whole offline edition. Leave it unchecked for just the originals and transcripts, or add it later without redownloading verified FLAC originals.

## 0.1.0-alpha.112 — private preview

- Whole-edition FLAC downloads reuse identical originals for Smart Play instead of storing them twice. The 0.3.0 FLAC package with Smart Play and transcripts is about 4.71 GiB.

## 0.1.0-alpha.111 — private preview

- The whole-edition download chooser distinguishes the size and contents of MP3 and FLAC packs. MP3 packs do not include the FLAC Smart Play files.

## 0.1.0-alpha.110 — private preview

- Private test of the Spanish text-to-personal-recording flow for Nutricia. Not an app-wide Spanish language release.

## 0.1.0-alpha.109 — private preview

- Opt-in Spanish function text preview for testing. English remains the app default.

## 0.1.0-alpha.108 — private preview

- Continues the localization refactor while keeping the visible app English-only.

## 0.1.0-alpha.102 — private preview

- Reworks how app strings are handled behind the scenes, keeping the existing English wording and behavior.

## 0.1.0-alpha.101 — private preview · 2026-12-06

- **Corrected the Nutricia cue in Weight management.** The stack shows
  Plus Food Less and opens that mode first. The standalone guide still
  lists both Nutricia modes.

## 0.1.0-alpha.100 — private preview · 2026-12-06

- **Choose FLAC or MP3 for official originals.** Settings → Official
  recording format starts with FLAC. Play and Keep offline follow the
  preference. Copy recording to a folder starts with the same choice,
  but you can select a different published format for just that copy.
  Existing MP3s stay available. Whole-edition packs still use MP3.
- **Show setup tips until they’re useful.** After both channels have
  been tried, or you hide the tip, Play stops prompting for the stereo
  check. Find it anytime in Settings or Help. If Preparation Learning
  is already marked learned, the preparation note starts collapsed
  and can still be opened.

## 0.1.0-alpha.99 — private preview · 2026-12-06

- **Download a whole recording edition.** In Browse official recordings,
  choose Download a whole edition. One download keeps the original MP3s,
  matching published transcripts, and Smart Play where it is supported.
  Pause and resume, or choose a folder to copy the verified MP3s to.
- **Review a private diagnostic report.** Settings → About OCF → App
  diagnostics shows recent app events. Review the exact report before
  copying it, opening an email/GitHub issue, or using Android Share.
  What you were trying to do, device model, and screenshots are optional.
  Nothing is uploaded or filed automatically.

## 0.1.0-alpha.98 — private preview · 2026-12-06

- **Read app release notes from Settings → About OCF.** App changelog is
  beside the version, works offline, and shows earlier versions too.
- **Copy a saved official MP3 to a folder.** Open a recording that is
  already saved offline and choose Copy MP3 to a folder. Take the verified
  MP3 to another player or device without changing OCF's offline copy.
- **More help when you open a function.** See how to use it, relevant prior
  or related functions, optional chains, source history, recording edition
  notes, and the matching transcript where one is published.
- Fixed a browse/detail restoration error that could leave the function
  title visible above a blank body after returning to a recording.

## 0.1.0-alpha.97 — private preview · 2026-12-06

- **Optional adjustments for guided recordings.** After recording, open
  Optional voice adjustments to reduce low rumble or even out take volume.
  Try them separately or together, or leave both off.
- Hear the adjusted version before accepting it. The original is also
  kept in Library. Other sessions and takes are unchanged. Rumble reduction
  is not a filter for background voices or all kinds of noise.

## 0.1.0-alpha.96 — private preview · 2026-12-06

- **Record reusable voice prompts before building a function.** Open
  Create → Set up shared voice to see what is ready, record the next
  missing standard prompt, or choose one. Done for now leaves accepted
  takes ready to reuse and does not change existing timelines.
- Uses the existing guided recorder and keeps recording and audition
  local. A synthetic take was verified across two functions on Linux;
  physical Android recording remains to test.

## 0.1.0-alpha.95 — private preview · 2026-12-06

- **Hear bedtime tones as you choose them.** The Soft chime and Soft bell
  options play their samples even when bedtime cues are off. Preview tone
  replays the selection without scheduling anything.
- Samples use normal Android media volume and output; scheduled cues
  still use the notification channel and its settings. If media audio is
  muted, the chooser tells you. Physical phone audibility remains to test.


## 0.1.0-alpha.94 — private preview · 2026-12-06

- **Finish an official listen to mark its edition learned.** Original
  recordings and Smart Play both use the verified whole-track finish.
  Marking stays local and works with optional listen counts off.
- Starting, stopping early, or skipping unheard audio does not count.
  The exact edition updates immediately; manual mark and unmark remain.


## 0.1.0-alpha.93 — private preview · 2026-12-06

- **Combine daytime reality checks in one reminder.** Show every selected
  check or shuffle two or three distinct choices for each notification.
  One-check settings still work and reminder timing is unchanged.
- **Write your own check.** Add a name and instruction, then select it
  alongside built-ins. Android gets a generic title when private details
  are hidden on the lock screen. Custom wording stays on-device.
- The offline practice guide explains the new controls. Bedtime cues and
  one-time dream tones are unchanged. Actual notification delivery and
  lock-screen rendering still need physical Android testing.

## 0.1.0-alpha.92 — private preview · 2026-12-06

- **Set optional bedtime cues on Android.** Choose a quiet tone, overnight
  window, interval, and nightly maximum, and optionally pair it with a
  reality check such as Personal totem. The feature starts off and does
  not use health data or detect sleep.

- Cross-midnight scheduling and caps passed automated checks. Overnight
  notifications and audio still need physical Android testing.

## 0.1.0-alpha.91 — private preview · 2026-12-06

- **More reality checks and ways to remember them.** The picker adds finger
  through palm, finger stretch, nose pinch, clock, math, reflection and mental
  floating checks. The practice page and offline guide explain using odd
  moments, roof cues and recurring nightmares as prompts.

- Retains the previous reminder timing, with the new chosen instruction
  in Android. Actual phone notification delivery still needs testing.

## 0.1.0-alpha.90 — private preview · 2026-12-06

- **Choose what a reality-check reminder asks you to do.** Play → Reality
  checks opens practice cards. On Android, pick a check type and preview
  its notification before saving your schedule. Other reminder types are
  unchanged.

- **Open the right offline help from the screen you’re using.** The help
  icon opens practical steps for playback, Smart Play, Library, trim,
  custom sessions, recording, practice, reminders, and backups. Back returns
  to the same screen without changing settings or starting playback.


- **Join the official OCF Discord.** Settings → About OCF and the
  contribution page offer the official invite, with an offline copy option.

- **Get an optional Android alert when a backup is ready to review.**
  Turn it on before opening the backup. Tapping the alert opens the
  review, not the restore action. If Android stops preparation before
  it finishes, reopen the original file to retry.

- **Find the app source and contribution links.** Settings → About OCF
  includes links to the public repository and issue tracker. Open a
  link in your browser or copy it to share later.

- **Official sound beds for custom sessions.** Choose narration-free
  Farfield Focus beds in an editable personal template or a timeline block.
  A verified download stays in Library for offline use; local imports
  still work. Longer blocks can loop the stereo bed without new downloads.

- **Reorder My Morning with visible arrows.** Move cues and affirmations
  up or down directly on each row.
- **Pinch and pan to trim audio.** Zoom around your fingers on the
  waveform or spectrogram and drag the visible region without moving
  the cut markers or playhead. Zoom buttons still work.

- **Arrange morning affirmations.** Add personal or library lines from
  Edit morning routine, move them into order, and remove a line without
  deleting or unfavoriting it. Native app backups keep the chosen order.

- **Read saved affirmations in My Morning.** Favorites from your website
  backup, including custom lines, appear next to your morning cues and saved
  audio. Favorite a line in Affirmations to add it without importing again.

- **Return to an Android backup review.** After the app finishes checking
  a backup, it keeps the review in private storage. Open Settings →
  App backup and restore to recheck it after reopening the app.
  Nothing is restored until you choose **Restore reviewed data**.

- Offline navigation and the Reality checks practice page passed on Linux.
  Android package checks passed; actual notification delivery is still
  awaiting a phone test.

## 0.1.0-alpha.89 — private preview · 2026-12-06

- **Check your headphones before listening.** Play → Check left and right
  audio, Settings → Stereo check, and the in-app first-listen guide open
  the offline left and right tone buttons. Nothing plays until you tap.

- Measured separate left/right output on the packaged Linux app. Android
  package checks passed; this preview is not a Google Play release.

## 0.1.0-alpha.88 — private preview · 2026-12-06

- **Listening help now starts with the app.** Find the native Smart Play
  controls, offline listening and custom session steps without opening a
  browser. Website Smart Play is a separate reference.

- Verified native Smart Play help search and actual Browse navigation on the
  installed Linux package. Android package checks passed; no Play upload.

## 0.1.0-alpha.87 — private preview · 2026-12-06

- **Find website Smart Play help offline.** Settings → Listening help explains
  the website’s guidance choices, why options differ, and how to return to
  the original recording. The guide labels those controls as website-only.

- Verified offline help search and navigation on the exact Linux preview.
  Android package checks passed; no phone test or Google Play upload.

## 0.1.0-alpha.86 — private preview · 2026-12-06

- **Read and search listening help offline.** Settings → Listening help
  includes Start Here, How OCF Works, and the Glossary and FAQ from the
  public website, with the original source links. Screen readers can
  identify both Back controls, and returning to search keeps the query.

- The offline guide flow and stereo playback were checked on the exact
  Linux preview. Android package checks passed; this build has not been
  tested on a phone or uploaded to Google Play.

## 0.1.0-alpha.77 — private preview · 2026-12-05

- **Open audio to trim on Android.** Fixed a file-picker path mismatch
  that could return to Library without opening the trim editor. A failed
  open now shows a message without scrolling to the end of Library.

## 0.1.0-alpha.76 — private preview · 2026-12-05

- **Choose both OCF and Original Human Plus cues in My Morning.** Search
  the same public guide choices as the website offline, while keeping
  their sources and wording separate.

## 0.1.0-alpha.75 — private preview · 2026-12-05

- **Edit imported practice items in the app.** Reorder or remove morning
  cues, add or edit personal cues, and make an editable copy of published
  affirmations. Imported personal affirmations are editable under My
  affirmations; favorites can be added or removed locally.

## 0.1.0-alpha.74 — prepared Android bundle · 2026-12-05

- **Read the Android privacy policy offline.** Open Settings → About OCF
  to see what the app keeps on your device and when it connects online.
- Android app-private data is explicitly excluded from automatic backups
  and setup transfers. In-app, user-chosen backups still work.

## 0.1.0-alpha.73 — private preview · 2026-12-05

- **Record an affirmation track.** Record your own words or choose an
  existing affirmation recording, optionally add a local background bed,
  then set levels, preview, and save a named session. If you start from a
  personal affirmation, its wording can stay on screen as a reading prompt.
- **Pin only what you choose in My Morning.** Add particular recorded
  affirmation tracks, saved mixes, or custom timelines. Tap one to play
  it in the regular player. Removing a shortcut leaves its saved session
  and recordings intact. Nothing is auto-pinned or played in sequence.
- Named saves leave the current mixer or timeline draft alone. Native
  app backup preserves the selected pins and local audio references.

## 0.1.0-alpha.72 — private preview · 2026-12-05

- **Filter and sort affirmations.** Choose a category and sort by category,
  A–Z, Z–A or the recommended order. Search and the Favorites and My
  affirmations views work with those choices.
- **Write your own affirmations.** In Play → Affirmations, add a personal
  line and choose its category. Use its menu to edit or explicitly delete
  it. New lines use the same local library and app backup as imported ones.
- Recorded tracks and selected My Morning playback shortcuts are separate
  follow-ups and are not included in this preview.

## 0.1.0-alpha.71 — private preview · 2026-12-05

- **Affirmations and My Morning in Play.** Read the offline affirmation
  collection, search it, and view imported favorites and your own lines.
  My Morning shows the cues from your website backup in their saved order.
- **Optional practice reminders on Android.** Set separate daily times
  for Affirmations and My Morning, or choose hourly or random reality
  checks inside your daytime window. A late reality check does not fire
  after the window closes. Notification taps are designed to open the
  matching app page, not start a session.
- **One-time dream tone.** Choose a date, time and sound (device tone,
  Soft chime or Soft bell). The notification does not loop or need to
  be dismissed to stop its sound. Android sound and notification
  settings still apply. The app doesn't access sleep data.
- The exact Linux preview was tested with a browser backup and offline
  playback. Both Android packages include the two custom sounds; phone
  notification taps, locked-screen sound and alarm timing still need testing.

## 0.1.0-alpha.70 — private preview · 2026-12-05

- **Import a whole OCF website backup at once.** Settings → Import website
  backup accepts the combined site/audio, Smart Play and saved-items file,
  as well as older one-section files. Preview what will be added before
  confirming. Importing again does not duplicate entries or automatically
  change native playback settings.
- Exact Linux file-picker and repeat-import tests passed; the Android
  picker still needs a phone check.

## 0.1.0-alpha.69 — private preview · 2026-12-05

- **Surprise me** in Browse Official opens a session from the results
  matching your search and filters. It does not start audio.
- A separate, signed Google Play Closed Alpha bundle was prepared. It
  is not evidence of a Play upload, review or rollout.

## 0.1.0-alpha.68 — private preview · 2026-12-05

- If the app cannot safely complete recovery from an interrupted backup
  restore, it explains how to protect the backup and existing files
  instead of showing only a generic storage error. It does not offer a reset.

## 0.1.0-alpha.67 — private preview · 2026-12-05

- **App backup and restore** in Settings saves an external backup file
  and previews its contents before restore. It can carry saved sessions
  and reusable recordings without requiring cloud storage. Conflicting
  existing files are kept. Official audio downloads and temporary caches
  are not included.
- Linux export, cancellation, restore and repeat-import were verified.
  Android file providers and cross-package migration remain unverified.
  Don't uninstall the preview to test migration without an external backup
  you have checked.

## 0.1.0-alpha.66 — private preview · 2026-12-05

- Browse Official filters by **Learned, Not learned, To do and Favorites**.
  Learn marks apply to a specific recording edition; they don't mark a
  newer recording as already learned.
- **Count completed listens** is optional and device-local. It counts
  completed original recordings, not a seek to the end or an early stop.

## 0.1.0-alpha.65 — private preview · 2026-12-04

- Setting OCF volume to 0% now mutes both channels without changing
  the phone's media volume. Turning it back up keeps the same track.
