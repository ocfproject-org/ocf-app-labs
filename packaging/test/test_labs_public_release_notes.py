# SPDX-License-Identifier: Apache-2.0
"""Public Labs note body must be renderable by the installed strict updater."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packaging"))
guard = import_module("check-labs-public-release-notes")
receipt = import_module("android-labs-update-receipt")
TAG = "v0.1.0-labs.28"
SOURCE = "a" * 40
OLD_TAG = "v0.1.0-labs.27"
OLD_SOURCE = "d825b82f9f2ceee919f68c36d73936c8640481e8"
FIXTURES = ROOT / "test/fixtures"


class LabsPublicNotesTest(unittest.TestCase):
    def body(self):
        return guard.render_body(ROOT, TAG, SOURCE, "## Installation\nInstall over prior Labs.\n")

    def metadata(self, intended_body, draft=False, **edit):
        row = dict(id=100, tag_name=TAG, target_commitish=SOURCE, draft=draft, prerelease=True,
                   published_at=None if draft else "2026-12-28T00:00:00Z", body=intended_body)
        row.update(edit)
        return json.dumps(row).encode()

    def test_actual_original_27_fails_and_live_repaired_27_matches_installed_grammar(self):
        old = json.loads((FIXTURES / "labs27-public-release-original.json").read_text())
        live = json.loads((FIXTURES / "labs27-public-release-live-repaired.json").read_text())
        with self.assertRaises(ValueError):
            guard.public_blocks(old["body"], OLD_TAG, OLD_SOURCE)
        blocks = guard.public_blocks(live["body"], OLD_TAG, OLD_SOURCE)
        self.assertEqual(blocks[0], guard.WARNING)
        self.assertEqual(blocks[1], "New features")
        self.assertEqual(sum(b.startswith("• ") for b in blocks), 4)
        for claim in ("Opal 3D figures", "Four distinct playback-driven preparation", "Energy Conversion Box", "Compact live audio mixer"):
            self.assertTrue(any(claim in b for b in blocks))
        self.assertFalse(any("Verified exact local" in b for b in blocks))
        self.assertEqual([(a["id"], a["digest"]) for a in old["assets"]],
                         [(a["id"], a["digest"]) for a in live["assets"]])

    def test_canonical_future_render_uses_all_exact_source_blocks(self):
        body = self.body()
        expected = guard.source_blocks(ROOT, TAG, SOURCE)
        self.assertEqual(guard.verify_body(ROOT, TAG, SOURCE, body), expected)
        self.assertTrue(body.startswith("# OCF Labs 0.1.0-labs.28\n\n" + guard.WARNING))
        self.assertIn("Source: " + SOURCE + "\n\n## Installation", body)
        self.assertEqual(guard.public_blocks(body, TAG, SOURCE), expected)

    def test_guard_rejects_header_warning_unrecognized_group_late_wrong_duplicate_source(self):
        body = self.body()
        for invalid in (body.replace("# OCF Labs 0.1.0-labs.28\n", "", 1),
                        body.replace(guard.WARNING, "Experimental only.", 1),
                        body.replace("## Installation and updates", "## What's new", 1),
                        body.replace("Source: " + SOURCE, "Source: " + "b" * 40, 1),
                        body.replace("Source: " + SOURCE + "\n", "", 1) + "Source: " + SOURCE + "\n",
                        body + "\nSource: " + SOURCE + "\n",
                        body.replace("Source: " + SOURCE, "Source: " + SOURCE + "."),
                        body.replace("## Installation and updates", "## Release engineering", 1)):
            with self.subTest(body=invalid[:80]), self.assertRaises(ValueError):
                guard.verify_body(ROOT, TAG, SOURCE, invalid)

    def test_freehand_summary_missing_modified_or_extra_claim_rejected(self):
        body = self.body()
        first = next(x for x in body.splitlines() if x.startswith("- "))
        for changed in (body.replace(first, "- A different specific feature.", 1),
                        body.replace(first + "\n", "", 1),
                        body.replace(first, first + "\n- Unreviewed extra bullet.", 1)):
            with self.subTest(body=changed[:80]), self.assertRaises(ValueError):
                guard.verify_body(ROOT, TAG, SOURCE, changed)

    def test_actual_draft_and_public_readback_exact_body_and_identity(self):
        body = self.body()
        guard.verify_metadata(self.metadata(body, True), TAG, SOURCE, body, draft=True)
        guard.verify_metadata(self.metadata(body), TAG, SOURCE, body, draft=False)
        for edit in ({"body": body + "changed"}, {"target_commitish": "b"*40},
                     {"tag_name": "v0.1.0-labs.27"}, {"draft": True}, {"prerelease": False},
                     {"published_at": None}, {"published_at": "not-time"}, {"id": 0}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                guard.verify_metadata(self.metadata(body, **edit), TAG, SOURCE, body, draft=False)

    def test_signed_notes_compare_exact_reviewed_english_and_all_locale_packs(self):
        with TemporaryDirectory() as temp:
            apk = Path(temp) / "notes-only-fixture.apk"
            def build(english):
                with ZipFile(apk, "w") as z:
                    z.writestr("assets/flutter_assets/CHANGELOG.md", english)
                    for locale in ("es", "pt-BR", "fr", "zh-Hans"):
                        p = "assets/help/release-notes-" + locale + ".json"
                        z.writestr("assets/flutter_assets/" + p, (ROOT / p).read_bytes())
            build((ROOT / "CHANGELOG.md").read_bytes())
            guard.verify_packaged(ROOT, TAG, SOURCE, apk)
            build(b"Wrong signed English changelog")
            with self.assertRaises(ValueError):
                guard.verify_packaged(ROOT, TAG, SOURCE, apk)

    def test_new_receipt_requires_exact_public_body_before_any_package_read(self):
        args = ["android-labs-update-receipt.py", "--build-tools", "fake", "--analyzer", "fake",
                "--tag", TAG, "--source", SOURCE, "--locale-receipt-sha256", "b" * 64,
                "--previous-tag", OLD_TAG, "--previous-sha256", "c" * 64,
                "--previous", "fake.apk", "--apk", "fake.apk", "--unsigned", "fake.unsigned.apk"]
        with patch.object(sys, "argv", args), patch.object(receipt, "verify_previous") as previous,                 patch("sys.stderr"), self.assertRaises(SystemExit):
            receipt.main()
        previous.assert_not_called()
        with TemporaryDirectory() as temp:
            body = Path(temp) / "body.md"
            body.write_text("Malformed notes")
            with patch.object(sys, "argv", args + ["--public-notes", str(body)]),                     patch.object(receipt, "verify_previous") as previous, patch("sys.stderr"),                     self.assertRaises(SystemExit):
                receipt.main()
            previous.assert_not_called()


if __name__ == "__main__":
    unittest.main()
