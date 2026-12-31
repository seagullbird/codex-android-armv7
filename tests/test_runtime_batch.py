"""Offline protocol cases. No ADB, real commands, authentication or model calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
PEER = r"""
import json, sys
def receive():
    return json.loads(sys.stdin.readline())
def respond(data):
    print(json.dumps(data), flush=True)

assert receive()["method"] == "initialize"
respond({"id": 1, "result": {"userAgent": "mock"}})
assert receive() == {"method": "initialized"}
assert receive() == {"id": 2, "method": "command/exec",
                     "params": {"command": ["/system/bin/id", "-u"], "timeoutMs": 10000}}
respond({"method": "server/notification", "params": {}})
respond(json.loads(sys.argv[1]))
assert sys.stdin.read() == ""
sys.exit(int(sys.argv[2]))
"""


class CommandExec(unittest.TestCase):
    response = {"exitCode": 0, "stdout": "2000\n", "stderr": ""}

    def invoke(self, response, exit_status=0):
        with tempfile.TemporaryDirectory() as d:
            return subprocess.run(
                [sys.executable, str(SCRIPTS / "rpc-smoke.py"), "--output", d + "/rpc.jsonl",
                 "--exec-uid", "--", sys.executable, "-c", PEER, json.dumps(response), str(exit_status)],
                text=True, capture_output=True, timeout=10)

    def test_all_rpc_invocations_explicit_stdio_and_home(self):
        for name in ("emulator-smoke.sh", "repeat-runtime-smoke.sh"):
            script = (SCRIPTS / name).read_text()
            self.assertIn("mkdir -m 700", script)
            self.assertIn("'$dir/home/.codex'", script)
            self.assertNotIn('$cmd app-server"', script)
            self.assertIn('$cmd app-server --listen stdio://"', script)

    def test_shell_uid_and_clean_exit(self):
        result = self.invoke({"id": 2, "result": self.response})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("APP_SERVER_COMMAND_EXEC_OK uid=2000", result.stdout)

    def test_failures(self):
        for change in ({"exitCode": 1}, {"exitCode": False}, {"stderr": "rejected"},
                       {"stdout": "0\n"}, {"stdout": "2000\nextra"}):
            with self.subTest(change=change):
                result = self.invoke({"id": 2, "result": {**self.response, **change}})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("did not confirm", result.stderr)
                self.assertNotIn("APP_SERVER_COMMAND_EXEC_OK", result.stdout)
        denied = self.invoke({"id": 2, "error": {"code": -32000, "message": "denied"}})
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("not a result", denied.stderr)
        self.assertNotEqual(self.invoke({"id": 2, "result": self.response}, 1).returncode, 0)
