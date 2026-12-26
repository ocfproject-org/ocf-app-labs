#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Ensure only the exact admitted native Stillwater viewer enters opted-in Labs."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import base64
import hashlib
import json
import re

def require(condition,message="Stillwater asset admission rejected"):
    if not condition: raise AssertionError(message)

def check(root:Path,apk:Path,present:bool):
    sha=lambda b:hashlib.sha256(b).hexdigest()
    with ZipFile(apk) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and z.testzip() is None)
        entries={p for p in names if 'stillwater' in p.lower()}
        if not present:
            require(entries==set(),f'Unexpected Stillwater asset: {entries}')
            return
        require(entries=={'assets/stillwater/index.html'},str(entries))
        require(not any(re.search(r'\.(blend|glb|mp4)$',p,re.I) for p in names),'Unexpected duplicated development/model or video files')
        receipt=json.loads((root/'docs/third-party/stillwater/runtime-receipt.json').read_text())
        expected=(root/'android/app/src/stillwater/assets/stillwater/index.html').read_bytes()
        actual=z.read('assets/stillwater/index.html')
        require(actual==expected and sha(actual)==receipt['runtime_html_sha256'])
        require(receipt['input_zip_sha256']=='0caf3d09139c3c92433e6ba69e35036e1907144eb74197d17df83d330e4432e4')
        match=re.search(rb'<script id="assets" type="application/json">(.*?)</script>',actual,re.S)
        require(match is not None)
        assets=json.loads(match.group(1))
        require(set(assets)=={'seated','standing','supine'})
        for pose,b64 in assets.items():
            require(sha(base64.b64decode(b64,validate=True))==receipt['reviewed_source_sha256'][f'models/{pose}.glb'])
        print('Exact embedded three GLBs and Labs-only runtime asset bytes verified.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('apk',type=Path)
    p.add_argument('--expect-present',action='store_true')
    args=p.parse_args();check(args.root,args.apk,args.expect_present)
