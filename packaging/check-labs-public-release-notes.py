#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate/verify exact reviewed Labs public notes before release and on readback."""
import argparse
from datetime import datetime
from importlib import import_module
from pathlib import Path
import re
from zipfile import ZipFile

reviewed = import_module("check-labs-reviewed-notes")
WARNING = "Experimental Labs. Use regular OCF Preview for normal use."
TAG = re.compile(r"v0\.1\.0-labs\.[1-9][0-9]{0,8}\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
SOURCE_LINE = re.compile(r"Source: ([0-9a-f]{40})\Z")
GROUPS = {"New features", "Fixes", "Language updates", "Installation and updates", "Verification"}
LIMIT = 16 * 1024
JSON_LIMIT = 2 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identity(tag, source):
    require(isinstance(tag, str) and TAG.fullmatch(tag) and isinstance(source, str) and SHA.fullmatch(source),
            "Exact Labs tag and source required")
    return tag[1:]


def units(text):
    # The installed Dart parser measures UTF-16 code units.
    return len(text.encode("utf-16-le")) // 2


def read_regular(path, limit):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
            "Missing, symlinked or oversized release-note input")
    return path.read_bytes()


def public_blocks(body, tag, source):
    """Structural admission compatible with the already installed strict parser.

    Future release writers use a stricter canonical header/heading/source convention.
    No updater parser change, and no reconstruction of absent published content.
    """
    version = identity(tag, source)
    require(isinstance(body, str) and 0 < units(body) <= LIMIT and "\r" not in body
            and not any(ord(c) < 32 and c not in "\n\t" for c in body),
            "Invalid or oversized public Labs body")
    lines = [line for line in body.split("\n") if line]
    require(body.startswith(f"# OCF Labs {version}\n") and len(lines) >= 5
            and lines[0] == f"# OCF Labs {version}" and lines[1] == WARNING,
            "Exact Labs version header and experimental warning required")
    sources = [i for i, line in enumerate(lines) if SOURCE_LINE.fullmatch(line)]
    require(len(sources) == 1 and lines[sources[0]] == "Source: " + source,
            "Exact standalone source line required before footer")
    blocks = [WARNING]
    section = None
    section_count = 0
    substantive = 0
    for line in lines[2:sources[0]]:
        if line.startswith("## ") and line[3:] in GROUPS:
            require(section is None or section_count > 0, "Empty public Labs note group")
            section = line[3:]
            section_count = 0
            blocks.append(section)
        elif section and line.startswith("- ") and 2 < units(line) <= 1024                 and line == line.rstrip() and "/compare/" not in line                 and "**Full Changelog**" not in line:
            blocks.append("• " + line[2:])
            section_count += 1
            if section != "Verification":
                substantive += 1
        else:
            raise ValueError("Unsupported public Labs note before exact source line")
    require(section_count > 0 and substantive > 0, "Concrete Labs feature/fix/update notes required")
    return blocks


def source_blocks(root, tag, source):
    version = identity(tag, source)
    digest = reviewed.verify(root, version)
    records = []
    for path in (root / "release-notes").glob("labs-*-reviewed-draft.json"):
        row = reviewed.decode(read_regular(path, 512 * 1024))
        if row.get("version") == version:
            records.append(row)
    require(len(records) == 1 and records[0].get("source_sha256") == digest,
            "Exact reviewed source note receipt required")
    blocks = records[0]["blocks"]
    require(blocks[0] == WARNING, "Reviewed Labs warning changed")
    return blocks


def render_body(root, tag, source, footer=""):
    version = identity(tag, source)
    blocks = source_blocks(root, tag, source)
    lines = [f"# OCF Labs {version}", "", WARNING]
    for block in blocks[1:]:
        if block in GROUPS:
            lines.extend(["", "## " + block])
        elif block.startswith("• "):
            lines.append("- " + block[2:])
        else:
            raise ValueError("Reviewed note unsupported by installed Labs reader")
    lines.extend(["", "Source: " + source, ""])
    body = "\n".join(lines)
    if footer:
        body += "\n" + footer.rstrip("\n") + "\n"
    require(public_blocks(body, tag, source) == blocks, "Rendered public notes differ from reviewed source")
    return body


def verify_body(root, tag, source, body):
    actual = public_blocks(body, tag, source)
    expected = source_blocks(root, tag, source)
    require(actual == expected, "Public Labs feature/fix notes differ from exact reviewed source")
    return actual


def verify_metadata(raw, tag, source, body, *, draft):
    row = reviewed.decode(raw)
    require(isinstance(row, dict) and row.get("tag_name") == tag and row.get("target_commitish") == source
            and row.get("prerelease") is True and row.get("draft") is draft
            and row.get("body") == body, "Actual Labs release identity/body differs from verified intended notes")
    require(type(row.get("id")) is int and row["id"] > 0, "Missing actual release identity")
    if draft:
        require(row.get("published_at") is None, "Draft is already published")
    else:
        stamp = row.get("published_at")
        require(isinstance(stamp, str) and stamp, "Missing public release timestamp")
        try:
            parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            require(parsed.tzinfo is not None, "Invalid public release timestamp")
        except ValueError:
            raise ValueError("Invalid public release timestamp") from None


def verify_packaged(root, tag, source, apk):
    version = identity(tag, source)
    digest = reviewed.verify(root, version, apk)
    with ZipFile(apk) as z:
        member = "assets/flutter_assets/CHANGELOG.md"
        require(z.namelist().count(member) == 1 and z.read(member) == (root / "CHANGELOG.md").read_bytes(),
                "Signed Labs English changelog differs from reviewed source")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--source", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--render", action="store_true")
    action.add_argument("--body", type=Path)
    parser.add_argument("--footer", type=Path)
    meta = parser.add_mutually_exclusive_group()
    meta.add_argument("--draft-json", type=Path)
    meta.add_argument("--release-json", type=Path)
    args = parser.parse_args()
    try:
        if args.render:
            require(not args.draft_json and not args.release_json, "Readback requires exact intended body")
            footer = read_regular(args.footer, 64 * 1024).decode() if args.footer else ""
            print(render_body(args.root, args.tag, args.source, footer), end="")
        else:
            require(not args.footer, "Footer is only accepted when rendering")
            body = read_regular(args.body, 64 * 1024).decode()
            verify_body(args.root, args.tag, args.source, body)
            if args.draft_json:
                verify_metadata(read_regular(args.draft_json, JSON_LIMIT), args.tag, args.source, body, draft=True)
            if args.release_json:
                verify_metadata(read_regular(args.release_json, JSON_LIMIT), args.tag, args.source, body, draft=False)
            print("LABS_PUBLIC_NOTES_PASS", args.tag, args.source)
    except (ValueError, OSError, UnicodeError, KeyError, TypeError, IndexError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
