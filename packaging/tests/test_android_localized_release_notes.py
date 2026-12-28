# SPDX-License-Identifier: Apache-2.0
"""Check the exact localized changelog admission contract used for app assets."""
from copy import deepcopy
import hashlib
from importlib import import_module
import json
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packaging"))
verifier = import_module("check-localized-release-notes")
labs_verifier = import_module("check-labs-reviewed-notes")
# The ordinary Alpha checker is deliberately alpha-only. This Labs fork has
# separate reviewed Labs chapters in the same bundled file. Do not loosen
# the ordinary parser, silently skip new chapters, or rewrite frozen history.
LEGACY_LABS_CHAPTERS = {
    "0.1.0-labs.20": "abeec5be087f93840ae591b8088fd644494a177d4a69310e0948ee698bb0a89f",
    "0.1.0-labs.21": "70c3ef28eb87042e0ce481d7457d2c4553f83a438812599c9d097e2d9452d449",
    "0.1.0-labs.22": "a1af29026b65a5d326ad13e36cbde5facc7993fbdb9cb3bc45b855be721d5433",
}
# Existing .23 Labs-only fragment summarizes two exact reviewed chapter bullets.
# Preserve its original bytes and the immutable reviewed .23 source/locale
# receipt rather than retroactively rewriting that historical fragment.
LEGACY_LABS_FRAGMENT = "fix-labs-cumulative-update-history.txt"
LEGACY_LABS_FRAGMENT_SHA = "4aa1f7ae21a64812afa4ffb43e710482d3b00db1b418fb0f7e01ff7ac03b59f9"
LEGACY_LABS_FRAGMENT_RECEIPT = "f352f6fa4743ca46a56e2415760b1ad45a5b8e6675c8c51f9890f61afbf2bc9d"


def labs_receipts():
    records = {}
    for path in (ROOT / "release-notes").glob("labs-*-reviewed-draft.json"):
        row = labs_verifier.decode(path.read_bytes())
        version = row["version"]
        if version in records:
            raise ValueError("Duplicate exact reviewed Labs receipt")
        records[version] = row
    return records


def split_ordinary_and_verify_labs(text):
    sections = re.split(r"(?m)^## ", text)
    ordinary = [sections[0]]
    records = labs_receipts()
    seen = set()
    for chapter in sections[1:]:
        heading = chapter.split("\n", 1)[0]
        match = re.fullmatch(r"(0[.]1[.]0-labs[.][1-9][0-9]*) — public experimental prerelease", heading)
        if not match:
            ordinary.append("## " + chapter)
            continue
        version = match[1]
        if version in seen:
            raise ValueError("Duplicate historical Labs chapter")
        seen.add(version)
        if version in records:
            labs_verifier.verify(ROOT, version)
        elif LEGACY_LABS_CHAPTERS.get(version) != hashlib.sha256(chapter.encode()).hexdigest():
            raise ValueError("Unreviewed or changed Labs chapter")
    if set(records) - seen or set(LEGACY_LABS_CHAPTERS) - seen:
        raise ValueError("Missing existing Labs chapter")
    return "".join(ordinary)


def exact_labs_fragment_names():
    records = labs_receipts()
    fragments = ROOT / "release-notes/fragments"
    legacy = (fragments / LEGACY_LABS_FRAGMENT).read_bytes()
    if hashlib.sha256(legacy).hexdigest() != LEGACY_LABS_FRAGMENT_SHA or \
            labs_verifier.verify(ROOT, "0.1.0-labs.23") != LEGACY_LABS_FRAGMENT_RECEIPT:
        raise ValueError("Historical Labs fragment or reviewed chapter changed")
    names = {LEGACY_LABS_FRAGMENT}
    headings = {"feature": "New features", "fix": "Fixes",
                "locale": "Language updates", "install": "Installation and updates"}
    for version, review in records.items():
        fragment_records = review.get("fragments", {})
        if not fragment_records:
            continue
        labs_verifier.verify(ROOT, version)
        for name, binding in fragment_records.items():
            if (name in names or not re.fullmatch(r"(feature|fix|locale|install)-[a-z0-9-]+[.]txt", name)
                    or set(binding) != {"index", "source_sha256"} or type(binding["index"]) is not int
                    or not 0 <= binding["index"] < len(review["blocks"])):
                raise ValueError("Invalid or duplicate reviewed Labs fragment binding")
            raw = (fragments / name).read_bytes()
            index = binding["index"]
            category = next((block for block in reversed(review["blocks"][:index])
                             if block in headings.values() or block == "Verification"), None)
            if (hashlib.sha256(raw).hexdigest() != binding["source_sha256"]
                    or raw != (review["blocks"][index].removeprefix("• ") + "\n").encode()
                    or not review["blocks"][index].startswith("• ")
                    or category != headings[name.split("-", 1)[0]]):
                raise ValueError("Labs fragment differs from exact reviewed chapter/category")
            names.add(name)
    return names


