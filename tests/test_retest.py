"""Offline fixtures for the optional retest of a successful CLI."""
import hashlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
import zipfile

code = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/retest.py"))
SHA = hashlib.sha256(b"cli").hexdigest()


class RuntimeOnly(unittest.TestCase):
    def setUp(self):
        self.prior = dict(id=73, conclusion="success", head_sha="a"*40, event="push",
                          run_attempt=1, repository={"id": 8})
        self.req = dict(previous_run=73, reason="next-gate", retest=dict(artifact_id=99, executable_sha256=SHA))
        self.jobs = [dict(name=n, conclusion="success") for n in
                     ("authorize-build", "codex-build", "android-probe", "candidate-smoke")]
        self.art = dict(id=99, name="unverified-codex-cli", digest="sha256:"+"b"*64, expired=False,
                        workflow_run=dict(id=73, head_sha="a"*40, head_branch="main",
                                          repository_id=8, head_repository_id=8))

    def get(self, path):
        return {"runs/73/attempts/1/jobs": {"jobs": self.jobs}, "artifacts/99": self.art}[path]

    def test_provenance(self):
        self.assertEqual(code["verify"](self.req, self.prior, self.get), self.art["digest"])
        for target, key, bad in [
            (self.prior, "event", "workflow_dispatch"), (self.prior, "conclusion", "failure"),
            (self.req, "reason", "fix"), (self.req, "previous_run", 13),
            (self.req["retest"], "artifact_id", True), (self.req["retest"], "executable_sha256", "no"),
            (self.jobs[1], "conclusion", "skipped"), (self.jobs[3], "conclusion", "failure"),
            (self.art, "expired", True), (self.art, "digest", ""), (self.art, "name", "logs"),
            (self.art["workflow_run"], "id", 33), (self.art["workflow_run"], "head_branch", "feature"),
            (self.art["workflow_run"], "head_sha", "e"*40), (self.art["workflow_run"], "head_repository_id", 20)
        ]:
            with self.subTest(key=key, value=bad):
                original = target[key]
                target[key] = bad
                with self.assertRaises(ValueError):
                    code["verify"](self.req, self.prior, self.get)
                target[key] = original

    def check(self, filenames, bad_digest=False, sha=SHA):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as z:
            for name in filenames:
                z.writestr(name, b"cli")
        digest = "sha256:" + hashlib.sha256(archive.getvalue()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "codex"
            code["extract"](archive, "bad" if bad_digest else digest, sha, dest)
            self.assertEqual(dest.read_bytes(), b"cli")

    def test_identity(self):
        self.check(["codex"])
        for names in ([], ["../codex"], ["bin/codex"], ["codex", "extra"]):
            with self.assertRaises(ValueError):
                self.check(names)
        with self.assertRaises(ValueError):
            self.check(["codex"], bad_digest=True)
        with self.assertRaises(ValueError):
            self.check(["codex"], sha="b"*64)
