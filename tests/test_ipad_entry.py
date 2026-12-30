"""Test a-Shell entry via dash with a fake mailbox and fake CLI only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

class Shortcut(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        shutil.copy(Path(__file__).resolve().parents[1] / 'handoff/ipad-once.sh', self.d)
        (self.d / 'check_candidate.py').write_text("""
import os, sys
if "--help" in sys.argv: sys.exit(0)
print(os.environ["RESULT"])
sys.exit(int(os.environ["RC"]))
""")
        cli = self.d / "codex"
        cli.write_text("""#!/bin/sh
if [ "$1" = login ]; then echo "Logged in using ChatGPT" >&2; exit 0; fi
if [ "$2" = --help ]; then exit 0; fi
test "$1" = exec || exit 1
echo run >> calls
exit "$EXEC_RC"
""")
        cli.chmod(0o700)
        self.data = dict(status="MANIFEST_VALID_PACKAGE_NOT_CHECKED", candidate_id="demo", package_sha256="1"*64)

    def invoke(self, *args, rc=0, model=0):
        env = dict(PATH=str(self.d)+os.pathsep+os.environ["PATH"], RESULT=json.dumps(self.data), RC=str(rc), EXEC_RC=str(model))
        return subprocess.run(["dash", "ipad-once.sh", *args], env=env, cwd=self.d, capture_output=True).returncode

    def test_no_model(self):
        self.assertEqual(self.invoke("--probe"), 0)
        self.assertEqual(self.invoke(rc=3), 0)
        self.assertEqual(self.invoke(rc=2), 2)
        self.assertEqual(self.invoke("untrusted notification"), 2)
        self.data["candidate_id"] = "../bad"
        self.assertEqual(self.invoke(), 2)
        self.assertFalse((self.d/"calls").exists())

    def test_once(self):
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(self.invoke(), 0)
        self.assertEqual((self.d/"calls").read_text(), "run\n")

    def test_stopped_or_failed(self):
        stop = self.d / "STOP"
        stop.touch()
        self.assertEqual(self.invoke(), 0)
        self.assertFalse((self.d/"calls").exists())
        stop.unlink()
        self.assertEqual(self.invoke(model=1), 2)
        self.assertEqual(self.invoke(), 0)
        self.assertEqual((self.d/"calls").read_text(), "run\n")
