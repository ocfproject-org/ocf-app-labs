# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "check-android-installer-manifest.py"
spec = importlib.util.spec_from_file_location("verify_manifest", SCRIPT)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)

PREVIEW = """<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/>
  <queries><intent><action android:name="android.intent.action.INSTALL_PACKAGE"/></intent>
  <intent><action android:name="android.settings.MANAGE_UNKNOWN_APP_SOURCES"/><data android:scheme="package"/></intent></queries>
  <application>
    <provider android:name="org.ocfproject.ocf.preview.PreviewUpdateProvider"
        android:authorities="org.ocfproject.ocf.preview.preview-update"
        android:exported="false" android:grantUriPermissions="true"/>
  </application>"""


class InstallerManifestTest(unittest.TestCase):
    def check(self, channel, contents, *, code=None, historical=None):
        with tempfile.TemporaryDirectory(prefix="ocf-installer-manifest-") as root:
            path = Path(root) / "AndroidManifest.xml"
            package = verifier.PACKAGES[channel]
            path.write_text(
                f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
                f'package="{package}"' + (f' android:versionCode="{code}"' if code is not None else "") +
                f'>{contents}</manifest>', encoding="utf-8",
            )
            verifier.check(path, channel, historical_labs_predecessor_code=historical)

    def test_exact_github_preview_is_accepted(self):
        self.check("github-preview", PREVIEW)

    def test_default_and_store_and_labs_exclude_capability(self):
        for channel in ("play", "fdroid", "labs", "preview"):
            with self.subTest(channel=channel):
                self.check(channel, "<application/>")
                with self.assertRaises(ValueError):
                    self.check(channel, PREVIEW)

    def test_only_explicit_public_labs_installer_is_admitted(self):
        exact = PREVIEW.replace("org.ocfproject.ocf.preview.preview-update",
                                "org.ocfproject.ocf.labs.preview-update")
        self.check("github-labs", exact)
        for channel in ("github-preview", "labs", "play", "fdroid", "preview"):
            with self.assertRaises(ValueError):
                self.check(channel, exact)
        with self.assertRaises(ValueError):
            self.check("github-labs", PREVIEW)

    def test_permission_settings_query_is_exactly_scoped_and_direct_only(self):
        with self.assertRaises(ValueError):
            self.check("github-preview", PREVIEW.replace('<data android:scheme="package"/>', ''))
        query = '<queries><intent><action android:name="android.settings.MANAGE_UNKNOWN_APP_SOURCES"/><data android:scheme="package"/></intent></queries>'
        for channel in ("play", "fdroid", "labs", "preview"):
            with self.assertRaises(ValueError):
                self.check(channel, query + '<application/>')

    def test_exact_historical_public_labs_predecessors_only(self):
        labs = PREVIEW.replace("org.ocfproject.ocf.preview.preview-update",
                               "org.ocfproject.ocf.labs.preview-update")
        legacy = labs.replace('<intent><action android:name="android.settings.MANAGE_UNKNOWN_APP_SOURCES"/><data android:scheme="package"/></intent>', '')
        for code in (5013, 5014):
            self.check("github-labs", legacy, code=code, historical=code)
            with self.assertRaises(ValueError):
                self.check("github-labs", legacy, code=code)
            with self.assertRaises(ValueError):
                self.check("github-labs", legacy, code=5015, historical=code)
            with self.assertRaises(ValueError):
                self.check("github-labs", labs, code=code, historical=code)
            with self.assertRaises(ValueError):
                self.check("github-labs", legacy.replace('exported="false"', 'exported="true"'), code=code, historical=code)
            for channel in ("github-preview","preview","play","fdroid","labs"):
                with self.assertRaises(ValueError):
                    self.check(channel, "<application/>", code=code, historical=code)
        with self.assertRaises(ValueError):
            self.check("github-labs", legacy, code=5015, historical=5015)

    def test_new_candidate_permission_query_cannot_be_missing_or_broadened(self):
        labs=PREVIEW.replace("org.ocfproject.ocf.preview.preview-update",
                             "org.ocfproject.ocf.labs.preview-update")
        self.check("github-labs",labs,code=5015)
        for invalid in (
            labs.replace('<data android:scheme="package"/>',''),
            labs.replace('android:scheme="package"','android:scheme="https"'),
            labs.replace('<data android:scheme="package"/>','<data android:scheme="package"/><data android:scheme="https"/>'),
            labs.replace('<data android:scheme="package"/>','<action android:name="android.intent.action.VIEW"/><data android:scheme="package"/>'),
            labs.replace('<intent><action android:name="android.settings.MANAGE_UNKNOWN_APP_SOURCES"/><data android:scheme="package"/></intent>',''),
        ):
            with self.assertRaises(ValueError):
                self.check("github-labs",invalid,code=5015)

    def test_exported_provider_is_never_accepted(self):
        with self.assertRaises(ValueError):
            self.check("github-preview", PREVIEW.replace('exported="false"', 'exported="true"'))

    def test_silent_install_permission_is_never_accepted(self):
        with self.assertRaises(ValueError):
            self.check(
                "github-preview",
                PREVIEW + '<uses-permission android:name="android.permission.INSTALL_PACKAGES"/>',
            )

    def test_other_install_provider_authority_is_rejected(self):
        with self.assertRaises(ValueError):
            self.check("github-preview", PREVIEW.replace(".preview-update", ".broad-sharing"))


if __name__ == "__main__":
    unittest.main()
