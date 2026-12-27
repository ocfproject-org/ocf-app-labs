# Stillwater • Expectations update for Android Labs

Add the thirteenth optional symbol to the existing Conversion Box. Keep the first twelve IDs unchanged. Its ID is **expectations** and its editable label is **Expectations**. The question mark is modeled inside a translucent blue orb with a gold foot. Concerns keeps its original freestanding question mark. The separate Focus flight, audio and default guided selection are unchanged.

The outer handoff contains an Android source patch and its updated source files. Apply the patch against the matching Labs revision or rebase the changes onto the current integration. Rebuild the admitted HTML and receipt with the supplied inner archive. Keep this Labs-only. Never include the review, movie, GLBs, Blender project or ZIPs in the app assets.

1. The view loads the new geometry from models/tokens.glb. For native inspection the independent version is models/symbols/expectations.glb. Enable alpha blending and emissive materials. The player draws the glass after the opaque scene and projects a soft glow around the luminous question mark.
2. The selection tray holds 13 at once in rows of four, four and five. It supports 12 additional personal objects in the catalog. With 13 selections the host reports 16 phases, including open, close and rest.
3. Version 1 designs contain the original 12 required built-ins, then up to 12 custom items. During import the player inserts Expectations at zero-based position 12. Existing selected indices of 12 or higher shift by one. New exports are version 2, with 13 built-ins and up to 12 custom items. The Android validator checks either layout before JS migrates it. Do not migrate twice or overwrite an original file during import. Retain the user's labels, tints, selection order, textures and personal images.
4. Test preview, manual placement, guided playback, dark and light skins, a full tray, a full catalog and a saved v1 design with a personal image at index 12. Verify the private save, restore, Android picker, process restart, rotation, full screen and background audio. Confirm localized text in English, Spanish, Portuguese, French and Chinese. Check that regular app builds still exclude Labs assets.
5. Include Text object and the Personalize editor. Test a Card marked Friday deadline with the label Work, duplicate with a second inscription, and save and restore both. Select an optional suggested word, change its shape, and try text over an image. Verify that the soft keyboard leaves the input reachable. Keep all words, pictures and labels local. No analytics or diagnostic logging of personal content.
6. The ten reusable shapes and fourteen optional phrases ship in the viewer. Additional records go in src/templates.json. Use OCFVisual.templates() to enumerate localized shape IDs and names. Version 2 personal records optionally carry shape and inscription. Keep the original glyph and image fields. A viewer with no matching template renders a card and retains the future ID.
7. Please report the tested Labs build, installation link and exact navigation path when available. Suggestions at the end of the accompanying review are separate future ideas.

## Example

The following call displays Expectations above the open chest in the standalone viewer. The host can seek through its existing cue positions with the same ID.

```js
const player = window.OCFVisual;
player.motion(false);
player.box(["expectations"], 0.38);
player.duration(90);
player.play();
```

Keep host-controlled timing for embedded sessions. For the complete standalone demo, append #expectations to the built viewer URL or name the file OCF-Expectations.html. The glTF shell and emissive center work independently of the HTML. Exact real-time reflections and halo depend on the supplied shader.
