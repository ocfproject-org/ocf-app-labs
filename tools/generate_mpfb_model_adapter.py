#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recreate the exact three-pose Dart metadata from the admitted CC0 receipt.

Only the approved receipt and exact compressed asset source are accepted.
Run dart format lib/mpfb_humanoid_model.dart after regeneration.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / 'docs/third-party/mpfb-humanoid/receipt.json'
DATA = ROOT / 'lib/mpfb_humanoid_mesh_data.dart'
assert hashlib.sha256(RECEIPT.read_bytes()).hexdigest() == 'd1a88acac0a0b21ac1aa806662a1ef468b5541591cd6f4780ace0d77be6aedbb'
assert hashlib.sha256(DATA.read_bytes()).hexdigest() == 'f851b75a69aa9d0dbeab745ce872ebf77d21a625b806504979e305b049201440'
poses = json.loads(RECEIPT.read_text())['poses']
CENTERS = ['root', 'sacral', 'solarPlexus', 'heart', 'throat', 'thirdEye', 'crown']
def point(v):
    return 'EnergyPoint(' + ', '.join(repr(float(a)) for a in v) + ')'

lines = [
    '// MPFB CC0-derived assets; see docs/third-party/mpfb-humanoid/ATTRIBUTION.md.',
    '// Metadata generated from exact validated receipt.json (all three distinct poses).',
    "import 'visual_energy_model.dart';",
    "import 'mpfb_humanoid_mesh_data.dart';",
    '',
    'const mpfbEnergyHumanoid = EnergyHumanoidModel(',
    "  id:'mpfb-satin-meditation-v1',",
    '  standingMesh:mpfbStandingHumanoidMesh,',
    '  seatedMesh:mpfbSeatedHumanoidMesh,',
    '  supineMesh:mpfbSupineHumanoidMesh,',
]
for pose in ('standing', 'seated', 'supine'):
    row = poses[pose]
    anchors = row['anchors']
    prefix = pose + 'World' if pose == 'supine' else pose
    lower = 'lowerBound' if pose == 'standing' else prefix + 'LowerBound'
    upper = 'upperBound' if pose == 'standing' else prefix + 'UpperBound'
    lines += [
        f'  {prefix}Anchors:[',
        *[f'    {point(anchors[k]["position"])},' for k in CENTERS],
        '  ],',
        f'  {prefix}Feet:{point(anchors["rebal"]["return_center"])},',
        f'  {prefix}BodyMap:{{',
        *[f"    '{k}':{point(v)}," for k, v in anchors['livingBodyMap'].items()],
        '  },',
        f'  {lower}:{point(row["bounds_min"])},',
        f'  {upper}:{point(row["bounds_max"])},',
    ]
for pose in ('standing', 'seated', 'supine'):
    prefix = pose + 'World' if pose == 'supine' else pose
    lines += [f'  {prefix}InnerSeeds:[',
              *[f'    {point(poses[pose]["anchors"][c]["internal_position"])},'
                for c in CENTERS], '  ],']
lines += [');', '']
(ROOT / 'lib/mpfb_humanoid_model.dart').write_text('\n'.join(lines))
