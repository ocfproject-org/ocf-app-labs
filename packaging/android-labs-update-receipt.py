#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only public Labs APK admission. Emit a receipt only after all checks."""
from __future__ import annotations

import argparse
import hashlib
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from check_android_visual_labs_lineage import (
    CERT_SHA, PACKAGE, assert_signer, check_identity, check_same_payload, sha,
)
from check_android_visual_labs_engine import verify_engine

ROOT = Path(__file__).resolve().parent
TAG = re.compile(r"v0\.1\.0-labs\.([1-9][0-9]{0,8})")
ARCH = {"arm64": "arm64-v8a", "x64": "x86_64"}
HISTORICAL_TAG = "v0.1.0-labs.12"
HISTORICAL_SHA = "3a3f788d2e898839b2f88e4020c573cf7566d77e2d79650ae82cbbb6a77dea33"
# Exact anonymous public release readbacks of the two public predecessors
# shipped before the package-scoped install-permission Settings query.
HISTORICAL_PUBLIC_PREDECESSORS = {
    5013: "ef502dba947ce4da7653b7fac6e1d34d13850bcc5b605a5f8f9e28b41be6dd54",
    5014: "facb673f4bc57b793d960bf9c6960f37e79c597ce9fd2bb7826d0edfb367b6ac",
}
RECEIPT = "assets/flutter_assets/assets/locale-package/receipt.json"
REQUIRED = {"libapp.so", "libflutter.so", "libocf_engine.so", "libocf_labs_projectm.so",
            "libprojectM-4.so", "libc++_shared.so"}


def build_for_tag(tag: str) -> int:
    match = TAG.fullmatch(tag)
    if not match:
        raise ValueError("Expected exact Labs tag v0.1.0-labs.N")
    return 5000 + int(match[1])


