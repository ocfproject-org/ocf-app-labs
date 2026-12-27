#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail closed on missing/changed exact Labs source or packaged reviewed notes."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
from zipfile import ZipFile
from bundled_changelog import verify_notes

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('localized', HERE / 'check-localized-release-notes.py')
localized = importlib.util.module_from_spec(spec)
spec.loader.exec_module(localized)
LOCALES = ('es', 'pt-BR', 'fr', 'zh-Hans')

def decode(data):
    return json.loads(data, object_pairs_hook=localized._unique_object)

def verify(root, version, apk=None):
    if not re.fullmatch(r'0\.1\.0-labs\.[1-9][0-9]*', version):
        raise ValueError('Invalid Labs version')
    source = (root / 'CHANGELOG.md').read_bytes()
    verify_notes(source, version)
    chapter = [part for part in re.split(r'(?m)^## ', source.decode())[1:]
               if part.split()[:1] == [version]]
    if len(chapter) != 1:
        raise ValueError('Exact unique Labs chapter required')
    # Existing ordinary checker has intentionally alpha-only version validation.
    # Use its identical paragraph rules with a synthetic alpha identity, then
    # restore the exact original Labs heading before calculating the digest.
    title = chapter[0].partition('\n')[0]
    synthetic = '0.1.0-alpha.1'
    body = chapter[0].replace(version, synthetic, 1)
    parsed = localized.parse_release_notes('## ' + body)[synthetic]
    expected = {version: {'title': title, 'blocks': parsed['blocks']}}
    digest = localized.fingerprint(title, parsed['blocks'])
    records = []
    for path in (root / 'release-notes').glob('labs-*-reviewed-draft.json'):
        record = decode(path.read_bytes())
        if record.get('version') == version: records.append(record)
    if len(records) != 1:
        raise ValueError('Exactly one reviewed Labs note receipt is required')
    r = records[0]
    if (r.get('schema') != 1 or r.get('title') != title or r.get('blocks') != parsed['blocks'] or
            r.get('source_sha256') != digest or set(r.get('locales', {})) != set(LOCALES)):
        raise ValueError('Reviewed Labs receipt does not match exact chapter and required locales')
    for locale in LOCALES:
        path = f'assets/help/release-notes-{locale}.json'
        raw = (root / path).read_bytes()
        pack = decode(raw)
        localized.validate(expected, pack, locale, [version])
        if pack['notes'][version] != r['locales'][locale]:
            raise ValueError(f'Reviewed {locale} Labs note differs from bundled source')
        if apk:
            with ZipFile(apk) as z:
                member = 'assets/flutter_assets/' + path
                if z.namelist().count(member) != 1 or z.read(member) != raw:
                    raise ValueError(f'Packaged {locale} Labs note differs from source')
    return digest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('version')
    parser.add_argument('--apk', type=Path)
    args = parser.parse_args()
    print('LABS_REVIEWED_NOTES_PASS', verify(args.root, args.version, args.apk))
