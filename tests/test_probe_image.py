"""Offline evidence selector tests. No ADB, emulator, or network access."""
from pathlib import Path
import os
import runpy
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SELECT = runpy.run_path(str(ROOT / "scripts/select-probe-image.py"))
choose = SELECT["choose_arch"]


class ProbeImage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.files = {
            "emulator-probe.txt": "30\nx86,armeabi-v7a,armeabi\nLinux localhost kernel i686\nuid=2000(shell) gid=2000(shell)\n",
            "probe-runtime.txt": "ARMV7_ANDROID_PROBE_OK pointer_bits=32 uid=2000 kernel=kernel machine=i686\n",
            "spawn-diagnostic.txt": "posix_spawn errno=0\n2000\nposix_spawn exit=0\n2000\nfork_execv exit=0\nspawn_diagnostic_rc=0\n",
        }
        for name, value in self.files.items():
            (self.path / name).write_text(value)

    def test_complete_verified_alternate(self):
        self.assertEqual(choose("success", self.path), "x86")
        for outcome in ("failure", "skipped", "cancelled", None, "SUCCESS"):
            self.assertEqual(choose(outcome, self.path), "x86_64")

    def test_missing_or_wrong_evidence(self):
        for name, changes in {
            "emulator-probe.txt": [("30\n", "31\n"), ("x86,", "x86_64,x86,"),
                                   ("armeabi-v7a,", ""), ("2000(shell)", "0(root)")],
            "probe-runtime.txt": [("32", "64"), ("2000", "0"), ("kernel", "")],
            "spawn-diagnostic.txt": [("2000\nfork_execv exit=0", "fork errno=14"),
                                     ("2000", "0"), ("exit=0", "exit=1"),
                                     ("spawn_diagnostic_rc=0", "spawn_diagnostic_rc=1"),
                                     ("fork_execv exit=0", "fork_execv signal=9")],
        }.items():
            path = self.path / name
            path.unlink()
            self.assertEqual(choose("success", self.path), "x86_64")
            for old, new in changes:
                with self.subTest(name=name, old=old, new=new):
                    path.write_text(self.files[name].replace(old, new))
                    self.assertEqual(choose("success", self.path), "x86_64")
            path.write_text(self.files[name])
        # Even a valid-looking success line appended to an actual failed probe
        # cannot select the alternate image.
        p = self.path / "spawn-diagnostic.txt"
        p.write_text(self.files[p.name] + "fork errno=14\n")
        self.assertEqual(choose("success", self.path), "x86_64")

    def test_gate_remains_mandatory(self):
        workflow = (ROOT / ".github/workflows/ci-first-pass.yml").read_text()
        self.assertIn("arch: ${{ needs.android-probe.outputs.smoke_arch }}", workflow)
        self.assertIn("ARMV7_PROBE_VARIANT=x86 bash scripts/emulator-smoke.sh probe", workflow)
        candidate = workflow.split("  candidate-smoke:\n", 1)[1]
        self.assertNotIn("continue-on-error", candidate)
        self.assertIn("needs.android-probe.result == 'success'", candidate)
        self.assertIn("script: bash scripts/emulator-smoke.sh candidate", candidate)
        smoke = (ROOT / "scripts/emulator-smoke.sh").read_text()
        self.assertIn('(( exec_rc == 0 && repeat_rc == 0 )) || exit 1', smoke)
        self.assertIn('x86) logdir="$root/logs/x86"', smoke)

    def test_probe_evidence_isolated(self):
        # Exercise the actual probe shell harness with a fake adb, never a device.
        root = self.path / "mock-repo"
        (root / "scripts").mkdir(parents=True)
        (root / "bin").mkdir()
        shutil.copy(ROOT / "scripts/emulator-smoke.sh", root / "scripts")
        adb = root / "bin/adb"
        adb.write_text(r'''#!/usr/bin/env bash
set -eu
case "$*" in
  'wait-for-device'|push*|*"mkdir -m 700"*|*"rm -rf"*) ;;
  *'getprop ro.build.version.sdk; getprop'*)
    printf '30\n%s,armeabi-v7a,armeabi\nLinux localhost kernel i686\nuid=2000(shell) gid=2000(shell)\n' "$FAKE_ARCH" ;;
  'shell -T getprop ro.build.version.sdk') echo 30 ;;
  'shell -T id -u') echo 2000 ;;
  *'chmod 700'*'/probe'*) echo 'ARMV7_ANDROID_PROBE_OK pointer_bits=32 uid=2000 kernel=kernel machine=i686' ;;
  *'--spawn-diagnostic'*)
    printf 'posix_spawn errno=0\n2000\nposix_spawn exit=0\n'
    if [[ "$FAKE_ARCH" == x86 ]]; then printf '2000\nfork_execv exit=0\n'; else echo 'fork errno=14'; fi ;;
  *) echo "Unexpected mock adb call" >&2; exit 3 ;;
esac
''')
        adb.chmod(0o700)
        for arch in ("x86_64", "x86"):
            env = dict(os.environ, PATH=str(root / "bin") + ":" + os.environ["PATH"],
                       ARMV7_PROBE_VARIANT=arch, FAKE_ARCH=arch)
            result = subprocess.run(["bash", str(root / "scripts/emulator-smoke.sh"), "probe"],
                                    env=env, text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fork errno=14", (root / "logs/spawn-diagnostic.txt").read_text())
        self.assertEqual(choose("success", root / "logs/x86"), "x86")
