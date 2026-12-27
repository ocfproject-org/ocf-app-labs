# SPDX-License-Identifier: Apache-2.0
import importlib
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
gate = importlib.import_module("check-lightweight-assets")
SOURCE = Path(__file__).resolve().parents[2]


class LightweightAdmissionTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name) / "source"
        for relative in (*gate.ASSETS, "docs/third-party/opal/receipt.json", "pubspec.yaml"):
            dst = self.root / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / relative, dst)

    def test_exact_manifest_stage_in_disposable_source_only(self):
        before = (self.root / "pubspec.yaml").read_text()
        gate.stage(self.root)
        after = (self.root / "pubspec.yaml").read_text()
        predicted = before
        for relative in gate.ASSETS:
            predicted = predicted.replace(
                f"    - path: {relative}\n      flavors:\n        - {gate.FLAVOR}\n",
                f"    - {relative}\n",
            )
        self.assertEqual(after, predicted)
        with self.assertRaises(ValueError):
            gate.stage(self.root)

    def test_stage_rejects_checkout_tampered_asset_and_extra_asset(self):
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "checkout"):
            gate.stage(self.root)
        (self.root / ".git").rmdir()
        selected = self.root / next(iter(gate.ASSETS))
        selected.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "Incorrect visual"):
            gate.stage(self.root)
        shutil.copyfile(SOURCE / next(iter(gate.ASSETS)), selected)
        (selected.parent / "unexpected.webp").write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "Unexpected visual"):
            gate.stage(self.root)

    def test_exact_labs_members_and_complete_ordinary_absence(self):
        apk = self.root / "fixture.apk"
        data = gate.source_assets(self.root)
        with ZipFile(apk, "w") as z:
            for name, value in data.items():
                z.writestr("assets/flutter_assets/"+name, value)
            z.writestr("assets/flutter_assets/AssetManifest.bin", b"\0".join(
                n.encode() for n in data))
        gate.verify(self.root, apk, True)
        with self.assertRaisesRegex(ValueError, "ordinary"):
            gate.verify(self.root, apk, False)
        with ZipFile(apk, "w") as z:
            z.writestr("assets/flutter_assets/some_ordinary_asset", b"other")
        gate.verify(self.root, apk, False)
        with self.assertRaisesRegex(ValueError, "Missing exact lightweight"):
            gate.verify(self.root, apk, True)
        with ZipFile(apk, "w") as z:
            z.writestr("assets/flutter_assets/AssetManifest.bin", b"assets/labs/poses/seated.webp")
        with self.assertRaisesRegex(ValueError, "ordinary"):
            gate.verify(self.root, apk, False)

    def test_rejects_substitute_and_extra_asset_in_labs(self):
        apk = self.root / "fixture.apk"
        data = gate.source_assets(self.root)
        with ZipFile(apk, "w") as z:
            for idx, (name, value) in enumerate(data.items()):
                z.writestr("assets/flutter_assets/"+name, b"substitute" if idx == 0 else value)
            z.writestr("assets/flutter_assets/AssetManifest.bin", b"\0".join(
                n.encode() for n in data))
        with self.assertRaisesRegex(ValueError, "differs from source"):
            gate.verify(self.root, apk, True)
        with ZipFile(apk, "w") as z:
            for name, value in data.items():
                z.writestr("assets/flutter_assets/"+name, value)
            z.writestr("assets/flutter_assets/assets/labs/poses/unexpected.webp", b"extra")
            z.writestr("assets/flutter_assets/AssetManifest.bin", b"\0".join(
                n.encode() for n in data))
        with self.assertRaisesRegex(ValueError, "Incorrect lightweight"):
            gate.verify(self.root, apk, True)


if __name__ == "__main__":
    unittest.main()