VERSION = "0.1.0-alpha.247"
HEADING = f"{VERSION} — public prerelease"
BUNDLED = f"## {HEADING}\n\nTest release.\n\n- Maintenance release. No user-facing app changes.\n"
DIGEST = "0f7d32af555aa87f109adcd1fe9fd40ca0027eeffabdef1f36f1defc04ed4975"


def pack(locale):
    return json.loads((ROOT / "assets/help" / f"release-notes-{locale}.json").read_text(encoding="utf-8"))


class LocalizedReleaseNotesContractTest(unittest.TestCase):
    def test_all_checked_in_english_entries_bind_to_each_real_full_archive(self):
        source = verifier.parse_release_notes(split_ordinary_and_verify_labs(
            (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")))
        self.assertGreaterEqual(len(source), 49)
        for locale in verifier.SUPPORTED:
            with self.subTest(locale=locale):
                translations = pack(locale)
                self.assertGreaterEqual(len(translations["notes"]), 146)
                verifier.validate(source, translations, locale)

    def test_unknown_or_changed_legacy_labs_chapter_cannot_bypass_ordinary_gate(self):
        actual = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            split_ordinary_and_verify_labs(actual.replace(
                "## 0.1.0-labs.20 — public experimental prerelease\n",
                "## 0.1.0-labs.20 — public experimental prerelease\nUnexpected change\n", 1))
        with self.assertRaises(ValueError):
            split_ordinary_and_verify_labs(actual + "\n## 0.1.0-labs.999 — public experimental prerelease\n- Unreviewed material.\n")

    def test_exact_published_target_and_extra_archive_entries(self):
        source = verifier.parse_release_notes(BUNDLED)
        self.assertEqual(verifier.fingerprint(HEADING, source[VERSION]["blocks"]), DIGEST)
        for locale in verifier.SUPPORTED:
            translations = pack(locale)
            verifier.validate(source, translations, locale, [VERSION])
            self.assertEqual(translations["notes"][VERSION]["source_sha256"], DIGEST)
            with self.assertRaisesRegex(ValueError, "not in the exact English source"):
                verifier.validate(source, translations, locale, ["0.1.0-alpha.999"])

    def test_prepared_next_release_entry_binds_to_exact_feature_fragments(self):
        # The next entry remains conditional on the exact selected aggregate
        # and published predecessor. Every new fragment must have translations.
        manifest = json.loads((ROOT / "release-notes/conditional-aggregate-locale-draft.json").read_text(encoding="utf-8"))
        self._assert_exact_fragment_receipt(manifest, next_draft=True)

    def test_published_alpha284_fragment_receipt_and_archive_remain_exact(self):
        # Frozen published French/aggregate note is not widened to include
        # later features. The new draft must preserve this historical entry.
        manifest = json.loads((ROOT / "release-notes/aggregate-alpha.284-evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["conditional_candidate_version"], "0.1.0-alpha.284")
        self._assert_exact_fragment_receipt(manifest, next_draft=False)

    def test_published_alpha287_fragment_receipt_and_archive_remain_exact(self):
        # Preserve the published aggregate when preparing subsequent features.
        manifest = json.loads((ROOT / "release-notes/aggregate-alpha.287-evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["conditional_candidate_version"], "0.1.0-alpha.287")
        self._assert_exact_fragment_receipt(manifest, next_draft=False)

    def _assert_exact_fragment_receipt(self, manifest, *, next_draft):
        version = manifest["conditional_candidate_version"]
        base = set(manifest["previous_fragments"])
        fragments_root = ROOT / "release-notes/fragments"
        current = {p.name for p in fragments_root.glob("*.txt")}
        records = manifest["fragments"]
        self.assertTrue(base.issubset(current))
        if next_draft:
            labs = exact_labs_fragment_names()
            self.assertFalse(labs & (base | set(records)), "Labs and ordinary fragment receipts must be disjoint")
            self.assertEqual(current - base, set(records) | labs,
                             "Every new ordinary or Labs fragment needs an exact translated review")
        else:
            self.assertTrue(set(records).issubset(current - base), "Published fragments are immutable")
        groups = {"feature": "New features", "fix": "Fixes",
                  "locale": "Language updates", "install": "Installation and updates"}
        title = f"{version} — public prerelease"
        blocks = ["Test release."]
        block_names = []
        for category, heading in groups.items():
            names = sorted(n for n in records if n.startswith(category + "-"))
            if not names:
                continue
            blocks.append(heading)
            block_names.append((heading, names))
            for name in names:
                raw = (fragments_root / name).read_bytes()
                record = records[name]
                self.assertEqual(hashlib.sha256(raw).hexdigest(), record["source_sha256"])
                self.assertEqual(raw.decode("utf-8").strip(), record["english"])
                blocks.append("• " + record["english"])
        ordered = [n for _, names in block_names for n in names]
        self.assertEqual(set(ordered), set(records), "Every fragment has a supported release-note category")
        self.assertEqual(ordered, manifest["ordered_fragments"])
        self.assertEqual(verifier.fingerprint(title, blocks), manifest["english_source_sha256"])
        source = {version: {"title": title, "blocks": blocks}}
        # This is the actual renderer's grouped/filename-sorted note content,
        # and every preceding published entry is preserved byte-for-byte.
        marker = f'    "{manifest["previous_version"]}": {{'.encode()
        for locale in verifier.SUPPORTED:
            with self.subTest(locale=locale):
                data = pack(locale)
                verifier.validate(source, data, locale, [version])
                entry = data["notes"][version]
                heads = manifest["locale_headings"][locale]
                self.assertEqual(entry["title"], heads["title"])
                expected = [heads["Test release."]]
                for heading, names in block_names:
                    expected.append(heads[heading])
                    expected.extend("• " + records[n]["translations"][locale] for n in names)
                self.assertEqual(entry["blocks"], expected)
                # The prior ordinary archive sequence/digest is still exact;
                # Labs chapters have their own newer entries before Alpha.
                ordinary_order = [key for key in data["notes"] if verifier.RELEASE_ID.fullmatch(key)]
                if next_draft:
                    self.assertEqual(ordinary_order[0], version)
                offset = ordinary_order.index(version)
                self.assertEqual(len(ordinary_order) - offset - 1, manifest["prior_entry_count"])
                raw_pack = (ROOT / "assets/help" / f"release-notes-{locale}.json").read_bytes()
                self.assertEqual(hashlib.sha256(raw_pack[raw_pack.index(marker):]).hexdigest(),
                                 manifest["prior_archive_suffix_sha256"][locale])

    def test_rejects_missing_stale_whitespace_and_wrong_locale(self):
        source = verifier.parse_release_notes(BUNDLED)
        for locale in verifier.SUPPORTED:
            original = pack(locale)
            for kind in ["missing", "stale", "blank", "wrong locale", "changed version", "shape"]:
                with self.subTest(locale=locale, kind=kind):
                    data = deepcopy(original)
                    entry = data["notes"][VERSION]
                    if kind == "missing":
                        del data["notes"][VERSION]
                    elif kind == "stale":
                        entry["source_sha256"] = "0" * 64
                    elif kind == "blank":
                        entry["blocks"][0] = "  "
                    elif kind == "wrong locale":
                        data["locale"] = "en"
                    elif kind == "changed version":
                        entry["title"] = "0.1.0-alpha.248"
                    else:
                        entry["blocks"].append("extra")
                    with self.assertRaises(ValueError):
                        verifier.validate(source, data, locale, [VERSION])
            edited = verifier.parse_release_notes(BUNDLED.replace("Test release.", "Changed source."))
            with self.assertRaisesRegex(ValueError, "source receipt"):
                verifier.validate(edited, original, locale, [VERSION])

    def test_full_source_mode_checks_each_entry_not_only_the_target(self):
        older = "0.1.0-alpha.65"
        title = f"{older} — private preview · 2026-12-04"
        text = BUNDLED + f"\n## {title}\n\nWrapped\nparagraph.\n\n- One\ncontinued\n- Two\n"
        source = verifier.parse_release_notes(text)
        self.assertEqual(source[older]["blocks"], ["Wrapped paragraph.", "• One continued", "• Two"])
        for locale in verifier.SUPPORTED:
            data = pack(locale)
            # Current target still passes, but the invented older source cannot
            # reuse an unrelated real archive record.
            verifier.validate(source, data, locale, [VERSION])
            with self.assertRaises(ValueError):
                verifier.validate(source, data, locale)
            data["notes"][older] = {
                "title": f"{older} — translated · 2026-12-04",
                "source_sha256": verifier.fingerprint(title, source[older]["blocks"]),
                "blocks": ["Translated paragraph.", "• First", "• Second"],
            }
            verifier.validate(source, data, locale)
            data["notes"][older]["title"] = f"{older} — translated · 2026-12-05"
            with self.assertRaisesRegex(ValueError, "identity"):
                verifier.validate(source, data, locale)

    def test_cli_duplicate_source_heading_and_pack_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verifier.parse_release_notes(BUNDLED + BUNDLED)
        with TemporaryDirectory() as folder:
            source = Path(folder) / "CHANGELOG.md"
            source.write_text(BUNDLED, encoding="utf-8")
            args = [
                sys.executable,
                str(ROOT / "packaging/check-localized-release-notes.py"),
                "--changelog", str(source),
                "--locale", "es",
                "--require-version", VERSION,
                "--pack", str(ROOT / "assets/help/release-notes-es.json"),
            ]
            result = subprocess.run(args, capture_output=True, text=True, check=True)
            self.assertIn("1 release entries verified", result.stdout)
            duplicate = Path(folder) / "duplicate.json"
            duplicate.write_text('{"schema":1,"schema":1,"locale":"es","notes":{}}', encoding="utf-8")
            result = subprocess.run(args[:-1] + [str(duplicate)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Duplicate note-pack JSON key", result.stderr)


if __name__ == "__main__":
    unittest.main()
