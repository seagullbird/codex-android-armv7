"""Synthetic validation only: not a Codex build or Android execution test."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_candidate import validate

class Tests(unittest.TestCase):
    def fixture(self):
        digest = hashlib.sha256(b"synthetic package fixture").hexdigest()
        return {
            "schema_version": 1, "cloud_gate":"PASS", "target":"armv7-linux-androideabi",
            "android_api":30, "candidate_id":"synthetic-fixture", "upstream_sha":"1"*40,
            "workflow_commit":"2"*40, "package_sha256":digest, "executable_sha256":"3"*64,
            "artifact_url":"https://github.com/seagullbird/codex-android-armv7/releases/download/fixture/fixture.zip",
            "cloud_evidence":["SYNTHETIC TEST ONLY"]
        }

    def test_valid_synthetic_fixture(self):
        self.assertEqual(validate(self.fixture())["candidate_id"], "synthetic-fixture")

    def test_reject_unverified_gate(self):
        m = self.fixture(); m["cloud_gate"] = "PENDING"
        with self.assertRaises(ValueError): validate(m)

    def test_reject_wrong_abi_and_api(self):
        for field, bad in (("target","aarch64-linux-android"),("android_api",31)):
            m = self.fixture(); m[field] = bad
            with self.assertRaises(ValueError): validate(m)

    def test_reject_untrusted_url(self):
        for url in ("https://example.org/test.zip", "https://github.com/other/repo/releases/download/x/y.zip", "http://github.com/seagullbird/codex-android-armv7/releases/download/x/y"):
            m = self.fixture(); m["artifact_url"] = url
            with self.assertRaises(ValueError): validate(m)

    def test_reject_missing_evidence(self):
        m = self.fixture(); m["cloud_evidence"] = []
        with self.assertRaises(ValueError): validate(m)

    def test_package_hash_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifest = root / "manifest.json"; manifest.write_text(json.dumps(self.fixture()))
            package = root / "synthetic.zip"; package.write_bytes(b"synthetic package fixture")
            command = ["python3", str(Path(__file__).with_name("check_candidate.py")), "--manifest", str(manifest), "--package", str(package)]
            good = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(json.loads(good.stdout)["status"], "MANIFEST_AND_PACKAGE_SHA256_VALID")
            package.write_bytes(b"tampered fixture")
            bad = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)

if __name__ == "__main__":
    unittest.main()
