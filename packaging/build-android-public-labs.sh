#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Unsigned direct GitHub Labs APK from exact disposable source. No key reads.
set -euo pipefail
[[ $# == 6 && $2 =~ ^0[.]1[.]0-labs[.]([1-9][0-9]{0,8})$ && $4 =~ ^[a-f0-9]{40}$ ]] || {
  echo 'Usage: build-android-public-labs.sh VERIFIED_RENDERER_STAGE VERSION EXACT_LOCALE_PAYLOAD SOURCE_SHA arm64|x64 EXPECTED_VERSION_CODE' >&2
  exit 2
}
: "${ANDROID_HOME:?}" "${FLUTTER_SDK:?}" "${GRADLE_BIN:?}" "${SOURCE_DATE_EPOCH:?}"
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
stage=$(realpath -e -- "$1")
version=$2
build=$((5000 + ${version##*.}))
[[ $build -ge 5013 && $6 == "$build" ]]
locale_payload=$(realpath -e -- "$3")
revision=$4
[[ ! -e $root/.git && ! -L $root/.git ]]
# The source changelog is the same file Flutter bundles for the installed app.
python3 "$root/packaging/bundled_changelog.py" "$version" "$root/CHANGELOG.md"
if [[ $build -ge 5025 ]]; then python3 "$root/packaging/check-labs-reviewed-notes.py" "$root" "$version"; fi
if [[ $build -ge 5028 ]]; then
  python3 "$root/packaging/check-labs-public-release-notes.py" --root "$root" --tag "v$version" --source "$revision" --render >/dev/null
fi
case $5 in
    arm64) platform=android-arm64; abis=(arm64-v8a) ;;
    x64) platform=android-x64; abis=(x86_64) ;;
    *) exit 2 ;;
esac
[[ $(git -C "$FLUTTER_SDK" rev-parse HEAD) = ae9b586f34a8443573f82ef57c3bf914a908cbf7 ]]
[[ $("$GRADLE_BIN" --version) == *'Gradle 9.5.0'* ]]
(cd "$stage" && sha256sum --strict -c SHA256SUMS.txt)
engine_args=()
if [[ $build -ge 5026 ]]; then engine_args=(--require-visual-mix); fi
for abi in "${abis[@]}"; do
  python3 "$root/packaging/check_android_visual_labs_engine.py" "$stage/libs/$abi/libocf_engine.so" "${engine_args[@]}"
done
export OCF_LABS_NATIVE_LIBS="$stage/libs" OCF_PROJECTM_NOTICES="$stage/assets"
export CI=true FLUTTER_SUPPRESS_ANALYTICS=true
unset OCF_ANDROID_SIGNING_DIR OCF_ANDROID_DIRECT_GITHUB_INSTALL
cd "$root"
locale_args=()
digest=
if [[ -n $locale_payload ]]; then
  digest=$(PYTHONDONTWRITEBYTECODE=1 python3 packaging/register-regular-locale-payload.py \
    "$root" "$locale_payload" --channel private-labs --app-revision "$revision" \
    --version-name "$version" --version-code "$build")
  [[ $digest =~ ^[a-f0-9]{64}$ ]]
  PYTHONDONTWRITEBYTECODE=1 python3 packaging/stage-android-notification-copy.py \
    "$root" private-labs "$revision" "$version" "$build" "$digest"
  locale_args=("-Pocf-regular-locale-channel=private-labs" "-Pocf-regular-locale-receipt-sha256=$digest" "-Pocf-regular-locale-app-revision=$revision")
fi
python3 "$root/packaging/check-lightweight-assets.py" "$root" --stage
lock=$(sha256sum pubspec.lock)
"$FLUTTER_SDK/bin/flutter" pub get --offline --enforce-lockfile
[[ $(sha256sum pubspec.lock) == "$lock" ]]
printf 'flutter.sdk=%s\nsdk.dir=%s\nflutter.buildMode=release\nflutter.versionName=%s\nflutter.versionCode=%s\n' "$FLUTTER_SDK" "$ANDROID_HOME" "$version" "$build" >android/local.properties
encode() { printf '%s' "$1" | base64 -w0; }
defines="$(encode OCF_PRIVATE_LABS=true),$(encode OCF_LABS_ORIGINAL_MOTION=true),$(encode OCF_LABS_MEASURED_ANALYSIS=true),$(encode OCF_EXPERIMENTAL_VISUAL_SOURCES=true),$(encode OCF_VISUAL_PRACTICE_LABS=true)"
if [[ -n $locale_payload ]]; then defines+=",$(encode OCF_REGULAR_LOCALE_PAYLOAD=true)"; fi
stillwater_args=()
if [[ -f "$root/android/app/src/stillwater/assets/stillwater/index.html" ]]; then
  defines+=",$(encode OCF_STILLWATER_LABS=true)"
  stillwater_args=(-Pocf-stillwater-labs=true)
fi

(cd android && "$GRADLE_BIN" --offline --no-daemon --no-build-cache --max-workers=2 \
  -Pocf-labs-unsigned=true -Pocf-github-labs-installer=true -Pdisable-abi-filtering=true "-Ptarget-platform=$platform" \
  "-Pdart-defines=$defines" "${locale_args[@]}" "${stillwater_args[@]}" :app:assembleRelease)
apk="$root/build/app/outputs/flutter-apk/app-release.apk"
python3 "$root/packaging/bundled_changelog.py" "$version" "$apk" --member assets/flutter_assets/CHANGELOG.md
if [[ $build -ge 5025 ]]; then python3 "$root/packaging/check-labs-reviewed-notes.py" "$root" "$version" --apk "$apk"; fi
python3 - "$root/CHANGELOG.md" "$apk" <<'PYCHANGELOG'
from pathlib import Path
from zipfile import ZipFile
import sys
with ZipFile(sys.argv[2]) as archive:
    if archive.read("assets/flutter_assets/CHANGELOG.md") != Path(sys.argv[1]).read_bytes():
        raise SystemExit("Bundled changelog differs from source")
PYCHANGELOG
tools="$ANDROID_HOME/build-tools/36.0.0"
analyzer=${APKANALYZER:-"$ANDROID_HOME/cmdline-tools/latest/bin/apkanalyzer"}
verify=$(mktemp -d)
trap 'rm -rf -- "$verify"' EXIT
"$analyzer" manifest print "$apk" >"$verify/manifest.xml"
python3 "$root/packaging/check-android-installer-manifest.py" --channel github-labs "$verify/manifest.xml"
badging=$("$tools/aapt2" dump badging "$apk")
grep -Fx "application-label:'OCF Labs'" <<<"$badging"
grep -F "versionCode='$build' versionName='$version'" <<<"$badging"
grep -Fx "targetSdkVersion:'36'" <<<"$badging"
"$tools/zipalign" -c -P 16 4 "$apk"
if "$tools/apksigner" verify "$apk" >/dev/null 2>&1; then echo 'Unexpected signature' >&2; exit 1; fi
python3 - "$apk" "$stage" "$verify" "${abis[@]}" <<'PY'
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import re, sys
apk, stage, out, *expected_abis = sys.argv[1:]
expected = {'libapp.so','libflutter.so','libocf_engine.so','libocf_labs_projectm.so','libprojectM-4.so','libc++_shared.so'}
with ZipFile(apk) as z:
    names = z.namelist()
    assert len(names) == len(set(names)) and z.testzip() is None
    assert not any(PurePosixPath(p).suffix.lower() in {'.milk','.zip','.p12','.jks','.keystore','.pem','.ocfbackup'} for p in names)
    libs = {}
    for name in names:
        m = re.fullmatch(r'lib/([^/]+)/(lib[-+._\w]+\.so)',name)
        if m:
            abi, lib = m.groups()
            libs.setdefault(abi,set()).add(lib)
            if lib == 'libocf_engine.so':
                file = Path(out,abi,lib)
                file.parent.mkdir(exist_ok=True)
                file.write_bytes(z.read(name))
    assert set(libs) == set(expected_abis) and all(expected <= values for values in libs.values())
    for notice in (Path(stage)/'assets/ocf-eyes-open-notices').iterdir():
        assert z.read('assets/ocf-eyes-open-notices/'+notice.name) == notice.read_bytes()
PY
for abi in "${abis[@]}"; do
  python3 "$root/packaging/check_android_visual_labs_engine.py" "$verify/$abi/libocf_engine.so" "${engine_args[@]}"
done
if [[ ${#stillwater_args[@]} != 0 ]]; then
  python3 "$root/packaging/check-stillwater-assets.py" "$root" "$apk" --expect-present
else
  python3 "$root/packaging/check-stillwater-assets.py" "$root" "$apk"
fi
python3 "$root/packaging/check-lightweight-assets.py" "$root" "$apk" --expect-present
sha256sum "$apk"
if [[ -n $locale_payload ]]; then
  bash "$root/packaging/check-regular-android-package.sh" "$root" "$apk" apk private-labs "$revision" "$version" "$build" "$digest"
  mapfile -t configs < <(find "$root/build/app" -type f -name BuildConfig.java -exec grep -lFx 'package org.ocfproject.ocf.preview;' {} +)
  [[ ${#configs[@]} == 1 ]]
  grep -F 'OCF_DIRECT_GITHUB_LABS = true;' "${configs[0]}"
  grep -F 'OCF_DIRECT_GITHUB_PREVIEW = false;' "${configs[0]}"
fi
echo 'UNSIGNED_PUBLIC_VISUAL_LABS_PASS'
