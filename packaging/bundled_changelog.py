#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify a nonempty, unique entry for the installed app version."""
import argparse
from pathlib import Path
import re
import zipfile

ASSET = "assets/flutter_assets/CHANGELOG.md"
LIMIT = 1024 * 1024
PUBLIC_LABS = re.compile(r"0\.1\.0-labs\.[1-9][0-9]*")
NOTE_SECTIONS = {"New features", "Fixes", "Installation and updates", "Release engineering"}
GENERIC = re.compile(
    r"(?:maintenance(?: release| update)?(?:[. ]+no user-facing app changes)?"
    r"|no (?:user[- ]facing )?(?:app )?changes"
    r"|(?:minor |various |miscellaneous )?(?:bug fixes|fixes|improvements|updates)"
    r"(?: and (?:fixes|improvements|updates))?"
    r"|(?:general|routine|internal|stability|performance|technical) (?:improvements|fixes|changes|maintenance)"
    r"|test release|release notes(?: pending)?|todo|tbd)[.! ]*",
    re.IGNORECASE,
)


def verify_labs_specific_notes(body, version):
    """A new experimental version must describe its own concrete changes.

    Verification and caveats are useful, but cannot substitute for the actual
    features, specific fixes, or explicitly scoped distribution changes.
    """
    section = None
    substantive = 0
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- "):
            note = line[2:].strip()
            if GENERIC.fullmatch(note):
                raise ValueError(f"Generic release-note placeholder in {version}: {note}")
            if section in NOTE_SECTIONS:
                if len(note) < 20 or len(note.split()) < 4:
                    raise ValueError(f"Release note needs a specific description in {version}: {note}")
                substantive += 1
        elif not line.startswith((" ", ">")):
            section = line.removeprefix("### ").strip()
    if not substantive:
        raise ValueError(f"{version} must describe concrete features, fixes, or release engineering")


VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?")


def verify_notes(data, version):
    if not VERSION.fullmatch(version) or len(data) > LIMIT:
        raise ValueError("Invalid app version or oversized changelog")
    bodies = []
    for entry in re.split(r"(?m)^## ", data.decode("utf-8"))[1:]:
        heading, _, body = entry.partition("\n")
        if heading.split()[:1] == [version]:
            bodies.append(body)
    if len(bodies) != 1 or not re.search(r"(?m)^- \S", bodies[0]):
        raise ValueError(f"Changelog needs one entry with release notes for {version}")
    if PUBLIC_LABS.fullmatch(version):
        verify_labs_specific_notes(bodies[0], version)


def verify_archive(archive, version, member=ASSET):
    entries = [item for item in archive.infolist() if item.filename == member]
    if len(entries) != 1 or entries[0].file_size > LIMIT:
        raise ValueError("Missing, duplicated or oversized bundled changelog")
    verify_notes(archive.read(entries[0]), version)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("version")
    cli.add_argument("file", type=Path)
    cli.add_argument("--member", help="exact changelog path inside a ZIP package")
    args = cli.parse_args()
    try:
        if args.member:
            with zipfile.ZipFile(args.file) as archive:
                verify_archive(archive, args.version, args.member)
        else:
            with args.file.open("rb") as handle:
                verify_notes(handle.read(LIMIT + 1), args.version)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        cli.error(str(error))
    print(f"Verified bundled changelog for {args.version}")
