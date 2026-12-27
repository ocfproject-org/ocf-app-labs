#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify embedded Opal files and restore individual GLBs from the app runtime."""
from pathlib import Path
import base64
from hashlib import sha256
import json
import re
import struct

root = Path(__file__).resolve().parents[1]
app = root / 'update'
page = (app / 'android/app/src/stillwater/assets/stillwater/index.html').read_bytes()
receipt = json.loads((app / 'docs/third-party/stillwater/runtime-receipt.json').read_text())
assert sha256(page).hexdigest() == receipt['runtime_html_sha256']
assert len(page) == receipt['runtime_html_bytes']
assert sha256((root / 'build/opal.glsl').read_bytes()).hexdigest() == receipt['opal']['shader_sha256']
anchors = (root / 'models/anchors.json').read_bytes()
assert sha256(anchors).hexdigest() == receipt['reviewed_source_sha256']['models/anchors.json']
poses = json.loads(anchors)['poses']
bodies = json.loads(re.search(rb'<script id="assets" type="application/json">(.*?)</script>',page,re.S)[1])
assert set(bodies) == set(poses) == {'seated','standing','supine'}
for name, blob in bodies.items():
    raw = base64.b64decode(blob,validate=True)
    assert sha256(raw).hexdigest() == receipt['reviewed_source_sha256'][f'models/{name}.glb']
    magic, version, total, size, tag = struct.unpack_from('<4sIII4s',raw)
    assert magic == b'glTF' and version == 2 and total == len(raw) and tag == b'JSON'
    doc = json.loads(raw[20:20+size])
    assert doc['nodes'][0]['extras'] == poses[name]['frame']
    nodes = {n['name']:n for n in doc['nodes'][1:] if 'mesh' not in n}
    assert len(nodes) == 63
    assert sum(k.startswith('chakra-') for k in nodes) == 7
    for key,node in nodes.items():
        assert dict(node['extras'], position=node['translation']) == poses[name]['points'][key]
        assert len(node['translation']) == 3
    triangles = sum(doc['accessors'][mesh['primitives'][0]['indices']]['count']//3
                    for mesh in doc['meshes'])
    path = root / 'models' / (name+'.glb')
    if path.exists():
        assert path.read_bytes() == raw
    else:
        path.write_bytes(raw)
    print(name, triangles, 'triangles, 63 anchors,', sha256(raw).hexdigest())