def run(*args) -> str:
    return subprocess.run([str(x) for x in args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def validate_manifest(apk: Path, analyzer: Path, *, public: bool, historical_labs_predecessor_code=None) -> None:
    with tempfile.TemporaryDirectory(prefix="ocf-labs-public-manifest-") as temp:
        manifest = Path(temp) / "manifest.xml"
        manifest.write_text(run(analyzer, "manifest", "print", apk), encoding="utf-8")
        historical = []
        if historical_labs_predecessor_code is not None:
            if not public or historical_labs_predecessor_code not in HISTORICAL_PUBLIC_PREDECESSORS:
                raise ValueError("Historical predecessor manifest exception is not permitted")
            historical = ["--historical-labs-predecessor-code", historical_labs_predecessor_code]
        run(sys.executable, ROOT / "check-android-installer-manifest.py",
            "--channel", "github-labs" if public else "labs", *historical, manifest)


def verify_previous(args) -> None:
    previous_code = build_for_tag(args.previous_tag)
    if build_for_tag(args.tag) != previous_code + 1:
        raise ValueError("Labs builds must follow the exact previous version")
    if sha(args.previous) != args.previous_sha256:
        raise ValueError("Previous Labs bytes differ")
    if args.previous_tag == HISTORICAL_TAG and args.previous_sha256 != HISTORICAL_SHA:
        raise ValueError("Historical .12 is pinned")
    if previous_code in HISTORICAL_PUBLIC_PREDECESSORS and args.previous_sha256 != HISTORICAL_PUBLIC_PREDECESSORS[previous_code]:
        raise ValueError("Historical public Labs predecessor is pinned")
    if previous_code < 5012:
        raise ValueError("Public Labs starts after the retained .12 lineage")
    check_identity(run(args.build_tools / "aapt2", "dump", "badging", args.previous),
                   previous_code, args.previous_tag[1:])
    assert_signer(run(args.build_tools / "apksigner", "verify", "--verbose",
                      "--print-certs", args.previous))
    if previous_code in HISTORICAL_PUBLIC_PREDECESSORS:
        validate_manifest(args.previous, args.analyzer, public=True,
                          historical_labs_predecessor_code=previous_code)
    else:
        validate_manifest(args.previous, args.analyzer, public=previous_code > 5012)


def verify_candidate(args, signed: Path, unsigned: Path, version: str, code: int) -> dict:
    arch = next((key for key in ARCH if signed.name ==
                 f"ocf-labs_{version}_android_{key}.apk"), None)
    if arch is None:
        raise ValueError("Unexpected exact Labs APK filename")
    abi = ARCH[arch]
    size = signed.stat().st_size
    if not 0 < size <= 512 * 1024 * 1024:
        raise ValueError("Invalid APK size")
    badging = run(args.build_tools / "aapt2", "dump", "badging", signed)
    check_identity(badging, code, version)
    assert_signer(run(args.build_tools / "apksigner", "verify", "--verbose",
                      "--print-certs", signed))
    if subprocess.run([str(args.build_tools / "apksigner"), "verify", str(unsigned)],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        raise ValueError("Retained unsigned input unexpectedly has a signature")
    check_same_payload(unsigned, signed)
    run(sys.executable, ROOT / "check-android-delivery.py",
        "--build-tools", args.build_tools, "--package", PACKAGE,
        "--version-code", code, "--cert-sha256", CERT_SHA, "--abi", abi, signed)
    validate_manifest(signed, args.analyzer, public=True)
    run(sys.executable, ROOT / "regular-locale-payload.py", "--channel", "private-labs",
        "--app-revision", args.source, "--version-name", version,
        "--version-code", code, "verify", "--archive-format", "apk", signed)
    minimum = re.search(r"^(?:minSdkVersion|sdkVersion):'([0-9]+)'$", badging, re.M)
    if not minimum or not 0 < int(minimum[1]) <= 1000:
        raise ValueError("Invalid SDK")
    with ZipFile(signed) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or z.testzip() is not None:
            raise ValueError("Malformed APK archive")
        if hashlib.sha256(z.read(RECEIPT)).hexdigest() != args.locale_receipt_sha256:
            raise ValueError("Source-bound locale receipt differs")
        libs = {n.rsplit("/", 1)[-1] for n in names if n.startswith(f"lib/{abi}/") and n.endswith(".so")}
        if not REQUIRED <= libs:
            raise ValueError("Incomplete Labs renderer")
        if any(re.search(r"\.(?:p12|jks|keystore|pem|p8|ocfbackup|milk)$", n, re.I) for n in names):
            raise ValueError("Unexpected private or preset payload")
        if not {"projectm-lgpl-2.1.txt", "projectm-notice.txt"} <= {
            n.rsplit("/", 1)[-1] for n in names if n.startswith("assets/ocf-eyes-open-notices/")
        }:
            raise ValueError("Missing ProjectM notices")
        with tempfile.TemporaryDirectory(prefix="ocf-labs-public-engine-") as tmp:
            import shutil
            engine = Path(tmp) / "engine.so"
            with z.open(f"lib/{abi}/libocf_engine.so") as src, engine.open("xb") as dest:
                shutil.copyfileobj(src, dest)
            verify_engine(engine, args.build_tools.parent.parent)
    if code >= 5014 and (ROOT.parent / "android/app/src/stillwater/assets/stillwater/index.html").is_file():
        run(sys.executable, ROOT / "check-stillwater-assets.py", ROOT.parent, signed, "--expect-present")
    run(sys.executable, ROOT / "check-lightweight-assets.py", ROOT.parent, signed, "--expect-present")
    if code >= 5028:
        import_module("check-labs-public-release-notes").verify_packaged(
            ROOT.parent, args.tag, args.source, signed)
    return {"file": signed.name, "package": PACKAGE, "abi": abi,
            "build": code, "minimumSdk": int(minimum[1]), "signerSha256": CERT_SHA,
            "bytes": size, "sha256": sha(signed)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build-tools", type=Path, required=True)
    p.add_argument("--analyzer", type=Path, required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--locale-receipt-sha256", required=True)
    p.add_argument("--previous-tag", required=True)
    p.add_argument("--previous-sha256", required=True)
    p.add_argument("--previous", type=Path, required=True)
    p.add_argument("--apk", type=Path, action="append", required=True)
    p.add_argument("--unsigned", type=Path, action="append", required=True)
    p.add_argument("--public-notes", type=Path,
                   help="Exact reviewed public body (mandatory from Labs .28)")
    args = p.parse_args()
    try:
        if not re.fullmatch(r"[0-9a-f]{40}", args.source):
            raise ValueError("Exact source required")
        for digest in (args.locale_receipt_sha256, args.previous_sha256):
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Exact SHA-256 required")
        if not 1 <= len(args.apk) == len(args.unsigned) <= 2:
            raise ValueError("One signed/unsigned pair per actual ABI")
        if build_for_tag(args.tag) >= 5028:
            if args.public_notes is None:
                raise ValueError("Exact reviewed public Labs notes required before receipt")
            public_notes = import_module("check-labs-public-release-notes")
            public_notes.verify_body(ROOT.parent, args.tag, args.source,
                                     public_notes.read_regular(args.public_notes, 64 * 1024).decode())
        verify_previous(args)
        records = [verify_candidate(args, s.resolve(strict=True), u.resolve(strict=True),
                                    args.tag[1:], build_for_tag(args.tag))
                   for s, u in zip(args.apk, args.unsigned)]
        if len({row["abi"] for row in records}) != len(records):
            raise ValueError("Duplicate ABI")
        print(json.dumps({"schema": 1, "channel": "github-labs", "tag": args.tag,
                          "source": args.source,
                          "assets": sorted(records, key=lambda row: row["abi"])}, indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as exc:
        p.error(f"Rejected Labs receipt: {type(exc).__name__}: " +
                (str(exc) if isinstance(exc, ValueError) else "verification failed"))


if __name__ == "__main__":
    main()
