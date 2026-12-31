#!/usr/bin/env python3
"""Select an API-30 test image only from complete local probe evidence.

This does not certify Codex, change any security policy, or replace its RPC gate.
"""
import os
from pathlib import Path
import re


SPAWN_OK = ["posix_spawn errno=0", "2000", "posix_spawn exit=0",
            "2000", "fork_execv exit=0", "spawn_diagnostic_rc=0"]


def choose_arch(outcome, alternate):
    """The x86 alternative is optional; any uncertainty retains x86_64."""
    if outcome != "success":
        return "x86_64"
    try:
        preflight = (alternate / "emulator-probe.txt").read_text().splitlines()
        probe = (alternate / "probe-runtime.txt").read_text().splitlines()
        spawn = (alternate / "spawn-diagnostic.txt").read_text().splitlines()
    except (OSError, UnicodeError):
        return "x86_64"
    if (len(preflight) < 4 or preflight[0] != "30"
            or preflight[1].split(",")[0] != "x86"
            or "armeabi-v7a" not in preflight[1].split(",")
            or not preflight[3].startswith("uid=2000(shell) ")
            or len(probe) != 1
            or not re.fullmatch(r"ARMV7_ANDROID_PROBE_OK pointer_bits=32 uid=2000 kernel=\S+ machine=\S+", probe[0])
            or spawn != SPAWN_OK):
        return "x86_64"
    return "x86"


if __name__ == "__main__":
    arch = choose_arch(os.environ.get("ALTERNATE_OUTCOME"), Path("logs/x86"))
    print(f"Selected API-30 smoke image: {arch}")
    Path("logs/smoke-image.txt").write_text(arch + "\n")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"arch={arch}\n")
