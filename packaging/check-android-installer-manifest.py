#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check built manifests (apkanalyzer manifest print or bundletool dump manifest)."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET


ANDROID = "{http://schemas.android.com/apk/res/android}"
INSTALL = "android.permission.REQUEST_INSTALL_PACKAGES"
INSTALL_ACTION = "android.intent.action.INSTALL_PACKAGE"
SETTINGS_ACTION = "android.settings.MANAGE_UNKNOWN_APP_SOURCES"
PROVIDER = "org.ocfproject.ocf.preview.PreviewUpdateProvider"
PACKAGES = {
    "github-preview": "org.ocfproject.ocf.preview",
    "preview": "org.ocfproject.ocf.preview",
    "play": "org.ocfproject.ocf",
    "fdroid": "org.ocfproject.ocf",
    "labs": "org.ocfproject.ocf.labs",
    "github-labs": "org.ocfproject.ocf.labs",
}


def check(path, channel, *, historical_labs_predecessor_code=None):
    root = ET.parse(path).getroot()
    if root.get("package") != PACKAGES[channel]:
        raise ValueError("Unexpected Android package for distribution")
    # Only the receipt tool's exact pinned historical public predecessors
    # may use the version-bound original query contract. A new candidate or
    # any other distribution must never inherit this exception.
    if historical_labs_predecessor_code is not None and (
        channel != "github-labs" or historical_labs_predecessor_code not in (5013, 5014)
        or root.get(ANDROID + "versionCode") != str(historical_labs_predecessor_code)
    ):
        raise ValueError("Historical Labs predecessor scope is not exact")
    names = [
        node.get(ANDROID + "name")
        for node in root
        if node.tag.startswith("uses-permission")
    ]
    providers = [
        node for node in root.findall("./application/provider")
        if node.get(ANDROID + "name", "").endswith(".PreviewUpdateProvider")
        or node.get(ANDROID + "authorities", "").endswith(".preview-update")
    ]
    actions = [
        node for node in root.findall("./queries/intent/action")
        if node.get(ANDROID + "name") == INSTALL_ACTION
    ]
    settings_queries = [
        intent for intent in root.findall("./queries/intent")
        if any(node.get(ANDROID + "name") == SETTINGS_ACTION
               for node in intent.findall("action"))
    ]
    if "android.permission.INSTALL_PACKAGES" in names:
        raise ValueError("Silent installation permission is not permitted")
    if channel not in ("github-preview", "github-labs"):
        if INSTALL in names or providers or actions or settings_queries:
            raise ValueError("Non-GitHub output has direct-installer capability")
        return
    if names.count(INSTALL) != 1 or len(providers) != 1 or len(actions) != 1:
        raise ValueError("GitHub Preview installer manifest is incomplete")
    if historical_labs_predecessor_code is not None:
        if settings_queries:
            raise ValueError("Historical Labs predecessor query differs from its original contract")
    else:
        if (len(settings_queries) != 1
                or [node.attrib for node in settings_queries[0].findall("action")] != [{ANDROID + "name": SETTINGS_ACTION}]
                or [node.attrib for node in settings_queries[0].findall("data")] != [{ANDROID + "scheme": "package"}]
                or len(list(settings_queries[0])) != 2):
            raise ValueError("GitHub installer permission screen query must be package scoped")
    provider = providers[0]
    exact = {
        "name": PROVIDER,
        "authorities": PACKAGES[channel] + ".preview-update",
        "exported": "false",
        "grantUriPermissions": "true",
    }
    if any(provider.get(ANDROID + key) != value for key, value in exact.items()):
        raise ValueError("GitHub Preview provider is not confined to read grants")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--channel", required=True, choices=PACKAGES)
    args.add_argument("--historical-labs-predecessor-code", type=int, choices=(5013, 5014))
    args.add_argument("manifest", type=Path)
    parsed = args.parse_args()
    try:
        check(parsed.manifest, parsed.channel, historical_labs_predecessor_code=parsed.historical_labs_predecessor_code)
    except (ValueError, OSError, ET.ParseError) as error:
        args.error(str(error))
    print(f"Verified {parsed.channel} installer manifest")
