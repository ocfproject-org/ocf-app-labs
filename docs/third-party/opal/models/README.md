# OCF Opal models

Open seated.glb, standing.glb or supine.glb in a glTF 2.0 viewer or Blender. These are three independently sculpted poses derived from the OCF Stillwater kit. Each has four meshes and 63 named attachment points in metres. Poses are static with no rig. Orbit, field, marker and lighting motion are supplied by the player. Preserve vertex colors and child nodes during export.

Use anchors.json to place the seven centers, body-map regions, palm effects, Energy Ball and REBAL. The pose frame gives the local up, left and forward axes. In the supine pose use its existing frame directly. Each chakra provides both an internal position and an external display point for the light. Use the display point for a visible marker and the axis for a vortex.

## Example

For a seated Heart practice, load seated.glb and locate chakra-heart. Use poses.seated.points.chakra-heart.display from anchors.json to place a glow. Enable the sole chakra-heart vortex to examine it from the side. The companion OCF-Opal-3D.html includes the matching lighting and field effects and runs offline in a WebGL browser.

The GLBs include the base surface colors. The custom lighting in the OCF viewer adds glancing highlights and small flecks. A generic glTF viewer will use its own lighting. The OCF Labs project license applies.
