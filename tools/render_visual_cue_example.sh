#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Render the synthetic data-only cue example using the actual Flutter scene.
# Requires existing Flutter SDK and FFmpeg. No network, no audio, no overwrite.
set -euo pipefail
[[ $# == 1 ]] || { echo "Usage: $0 NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
out=$1
[[ ! -e $out ]] || { echo "Output must not exist" >&2; exit 2; }
mkdir -p "$out"
out=$(realpath "$out")
mkdir "$out/frames"
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
flutter_bin=${FLUTTER_BIN:-flutter}
OCF_CUE_EXPORT_DIR="$out/frames" "$flutter_bin" test --no-pub --concurrency=1 test/visual_scene_export_test.dart
ffmpeg -hide_banner -loglevel error -n -threads 1 -framerate 24 -i "$out/frames/frame%04d.png" \
  -c:v libx264 -threads 1 -crf 20 -pix_fmt yuv420p -movflags +faststart -an "$out/visual-cue-example.mp4"
ffprobe -v error -show_entries stream=codec_name,codec_type,width,height,avg_frame_rate,nb_frames:format=duration,size \
  -of json "$out/visual-cue-example.mp4" > "$out/ffprobe.json"
sha256sum "$out/visual-cue-example.mp4" > "$out/SHA256SUMS"
# Frames retained for exact verification. Remove only this named generated
# sequence after checking the exported video; caller chooses retention.
