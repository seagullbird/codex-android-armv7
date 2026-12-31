"""Host-only checks for diagnostics and bounded process observation."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SpawnCapabilities(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "host C compiler unavailable")
    def test_host_diagnostic(self):
        # Remove only target/UID guards in a disposable *host* fixture to test
        # pipes/attributes/cwd and error reporting. The checked-in Android
        # source and target binary always enforce ARMv7 and shell UID 2000.
        source = (ROOT / "tests/spawn_capabilities.c").read_text()
        guard = ('#if !defined(__ANDROID__) || !defined(__arm__) || !defined(__ARM_ARCH_7A__)\n'
                 '#error Target must be Android ARMv7-A\n#endif\n'
                 '_Static_assert(sizeof(void *) == 4, "Expected 32-bit pointers");')
        uid_guard = "if (getuid() != 2000) return 1;"
        self.assertEqual(source.count(guard), 1)
        self.assertEqual(source.count(uid_guard), 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            host = root / "host.c"
            host.write_text(source.replace(guard, "").replace(uid_guard, ""))
            binary = root / "probe"
            cwd = root / "cwd"
            cwd.mkdir()
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", str(host),
                            "-ldl", "-o", str(binary)], check=True, capture_output=True, timeout=20)
            result = subprocess.run([str(binary), str(cwd)], cwd=root, text=True,
                                    capture_output=True, check=True, timeout=25)
            line = f"child uid={os.getuid()} group=1 cwd=1 env=1 sigpipe_default=1 mask=1 pipe_fds_closed=1"
            self.assertIn("arm_self_pipes_pgroup_signals spawn_errno=0", result.stdout)
            self.assertIn(line, result.stdout)
            self.assertIn("arm_self_pipes_pgroup_signals exit=0", result.stdout)
            if "addchdir_symbol=1" in result.stdout:
                self.assertIn("arm_self_chdir spawn_errno=0", result.stdout)
                self.assertIn("arm_self_chdir exit=0", result.stdout)
                self.assertEqual(result.stdout.count(line), 2)
            else:
                self.assertIn("arm_self_chdir unavailable", result.stdout)
            self.assertIn("missing_executable spawn_errno=2", result.stdout)


class BoundedExit(unittest.TestCase):
    def invoke(self, scenario, directory="/data/local/tmp/codex-armv7-repeat-1234"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb = root / "adb"
            adb.write_text(r'''#!/usr/bin/env bash
set -eu
[[ "$*" == 'shell -T ps -A -o PID,ARGS' ]] || exit 20
n=0
[[ ! -f "$COUNT" ]] || n=$(cat "$COUNT")
n=$((n+1)); printf '%s' "$n" > "$COUNT"
[[ "$SCENARIO" != error ]] || exit 17
echo 'PID ARGS'
echo '10 /data/local/tmp/other/codex app-server'
if [[ "$SCENARIO" == stuck || ( "$SCENARIO" == delayed && "$n" -lt 3 ) ]]; then
  echo '11 ndk_translation /data/local/tmp/codex-armv7-repeat-1234/codex app-server'
fi
''')
            adb.chmod(0o700)
            wait = root / "sleep"
            wait.write_text('#!/bin/sh\n[ "$1" = 1 ]\n')
            wait.chmod(0o700)
            env = dict(os.environ, PATH=str(root) + ":" + os.environ["PATH"],
                       COUNT=str(root / "count"), SCENARIO=scenario)
            result = subprocess.run(["bash", str(ROOT / "scripts/wait-candidate-exit.sh"),
                                     directory, str(root / "ps")], env=env,
                                    text=True, capture_output=True, timeout=10)
            count = int((root / "count").read_text()) if (root / "count").exists() else 0
            snapshots = len(list(root.glob("ps-poll-*.txt")))
            return result, count, snapshots

    def test_delayed_and_immediate_exit(self):
        for scenario, expected in [("clean", 1), ("delayed", 3)]:
            r, count, snapshots = self.invoke(scenario)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(count, expected)
            self.assertEqual(snapshots, expected)
            self.assertIn(f"CANDIDATE_EXIT_OBSERVED poll={expected - 1}", r.stdout)

    def test_stuck_and_transport_error_fail_closed(self):
        for scenario, expected_rc, expected_count in [("stuck", 1, 6), ("error", 17, 1)]:
            r, count, _ = self.invoke(scenario)
            self.assertEqual(r.returncode, expected_rc)
            self.assertEqual(count, expected_count)
            self.assertNotIn("CANDIDATE_EXIT_OBSERVED", r.stdout)
        r, count, _ = self.invoke("clean", "/other/path")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(count, 0)
