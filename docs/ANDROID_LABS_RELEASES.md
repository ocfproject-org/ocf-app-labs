# Experimental Android Labs releases

**OCF Labs is an experimental, even more bleeding-edge build than OCF
Preview. Features may be incomplete, unstable, or change. Use the regular
[OCF Preview](https://github.com/ocfproject-org/ocf-app/releases) for ordinary
use.** Back up your local data before updating. Labs and Preview can be
installed side by side; do not uninstall another edition to install Labs.
Never interpret the visual-practice illustrations as medical claims.

## Dedicated public GitHub release channel

The current public channel uses the separate source/release repository
`ocfproject-org/ocf-app-labs`. This is a separate edition, not the Google Play
or F-Droid package. Its tags are `v0.1.0-labs.N`, with signed Android code
`5000 + N`, package `org.ocfproject.ocf.labs` and label **OCF Labs**. Every
release is marked **Pre-release**, not GitHub Latest. Its Android packages use
one ABI per APK (`ocf-labs_0.1.0-labs.N_android_arm64.apk`, optionally
`_x64.apk` when that distinct build has passed verification).

The separate repository is essential, not cosmetic. Installed ordinary
Android Preview looks through a bounded twenty-release inventory, Windows
through ten, and the Linux notice has a five-release inventory. Posting
rapid Labs prereleases in the same inventory could hide ordinary updates
from older clients, even when all tag parsers reject Labs tags. Keep the
existing ordinary repository, release history, tag allocator, installer
links and update permissions unchanged. The dedicated repo must contain
the exact auditable source pointed to by its tags, including normal source
ancestry and all asset license notices. Do not enable copied ordinary
release or Store workflows in this repo; use read-only source verification
or separately reviewed dedicated workflows only.

The historical signed ARM64 .12 is the bootstrap lineage. It has the
historical certificate and exact SHA-256
`3a3f788d2e898839b2f88e4020c573cf7566d77e2d79650ae82cbbb6a77dea33`,
code 5012 and exact source
`4913f4c47fb46814584d4000334f3a791c32316f`. It contains **no updater**, and
must never be described as a self-updating build. If archived publicly after
source/share audit, label .12 as legacy manual-only, omit the update receipt,
and require a one-time manual in-place install of the first compatible
public Labs build. Prefer the first verified self-updating build for new
testers, since .12 was a private handoff with incomplete physical and
large-text acceptance. Public Labs began with .13; [Labs .15](https://github.com/ocfproject-org/ocf-app-labs/releases/tag/v0.1.0-labs.15) is now a verified signed ARM64 prerelease (5015). Earlier .12 remains legacy manual-only. No x64 APK or store edition has been released.

## Specific release notes on every Labs build

For each new public Labs version, give its own changelog chapter accurate,
reviewed descriptions of changes under **New features**, **Fixes**,
**Installation and updates**, or **Language updates**. Distinguish
product changes from distribution changes and keep verification caveats
separate. Generic maintenance placeholders or a verification-only chapter
are not release notes. The public Labs build verifies the exact version
chapter before compilation and again in the final APK; the existing source
and APK changelog byte comparison remains mandatory. Source CI tests that
stale, duplicated, generic or verification-only notes cannot pass. From .28,
source admission also verifies that reviewed notes can render in the
installed strict public update-reader grammar. Do not rewrite older signed
release history. The .27 public body needed a metadata-only formatting
correction: its original four feature bullets and full verification/install
prose were retained, with the exact header, warning, heading and source
boundary restored. The signed APK, update receipt and tag did not change.

## Verified .15 baseline and updater evidence

The exact .15 source is `f80a875ffb7aa657bf0796f5d1313a739fafac79` and its
published signed ARM64 APK SHA-256 is
`cb61cdd7c23eff4c22f92316d7b98904abbac9f8a0ec47454ab66ea282532e79`.
The previous .14 public APK updated through its real in-app release offer on
an isolated API 36 guest: permission denial left .14 untouched; explicit
permission grant, a fresh download tap, and Android installer confirmation
installed exact .15 bytes with the same app identity and saved appearance.
Afterward, both Stillwater and Energy Bar opened offline. This proves the
**.14 updater → .15** path; a genuine later signed offer must exercise the
new .15 permission CTA end to end. The .15 current manifest and focused
widget checks passed. Physical Android testing, performance, and any future
x64 package are separate. For current visual practice controls and captures,
see the [Labs user guide](LABS_USER_GUIDE.md).

## In-app updates

In an opted-in signed Labs Android release, open **Settings → About OCF →
App updates**. It includes the bleeding-edge warning and a link to ordinary
Preview. **Check now** needs internet and works even with both automatic
switches disabled. Automatic checking and notices remain separate opt-in
settings, only while the app is foregrounded. The package queries only the
dedicated public Labs repository, rejects normal Preview/Play/other repos,
drafts, non-prereleases, unrelated tags, wrong digest, incompatible ABI or
SDK, and code/tag mismatch. An exact per-version note, if available, appears
in the update dialog; the release history link points to the Labs repository.

**Download verified update** uses the normal hardened download path with
a matching package, ABI, newer exact code, archive metadata, native library
inventory and fixed historical signer, plus APK byte count and SHA-256
verification. Android must approve the install source and requires user
confirmation. The offer checks permission without opening Settings. If the
source is not approved, **Open Android install settings** is the primary
action, alongside **Check permission again** and the manual APK alternative.
Use the Android per-app permission screen and return to OCF. A read-only
recheck after return (or the explicit recheck button on devices without a
complete lifecycle transition) enables a fresh **Download verified update**
tap only after a grant. No Settings or installer launches automatically.
The scoped query exposes only the system unknown-app-source Settings handler;
other channels have no installer permission, provider or query.
If Android declines or cannot hand off installation, on Android 10 or later
**Save verified APK to Downloads** verifies the archive, copies it and reads
back the saved file before publishing. Open Downloads in Files and manually
request installation. Android still owns confirmation; older Android versions
can use the exact GitHub release manually. Never uninstall on an update
error, because doing so can remove settings and saved content.

Private development Labs without the explicit
`ocf-github-labs-installer` flag retain no updater capability. Neither Play
nor F-Droid nor non-GitHub Preview receives this permission.

## Source and release gates (before any public upload)

1. Begin with the exact previous signed APK and its retained digest, actual
   package version and immutable tag/source. The first predecessor is .12;
   later predecessors must have a verified public release readback and the
   same historical signer. Review the next source relative to the ordinary
   release and previous Labs, including every intervening commit, approved
   notices, and no private recordings, signing files, user data, dumps or
   local build artifacts. Do not add ordinary releases/tags to the Labs repo.
2. Before freezing source, add the unique exact-version entry to the repository
   CHANGELOG.md with the same actual feature/fix bullets intended for the
   public release. Flutter bundles this file; the public unsigned build
   checks the version entry before compilation, then verifies the APK
   contains the byte-identical file. Missing, duplicated, or stale notes
   stop the build. Freeze source and the next monotonic version. Create one disposable
   source archive per ABI, verified pinned native renderer stage and exact
   locale payload. The internal `private-labs` locale receipt marker refers
   to the existing separate Labs namespace, not a promise of private
   distribution; the new independent installer marker governs public updates.
   The unsigned build recipe takes these source-bound inputs, never reads a
   signing credential and asserts the exact package, version, target SDK,
   renderer and native locale evidence:
   ```sh
   bash packaging/build-android-public-labs.sh VERIFIED_RENDERER_STAGE \
     0.1.0-labs.13 EXACT_LOCALE_PAYLOAD EXACT_SOURCE_SHA arm64 5013
   ```
3. Actual installed acceptance on a disposable guest, not the maintainer's
   device: upgrade historical .12 to .13 in place with the same signer and
   saved Labs settings; ordinary signed Preview remains separate, unchanged,
   and cannot offer Labs. Verify download, rejection of wrong-package/signer/
   ABI/hash/older code, permission denial, manual save + independent file
   readback, cancellation and explicit Android confirmation; follow up with
   a distinct newer signed test target to verify real .13 self-update.
   A synthetic/ephemeral QA signer may be used for a rehearsal with a clearly
   separate test-only build; it must not pass historical-signer public
   admission. Record ARM64 physical/guest capability truthfully.
4. Sign only the admitted exact unsigned artifact with the existing historical
   Labs/Preview distribution certificate. Retain exact unsigned/signed pairs,
   strip no payload and preserve v2/v3. Do not include signing material in
   source, logs, artifacts or the release.
5. Render the intended public body from the actual exact reviewed source
   (including its English and four translated chapter receipts). Put the
   real install steps and verification caveats after the exact source line
   in a separate footer file. The guarded renderer does not invent notes:
   ```sh
   python3 packaging/check-labs-public-release-notes.py --root . \
     --tag EXACT_LABS_TAG --source EXACT_SOURCE_SHA --render \
     --footer VERIFIED_INSTALL_AND_ACCEPTANCE_FOOTER.md > PUBLIC-NOTES.md
   python3 packaging/check-labs-public-release-notes.py --root . \
     --tag EXACT_LABS_TAG --source EXACT_SOURCE_SHA --body PUBLIC-NOTES.md
   ```
   Generate the update receipt **after** verifying signature, exact next
   version/ABI, alignment, exact unsigned payload, locale receipt, renderer
   and opt-in installer manifest. From .28 the intended exact public body
   is a required input before any receipt is emitted, and the signed English
   changelog and four locale packs are rechecked against reviewed source. The validator is read-only and emits only
   public metadata. The first expected update requires .12 as the previous
   retained APK; do not publish a receipt for .12 itself.
   ```sh
   python3 packaging/android-labs-update-receipt.py \
     --build-tools SDK/build-tools/36.0.0 --analyzer SDK/cmdline-tools/latest/bin/apkanalyzer \
     --tag EXACT_LABS_TAG --source EXACT_SOURCE_SHA \
     --locale-receipt-sha256 EXACT_LOCALE_SHA \
     --previous-tag EXACT_PREVIOUS_LABS_TAG --previous-sha256 EXACT_PREVIOUS_SHA \
     --previous RETAINED_PREVIOUS_LABS_APK \
     --public-notes PUBLIC-NOTES.md \
     --apk EXACT_SIGNED_LABS_APK --unsigned EXACT_UNSIGNED_APK \
     > OCF-ANDROID-LABS-UPDATE.json
   ```
   With two verified ABIs supply the matching ordered repeated `--apk` and
   `--unsigned` pairs. Keep exact checksums per APK.
6. Publish only after protected scope and source/asset/readback evidence:
   exact new tag pointing to exact source, prerelease draft (never latest),
   version-bound notes, tested APK(s), checksums. Before making the draft
   public, verify its actual returned JSON against the exact intended body:
   ```sh
   python3 packaging/check-labs-public-release-notes.py --root . \
     --tag EXACT_LABS_TAG --source EXACT_SOURCE_SHA --body PUBLIC-NOTES.md \
     --draft-json ACTUAL_DRAFT_RELEASE.json
   ```
   Read back each full artifact anonymously from GitHub and recheck length,
   hash, signer and package.
   The small `OCF-ANDROID-LABS-UPDATE.json` is attached last after the APKs
   and checksum bytes agree. Confirm the actual public response and the
   update receipt's GitHub digest, using the same constrained app parser.
   Require the exact actual anonymous public body readback before calling the
   release complete; compare all intended metadata including the footer:
   ```sh
   python3 packaging/check-labs-public-release-notes.py --root . \
     --tag EXACT_LABS_TAG --source EXACT_SOURCE_SHA --body PUBLIC-NOTES.md \
     --release-json ACTUAL_ANONYMOUS_PUBLIC_RELEASE.json
   ```
   Never mutate an existing tag, replace a previously delivered APK, or
   overwrite conflicting assets; investigate conflict rather than reusing
   the version. No sign or publication is performed by these recipes.

## Release-note convention

The first line must be the exact version, followed by the warning, actual
feature/fix bullets, and exact source line before the installation footer.
Before the source line use only the installed reader's supported headings
(New features, Fixes, Language updates, Installation and updates, Verification)
and single-line bullets within its existing 1024 UTF-16 code-unit limit.
A verification-only chapter is not sufficient; actual specific changes are
mandatory. Prefer full verification and install details after Source, where
the installed updater deliberately stops reading. Use the guarded renderer
above, not freehand headings or a differently worded summary. A simple
example:

```text
# OCF Labs 0.1.0-labs.13

Experimental Labs. Use regular OCF Preview for normal use.

## New features
- Separate Labs update channel with verified APK download and Files fallback.

Source: <40 lowercase hexadecimal source SHA>

## Installation
OCF Labs is experimental and may be unstable. For normal use install regular
OCF Preview from https://github.com/ocfproject-org/ocf-app/releases.
Install the APK matching your Android architecture. Back up your data before
upgrading; do not uninstall your current copy. No Google Play release.
```

The source can be shared independently of publication, but never represent
an untested source candidate or private delivery as an actual public release.
