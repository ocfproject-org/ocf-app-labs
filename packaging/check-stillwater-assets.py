#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Ensure only the exact admitted native Stillwater viewer enters opted-in Labs."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import argparse
import base64
import hashlib
import json
import re
import struct

def require(condition,message="Stillwater asset admission rejected"):
    if not condition: raise AssertionError(message)

def check_light_box_models(models):
    # Require every established ID and the new crystal ball. A same-sized
    # manifest containing a typo or a substitute mesh must fail admission.
    ids=('thought','concern','distraction','pain','physical','money','work',
         'stress','fear','time','relationship','memory','expectations')
    require(set(models)=={f'models/symbols/{key}.glb' for key in ids},
            'Unexpected conversion box symbol manifest')

def check(root:Path,apk:Path,present:bool):
    sha=lambda b:hashlib.sha256(b).hexdigest()
    with ZipFile(apk) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and z.testzip() is None)
        entries={p for p in names if 'stillwater' in p.lower() or 'energy-bar' in p.lower() or 'energy_bar' in p.lower()}
        if not present:
            require(entries==set(),f'Unexpected Stillwater asset: {entries}')
            return
        require(entries=={'assets/stillwater/index.html','assets/stillwater-light-box/index.html','assets/stillwater-paths/index.html'},str(entries))
        require(not any(re.search(r'\.(blend|glb|mp4)$',p,re.I) for p in names),'Unexpected duplicated development/model or video files')
        receipt=json.loads((root/'docs/third-party/stillwater/runtime-receipt.json').read_text())
        expected=(root/'android/app/src/stillwater/assets/stillwater/index.html').read_bytes()
        actual=z.read('assets/stillwater/index.html')
        require(actual==expected and sha(actual)==receipt['runtime_html_sha256'])
        pace_digest=sha((root/'tools/renderer_frame_pacing.py').read_bytes())
        require(receipt['frame_pacing_adapter_sha256']==pace_digest)
        require(receipt['energy_ball_geometry']['adapter_sha256']==
                sha((root/'tools/energy_ball_geometry.py').read_bytes()))
        require(receipt['input_zip_sha256']=='0caf3d09139c3c92433e6ba69e35036e1907144eb74197d17df83d330e4432e4')
        match=re.search(rb'<script id="assets" type="application/json">(.*?)</script>',actual,re.S)
        require(match is not None)
        assets=json.loads(match.group(1))
        require(set(assets)=={'seated','standing','supine'})
        for pose,b64 in assets.items():
            require(sha(base64.b64decode(b64,validate=True))==receipt['reviewed_source_sha256'][f'models/{pose}.glb'])
        if 'opal' in receipt:
            opal_root=root/'docs/third-party/opal'
            source=json.loads((opal_root/'receipt.json').read_text())
            require(source['kit_sha256']=='9467fbbec2d326297d72709dc531948a285ef61ddd80888dc85a26c53d5c6d8e')
            require(source['base_revision']=='be060d6129b248232eb005b8cd86f878dc150fab' and source['user_authorized_public_authored_source'] is True)
            for name,digest in source['source_files_sha256'].items():
                relative=PurePosixPath(name)
                require(not relative.is_absolute() and '..' not in relative.parts)
                item=opal_root/name
                require(item.is_file() and not item.is_symlink() and item.resolve().is_relative_to(opal_root.resolve()))
                require(sha(item.read_bytes())==digest, 'Opal public source differs: '+name)
            anchors_raw=(opal_root/'models/anchors.json').read_bytes()
            require(sha(anchors_raw)==receipt['reviewed_source_sha256']['models/anchors.json'])
            require(sha((opal_root/'build/opal.glsl').read_bytes())==receipt['opal']['shader_sha256'])
            anchors=json.loads(anchors_raw)['poses']
            require(set(anchors)==set(assets))
            for pose,b64 in assets.items():
                raw=base64.b64decode(b64,validate=True)
                require(raw==(opal_root/'models'/f'{pose}.glb').read_bytes())
                magic,version,total,size,tag=struct.unpack_from('<4sIII4s',raw)
                require(magic==b'glTF' and version==2 and total==len(raw) and tag==b'JSON')
                document=json.loads(raw[20:20+size]); frame=anchors[pose]
                require(document['nodes'][0]['extras']==frame['frame'])
                nodes={n['name']:n for n in document['nodes'][1:] if 'mesh' not in n}
                require(len(nodes)==63 and set(nodes)==set(frame['points']))
                require(sum(name.startswith('chakra-') for name in nodes)==7)
                for name,node in nodes.items():
                    require(len(node['translation'])==3 and dict(node['extras'],position=node['translation'])==frame['points'][name])
            print('Exact three sculpted Opal GLBs and all 189 attachment anchors verified against public source.')
        if 'energy_bar' in receipt:
            e=receipt['energy_bar']
            require(e['kit_sha256']=='ac3d6ef1a8b25f2c019c96e2bb52b4f8c2c93a059f28840a0009858e6b9183b1')
            require(e['redistribution'].startswith('User confirmed public redistribution'))
            for begin,end,name,key in [
                (b'/* ENERGY_BAR_KERNEL_BEGIN */\n',b'/* ENERGY_BAR_KERNEL_END */','energy-bar.js','kernel_sha256'),
                (b'/* ENERGY_BAR_LESSON_BEGIN */',b'/* ENERGY_BAR_LESSON_END */','lesson.json','lesson_sha256')]:
                require(actual.count(begin)==actual.count(end)==1)
                payload=actual.split(begin,1)[1].split(end,1)[0]
                require(sha(payload)==e[key] and payload==(root/'docs/third-party/energy-bar'/name).read_bytes())
            require(e['translations_sha256']==sha((root/'docs/third-party/energy-bar/translations.json').read_bytes()))
            print('Exact supplied Energy Bar kernel, captions, and Labs-only admission receipt verified.')
        light_receipt=json.loads((root/'docs/third-party/stillwater-light-box/runtime-receipt.json').read_text())
        light=z.read('assets/stillwater-light-box/index.html')
        require(light==(root/'android/app/src/stillwater/assets/stillwater-light-box/index.html').read_bytes())
        require(sha(light)==light_receipt['runtime_html_sha256'])
        require(light_receipt['kit_sha256']=='6a9f773517931ed2f646de9c913b94bd993c5a37730b1779efd552ec59c7c32a')
        payload=re.search(rb'const data=(\{.*?\}), guide=',light,re.S)
        require(payload is not None)
        bundled=json.loads(payload.group(1))
        require(set(bundled)=={'box','tokens','noise'})
        for name,digest in light_receipt['source_models'].items():
            require(sha(base64.b64decode(bundled[name],validate=True))==digest)
        require(sha(base64.b64decode(bundled['noise'],validate=True))==light_receipt['fields_sha256'])
        check_light_box_models(light_receipt['symbol_models'])
        # The public editable source and admitted runtime must describe the
        # same user-provided kit, not just a same-sized symbol manifest.
        light_source=root/'docs/third-party/stillwater-light-box/source-kit'
        source_receipt=json.loads((light_source.parent/'public-source-receipt.json').read_text())
        require(source_receipt['original_zip_sha256']==light_receipt['kit_sha256'])
        require(source_receipt['user_authorized_public_authored_source'] is True)
        for name,digest in source_receipt['members_sha256'].items():
            relative=PurePosixPath(name)
            require(not relative.is_absolute() and '..' not in relative.parts)
            item=light_source/name
            require(item.is_file() and not item.is_symlink() and item.resolve().is_relative_to(light_source.resolve()))
            require(sha(item.read_bytes())==digest, 'Public source differs: '+name)
        for name,digest in light_receipt['symbol_models'].items():
            require(sha((light_source/name).read_bytes())==digest)
        for name,digest in light_receipt['source_models'].items():
            require(sha((light_source/'models'/f'{name}.glb').read_bytes())==digest)
        guide, _=json.JSONDecoder().raw_decode(light[payload.end():].decode('utf-8'))
        template=json.loads((light_source/'src/templates.json').read_text())
        require(guide['objects']==template, 'Authored template registry differs from runtime')
        # New reviewed templates may be added without migrating saved slots.
        require(len(template['shapes'])>=10 and len(template['suggestions'])>=14)
        ids={shape['id'] for shape in template['shapes']}
        require(len(ids)==len(template['shapes']) and {'coin','card'}<=ids)
        require(all(row[0] in ids for row in template['suggestions']))

        for path,key in [('locales.tsv','locale_sha256'),('locale.js','locale_adapter_sha256'),
                         ('embedded.js','embedded_js_sha256'),('embedded.css','embedded_css_sha256')]:
            require(sha((root/'tools/light-box'/path).read_bytes())==light_receipt[key])
        language_payload=re.search(rb'const localeCatalog=(\{.*?\});\n',light,re.S)
        require(language_payload is not None)
        mapping=json.loads(language_payload.group(1))
        require(set(mapping)=={'en','es','pt','fr','zh'})
        require(all(set(loc)==set(mapping['en']) and all(loc.values()) for loc in mapping.values()))
        require(mapping['en']['symbol_fear']=='Bogeyman' and mapping['en']['color_18']=='Rose')
        require(mapping['en']['symbol_expectations']=='Expectations')

        paths_receipt=json.loads((root/'docs/third-party/stillwater-paths/runtime-receipt.json').read_text())
        paths=z.read('assets/stillwater-paths/index.html')
        require(paths==(root/'android/app/src/stillwater/assets/stillwater-paths/index.html').read_bytes())
        require(sha(paths)==paths_receipt['runtime_html_sha256'])
        require(paths_receipt['frame_pacing_adapter_sha256']==pace_digest)
        require(paths_receipt['kit_sha256']=='3c9b713979c14a807a3036d183b899c7515f48c61e404da391d372231f8ef5a7')
        require(sha((root/'tools/paths/embedded.js').read_bytes())==paths_receipt['adapter_sha256'])
        data_paths=re.search(rb'const data=(\{.*?\}), guide=',paths,re.S)
        require(data_paths is not None)
        data=json.loads(data_paths.group(1))
        require(set(data)=={'noise','tiles'})
        require(sha(base64.b64decode(data['noise'],validate=True))==paths_receipt['noise_sha256'])
        require(set(data['tiles'])=={'surf','beach','forest','meadow','cave','passage','falls','aurora'})
        for name,value in data['tiles'].items():
            require(sha(base64.b64decode(value,validate=True))==paths_receipt['tile_sha256'][name])
        print('Exact eight authored Paths live backgrounds admitted only in isolated Labs.')
        print('Exact authored flight and conversion-box meshes, noise field and Labs-only asset verified.')
        print('Exact embedded three GLBs and Labs-only runtime asset bytes verified.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('apk',type=Path)
    p.add_argument('--expect-present',action='store_true')
    args=p.parse_args();check(args.root,args.apk,args.expect_present)
