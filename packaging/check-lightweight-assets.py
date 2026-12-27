#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify exact lightweight art and stage it in a disposable Labs source archive."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import hashlib
import json

KIT_SHA = '9467fbbec2d326297d72709dc531948a285ef61ddd80888dc85a26c53d5c6d8e'
BASE = 'be060d6129b248232eb005b8cd86f878dc150fab'
ASSETS = {
    "assets/labs/cosmos/lightTunnel.webp": "f4e44847e492fbc1eecf8dd2c5c020e9ee659e5bcd490a8afb87a57d756c2c10",
    "assets/labs/cosmos/nebula.webp": "28e9b7e2e94ef157304dca06343e9fb88b338249edec397aae891311365d15ff",
    "assets/labs/cosmos/stars.webp": "9d971ee8787568f183edf8ce81e956e754f5fd10991fe5d81cf30993b253f880",
    "assets/labs/poses/seated.webp": "5bd6a26e9fe5f1ef6bb9ee71740ce0df23b6e632afba7bf7e1e54d420b09c058",
    "assets/labs/poses/standing.webp": "452b7914f7eb74941062a54757f666076544afcf6cecb885449e347e7c3c77cb",
    "assets/labs/poses/supine.webp": "dff6b96fd7d2fc97d42c99f1b7f41ae98683c833946ae0eb6bc0e64a611e1081"
}
FLAVOR = "ocf-labs"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_regular(root, relative):
    cursor = root
    for part in Path(relative).parts:
        cursor = cursor / part
        require(not cursor.is_symlink(), f"Unexpected symlink: {relative}")
    require(cursor.is_file(), f"Missing {relative}")
    return cursor.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_assets(root):
    receipt = json.loads(read_regular(root, "docs/third-party/opal/receipt.json"))
    require(receipt["schema"] == 1 and receipt["kit_sha256"] == KIT_SHA
            and receipt["base_revision"] == BASE and receipt["assets_sha256"] == ASSETS,
            "Lightweight source receipt mismatch")
    require({p.relative_to(root).as_posix() for p in (root / "assets/labs").rglob("*") if p.is_file()} == set(ASSETS),
            "Unexpected visual asset")
    files = {name: read_regular(root, name) for name in ASSETS}
    for name, data in files.items():
        require(sha(data) == ASSETS[name], f"Incorrect visual asset {name}")
    return files


def stage(root):
    require(root.is_dir() and not root.is_symlink() and not (root / ".git").exists()
            and not (root / ".git").is_symlink(), "Use disposable source archive, never a checkout")
    source_assets(root)
    pubspec = root / "pubspec.yaml"
    text = read_regular(root, "pubspec.yaml").decode("utf-8")
    for path in ASSETS:
        block = f"    - path: {path}\n      flavors:\n        - {FLAVOR}\n"
        require(text.count(path) == 1 and text.count(block) == 1,
                f"Missing or ambiguous Labs-only manifest entry: {path}")
        text = text.replace(block, f"    - {path}\n")
    pubspec.write_bytes(text.encode("utf-8"))


def verify(root, archive, present):
    with ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "Duplicate archive members")
        relevant = {n for n in names if "/assets/labs/" in n or n.startswith("assets/labs/")}
        manifests = [name for name in names if name in (
            "assets/flutter_assets/AssetManifest.bin",
            "base/assets/flutter_assets/AssetManifest.bin",
        )]
        require(len(manifests) <= 1, "Ambiguous Flutter asset manifest")
        manifest = z.read(manifests[0]) if manifests else b""
        if not present:
            require(not relevant and b"assets/labs/" not in manifest,
                    "Unexpected lightweight asset in ordinary build")
            return
        expected = source_assets(root)
        prefix = "assets/flutter_assets/"
        require(manifests == [prefix + "AssetManifest.bin"] and all(
            name.encode("utf-8") in manifest for name in ASSETS),
            "Missing exact lightweight paths in the bundled Flutter asset manifest")
        require(relevant == {prefix + name for name in expected},
                "Incorrect lightweight Labs archive members")
        for name, data in expected.items():
            require(z.read(prefix + name) == data, f"Packaged pose differs from source: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("archive", type=Path, nargs="?")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--stage", action="store_true")
    group.add_argument("--expect-present", action="store_true")
    args = parser.parse_args()
    try:
        if args.stage:
            require(args.archive is None, "Staging takes no archive")
            stage(args.source)
            print("Exact lightweight art admitted to disposable Labs source.")
        else:
            require(args.archive is not None, "Archive required")
            verify(args.source, args.archive, args.expect_present)
            print("Exact lightweight Labs asset presence verified." if args.expect_present else
                  "Lightweight Labs assets absent from ordinary package.")
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
