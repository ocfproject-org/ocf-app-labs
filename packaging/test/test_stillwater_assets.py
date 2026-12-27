# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('stillwater_check',ROOT/'packaging/check-stillwater-assets.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class StillwaterAssetTest(unittest.TestCase):
    def test_ordinary_archive_no_asset_and_crossed_assets_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'synthetic.apk'
            with ZipFile(p,'w') as z:z.writestr('assets/flutter_assets/FontManifest.json','[]')
            mod.check(ROOT,p,False)
            with ZipFile(p,'a') as z:z.writestr('assets/stillwater/index.html','different')
            with self.assertRaises(AssertionError):mod.check(ROOT,p,False)
            with self.assertRaises(AssertionError):mod.check(ROOT,p,True)
    def test_exact_actual_asset_bytes_and_no_raw_model_or_blend(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'synthetic.apk'
            raw=(ROOT/'android/app/src/stillwater/assets/stillwater/index.html').read_bytes()
            with ZipFile(p,'w') as z:z.writestr('assets/stillwater/index.html',raw)
            with self.assertRaises(AssertionError):mod.check(ROOT,p,True)
            light=(ROOT/'android/app/src/stillwater/assets/stillwater-light-box/index.html').read_bytes()
            with ZipFile(p,'a') as z:z.writestr('assets/stillwater-light-box/index.html',light)
            with self.assertRaises(AssertionError):mod.check(ROOT,p,True)
            paths=(ROOT/'android/app/src/stillwater/assets/stillwater-paths/index.html').read_bytes()
            with ZipFile(p,'a') as z:z.writestr('assets/stillwater-paths/index.html',paths)
            mod.check(ROOT,p,True)
            with self.assertRaises(AssertionError):mod.check(ROOT,p,False)
            with ZipFile(p,'a') as z:z.writestr('assets/forbidden.glb','not allowed')
            with self.assertRaises(AssertionError):mod.check(ROOT,p,True)
if __name__=='__main__':unittest.main()
