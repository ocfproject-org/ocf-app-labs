# SPDX-License-Identifier: Apache-2.0
import io
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bundled_changelog import ASSET, verify_archive, verify_notes

VERSION = '0.1.0-alpha.128'
NOTES = f'## {VERSION} — private preview\n\n- Play a named session.\n'


class BundledChangelogTest(unittest.TestCase):
    def test_exact_version(self):
        verify_notes((NOTES + '\n## 0.1.0-alpha.101\n\n- Older notes.\n').encode(), VERSION)

    def test_rejects_stale_empty_and_duplicate_sections(self):
        for text in ('## 0.1.0-alpha.101\n- Stale.\n', f'## {VERSION}\n',
                     f'## {VERSION}0\n- Wrong version.\n', NOTES * 2):
            with self.subTest(text=text), self.assertRaises(ValueError):
                verify_notes(text.encode(), VERSION)

    def test_reads_the_packaged_asset(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as out:
            out.writestr(ASSET, NOTES)
        with zipfile.ZipFile(buffer) as archive:
            verify_archive(archive, VERSION)
            with self.assertRaises(ValueError):
                verify_archive(archive, VERSION, 'CHANGELOG.md')


class PublicLabsSpecificChangelogTest(unittest.TestCase):
    VERSION = "0.1.0-labs.22"

    def notes(self, body):
        return f"## {self.VERSION} — public experimental prerelease\n{body}\n".encode()

    def test_real_source_chapter(self):
        source = Path(__file__).resolve().parents[2] / "CHANGELOG.md"
        verify_notes(source.read_bytes(), "0.1.0-labs.21")

    def test_requires_concrete_current_features_fixes_or_distribution_notes(self):
        for body in (
            "Fixes\n\n- Corrected Energy Ball expansion during timed playback.",
            "New features\n\n- Added saved visual color presets to Energy Ball settings.",
            "Release engineering\n\n- Require exact signed ARM64 and x64 artifacts before update publication.",
            "Installation and updates\n\n- Update installer checks the exact certificate before launching.",
        ):
            with self.subTest(body=body):
                verify_notes(self.notes(body), self.VERSION)

    def test_rejects_generic_release_notes_even_with_older_real_notes(self):
        older = b"\n## 0.1.0-labs.21\n\nFixes\n\n- Corrected actual guided practice audio resolution.\n"
        for body in (
            "Installation and updates\n\n- Maintenance release. No user-facing app changes.",
            "Fixes\n\n- Bug fixes and improvements.",
            "Fixes\n\n- No user-facing app changes.",
            "Fixes\n\n- Fixed it.",
            "Verification\n\n- Tested native playback and verified exact package hashes.",
            "New features\n\n- Added timer controls to guided practice.\n\nFixes\n\n- Various improvements.",
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                verify_notes(self.notes(body) + older, self.VERSION)

    def test_packaged_archive_rejects_generic_notes(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as out:
            out.writestr(ASSET, self.notes("Fixes\n\n- Maintenance release. No user-facing app changes."))
        with zipfile.ZipFile(buffer) as archive, self.assertRaises(ValueError):
            verify_archive(archive, self.VERSION)
