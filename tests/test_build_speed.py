"""Exercise the CLI-only shortcut, cache boundaries and build failure path offline."""
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


scripts = Path(__file__).resolve().parents[1] / "scripts"
v8 = runpy.run_path(str(scripts / "cli-v8.py"))
cache = runpy.run_path(str(scripts / "cache-deps.py"))
rev, url = v8["REV"], v8["URL"]


class BuildSpeed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / ".upstream" / "codex-rs"
        self.root.mkdir(parents=True)
        meta = self.base / ".v8-meta"
        meta.mkdir()
        (meta / "Cargo.toml").write_text('[package]\nname = "v8"\nversion = "152.2.0"\n')
        self.manifest = self.root / "Cargo.toml"
        self.manifest.write_text(f'[patch.crates-io]\nv8 = {{ git = "{url}", rev = "{rev}" }}\n')
        self.lock = self.root / "Cargo.lock"
        self.lock.write_text('[[package]]\nname = "v8"\nversion = "152.2.0"\n'
                             f'source = "git+{url}?rev={rev}#{rev}"\n'
                             '[[package]]\nname = "other"\nsource = "keep-me"\n')

    def test_cli_only(self):
        v8["use_local"](self.root, lambda: "codex-cli v0.0.0\nother v1\n")
        self.assertIn('path = "../../.v8-meta"', self.manifest.read_text())
        self.assertNotIn(rev, self.lock.read_text())
        self.assertIn('source = "keep-me"', self.lock.read_text())

    def test_revert_both_files_when_unsupported(self):
        original = [p.read_bytes() for p in (self.manifest, self.lock)]
        for case in ("", "codex-cli v0\nv8 v152.2.0\n", "other v1", None):
            def inspect():
                if case is None:
                    raise subprocess.CalledProcessError(101, "cargo")
                return case
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                v8["use_local"](self.root, inspect)
            self.assertEqual(original, [p.read_bytes() for p in (self.manifest, self.lock)])

    def test_wrong_pin_untouched(self):
        self.lock.write_text(self.lock.read_text().replace(rev, "a" * 40))
        before = self.lock.read_bytes()
        with self.assertRaises(ValueError):
            v8["use_local"](self.root, lambda: "codex-cli v0")
        self.assertEqual(before, self.lock.read_bytes())
        self.assertIn(rev, self.manifest.read_text())

    def test_cache_scope(self):
        target = self.root.parent / "target-android-armv7"
        target.mkdir()
        doc = json.dumps(dict(target_directory=str(target), workspace_members=["A", "B"],
                              packages=[dict(name="codex-cli", id="A"), dict(name="local", id="B"),
                                        dict(name="other", id="C")]))
        with patch("subprocess.run") as run, patch("subprocess.check_output") as out:
            with self.assertRaises(ValueError):
                cache["prune"](self.root, self.base)
            run.assert_not_called()
            for size, ready in [(3072, True), (3073, False)]:
                out.side_effect = [doc, str(size)]
                self.assertEqual(cache["prune"](self.root, target), ready)
                args = run.call_args[0][0]
                self.assertEqual(args[:2], ["cargo", "clean"])
                self.assertEqual(args[-4:], ["-p", "codex-cli", "-p", "local"])
                self.assertNotIn("other", args)
            binary = target / "armv7-linux-androideabi/release/codex"
            binary.parent.mkdir(parents=True)
            binary.touch()
            out.side_effect = [doc]
            with self.assertRaises(ValueError):
                cache["prune"](self.root, target)

    def test_build_keeps_errors_fatal(self):
        script = (scripts / "build-baseline.sh").read_text()
        body = script[script.index("jobs=$(nproc)"):script.index("install -m 755")]
        (self.base / "logs").mkdir()
        for cpus, memory, expected in [(8, 15, 4), (2, 16, 2), (8, 7, 2), (8, 1, 1)]:
            setup = f"""set -euo pipefail
root=$PWD
unset CARGO_BUILD_JOBS
nproc() {{ echo {cpus}; }}
awk() {{ echo {memory // 3}; }}
cargo() {{ echo "$CARGO_BUILD_JOBS $*"; return 101; }}
"""
            result = subprocess.run(["bash", "-c", setup + body + "echo BAD"], cwd=self.base,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 101, result.stderr)
            self.assertIn(f"{expected} build --locked --keep-going", result.stdout)
            self.assertNotIn("BAD", result.stdout)

    def test_optimization_profiles(self):
        script = (scripts / "build-baseline.sh").read_text()
        body = script[script.index('case "${ARMV7_BUILD_PROFILE'):script.index("# Continue independent")]
        (self.base / "logs").mkdir()
        for name in ("", "release", "iteration", "invalid"):
            setup = """set -euo pipefail
root=$PWD
unset CARGO_PROFILE_RELEASE_LTO CARGO_PROFILE_RELEASE_OPT_LEVEL CARGO_PROFILE_RELEASE_CODEGEN_UNITS
ARMV7_BUILD_PROFILE=$1
"""
            report = 'echo "${CARGO_PROFILE_RELEASE_LTO:-_} ${CARGO_PROFILE_RELEASE_OPT_LEVEL:-_} ${CARGO_PROFILE_RELEASE_CODEGEN_UNITS:-_}"'
            r = subprocess.run(["bash", "-c", setup + body + report, "test", name],
                               cwd=self.base, text=True, capture_output=True)
            if name == "invalid":
                self.assertEqual(r.returncode, 2)
            else:
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.splitlines()[-1], "off 1 16" if name == "iteration" else "_ _ _")
