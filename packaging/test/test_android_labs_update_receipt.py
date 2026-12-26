# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import importlib
mod = importlib.import_module("android-labs-update-receipt")


class LabsReceiptTest(unittest.TestCase):
    def args(self):
        return SimpleNamespace(tag="v0.1.0-labs.13", previous_tag=mod.HISTORICAL_TAG,
            previous_sha256=mod.HISTORICAL_SHA, previous=Path("previous.apk"),
            build_tools=Path("tools"), analyzer=Path("analyzer"))

    def test_exact_monotonic_code_and_channel(self):
        self.assertEqual(mod.build_for_tag("v0.1.0-labs.13"), 5013)
        for wrong in ("v0.1.0-alpha.13", "v0.1.0-labs.013", "v0.1.0-labs.0",
                      "v0.1.0-labs.13/evil", "v0.1.1-labs.13"):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                mod.build_for_tag(wrong)

    def test_previous_version_and_known_bytes_required_before_signature_checks(self):
        for edit in ({"tag":"v0.1.0-labs.12"}, {"tag":"v0.1.0-labs.14"},
                     {"previous_sha256":"b"*64}, {"previous_tag":"v0.1.0-labs.11",
                      "tag":"v0.1.0-labs.12"}):
            args = self.args()
            vars(args).update(edit)
            with patch.object(mod, "sha", return_value=args.previous_sha256), \
                 patch.object(mod, "run", side_effect=AssertionError("untrusted predecessor")), \
                 self.assertRaises(ValueError):
                mod.verify_previous(args)

    def test_historical_previous_is_private_only_and_public_followup_is_public_only(self):
        args = self.args()
        with patch.object(mod,"sha",return_value=args.previous_sha256), \
             patch.object(mod,"run",return_value=""), patch.object(mod,"assert_signer"), \
             patch.object(mod,"check_identity"), patch.object(mod,"validate_manifest") as check:
            mod.verify_previous(args)
            check.assert_called_once_with(args.previous,args.analyzer,public=False)
            check.reset_mock()
            for code in (5013,5014):
                args.previous_tag = f"v0.1.0-labs.{code-5000}"
                args.tag = f"v0.1.0-labs.{code-4999}"
                args.previous_sha256 = mod.HISTORICAL_PUBLIC_PREDECESSORS[code]
                with patch.object(mod,"sha",return_value=args.previous_sha256):
                    mod.verify_previous(args)
                    check.assert_called_once_with(args.previous,args.analyzer,public=True,historical_labs_predecessor_code=code)
                    check.reset_mock()
            args.previous_tag = "v0.1.0-labs.15"
            args.tag = "v0.1.0-labs.16"
            args.previous_sha256 = "f"*64
            with patch.object(mod,"sha",return_value=args.previous_sha256):
                mod.verify_previous(args)
                check.assert_called_once_with(args.previous,args.analyzer,public=True)

    def test_historical_public_wrong_bytes_rejected_before_manifest_or_signer(self):
        for code in (5013,5014):
            args=self.args()
            args.previous_tag=f"v0.1.0-labs.{code-5000}"
            args.tag=f"v0.1.0-labs.{code-4999}"
            args.previous_sha256="f"*64
            with patch.object(mod,"sha",return_value=args.previous_sha256),                  patch.object(mod,"run",side_effect=AssertionError("wrong historical bytes")),                  self.assertRaisesRegex(ValueError,"pinned"):
                mod.verify_previous(args)


if __name__ == "__main__":
    unittest.main()
