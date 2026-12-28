#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# The JSON implementation must be real (android.jar itself has stub methods).
# Pinned local inputs; no network, signer, device or release operation.
set -euo pipefail
: "${ANDROID_JAR:?Path to Android SDK platforms/android-36/android.jar}"
: "${KOTLIN_LIB:?Path to pinned Gradle 9.5.0 lib directory}"
: "${JSON_JAR:?Path to org.json json-20240303.jar}"
[[ $(sha256sum "$JSON_JAR"|cut -d' ' -f1) == 3cf6cd6892e32e2b4c1c39e0f52f5248a2f5b37646fdfbb79a66b46b618414ed ]]
mapfile -t stdlib < <(find "$KOTLIN_LIB" -maxdepth 1 -name 'kotlin-stdlib-*.jar')
[[ ${#stdlib[@]} == 1 ]]
root=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
java -cp "$KOTLIN_LIB/*" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler -no-stdlib -no-reflect   -classpath "$ANDROID_JAR:$JSON_JAR:${stdlib[0]}" -d "$scratch/validator.jar"   "$root/android/app/src/stillwater/kotlin/org/ocfproject/ocf/preview/LightBoxLocalDesign.kt"   "$root/packaging/test/AndroidLightBoxLocalDesignTest.kt"
java -cp "$scratch/validator.jar:$JSON_JAR:$ANDROID_JAR:${stdlib[0]}"   org.ocfproject.ocf.preview.AndroidLightBoxLocalDesignTestKt

java -cp "$KOTLIN_LIB/*" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler -no-stdlib -no-reflect \
  -classpath "${stdlib[0]}" -d "$scratch/title.jar" \
  "$root/android/app/src/stillwater/kotlin/org/ocfproject/ocf/preview/LightBoxDocumentTitle.kt" \
  "$root/packaging/test/AndroidLightBoxDocumentTitleTest.kt"
mkdir "$scratch/viewers"
java -cp "$scratch/title.jar:${stdlib[0]}" org.ocfproject.ocf.preview.AndroidLightBoxDocumentTitleTestKt \
  "$root/android/app/src/stillwater/assets/stillwater-light-box/index.html" \
  "$root/android/app/src/stillwater/assets/stillwater/index.html" "$scratch/viewers"
# Optional offline browser check using existing local Playwright; never fetch.
if [[ ${OCF_VERIFY_LIGHT_BOX_TITLE_BROWSER:-0} == 1 ]]; then
    node "$root/tools/light-box/test_title_accessibility.cjs" "$scratch/viewers"
fi
