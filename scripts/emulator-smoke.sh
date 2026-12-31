#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
mode=${1:?probe or candidate}
mkdir -p "$root/logs"
dir="/data/local/tmp/codex-armv7-ci-$$"
adb wait-for-device
adb shell -T 'getprop ro.build.version.sdk; getprop ro.product.cpu.abilist; uname -a; id; cat /proc/meminfo' | tee "$root/logs/emulator-$mode.txt"
test "$(adb shell -T getprop ro.build.version.sdk | tr -d '\r\n')" = 30
test "$(adb shell -T id -u | tr -d '\r\n')" = 2000
adb shell -T "mkdir -m 700 '$dir'"
trap 'adb shell -T "rm -rf '\''$dir'\''" >/dev/null 2>&1 || true' EXIT
if [[ "$mode" == probe ]]; then
  adb push "$root/dist/probe" "$dir/probe"
  adb shell -T "chmod 700 '$dir/probe' && '$dir/probe'" | tee "$root/logs/probe-runtime.txt"
  grep -Fq 'ARMV7_ANDROID_PROBE_OK pointer_bits=32 uid=2000' "$root/logs/probe-runtime.txt"
  # Diagnostics only: isolate the translated ARM process-spawn path from
  # Codex's Rust/runtime/sandbox implementation. The candidate RPC remains mandatory.
  spawn_rc=0
  adb shell -T "'$dir/probe' --spawn-diagnostic" 2>&1 | tee "$root/logs/spawn-diagnostic.txt" || spawn_rc=$?
  printf 'spawn_diagnostic_rc=%s\n' "$spawn_rc" | tee -a "$root/logs/spawn-diagnostic.txt"

elif [[ "$mode" == candidate ]]; then
  adb push "$root/dist/codex" "$dir/codex"
  adb shell -T "chmod 700 '$dir/codex'; mkdir -m 700 '$dir/home' '$dir/tmp'; mkdir -m 700 '$dir/home/.codex'"
  cmd="cd '$dir' && export HOME='$dir/home' CODEX_HOME='$dir/home/.codex' TMPDIR='$dir/tmp' SHELL=/system/bin/sh && '$dir/codex'"
  adb shell -T "$cmd --version" | tee "$root/logs/codex-version.txt"
  adb shell -T "$cmd --help" | tee "$root/logs/codex-help.txt"
  adb shell -T "$cmd app-server --help" | tee "$root/logs/app-server-help.txt"
  adb shell -T "$cmd remote-control --help" | tee "$root/logs/remote-control-help.txt"
  python3 "$root/scripts/rpc-smoke.py" --output "$root/logs/app-server-rpc.jsonl" -- adb shell -T "$cmd app-server --listen stdio://"
  # Use this same boot and binary for the next two checks. Retain both
  # outcomes even if Android rejects the default command sandbox.
  exec_rc=0
  repeat_rc=0
  python3 "$root/scripts/rpc-smoke.py" --exec-uid --output "$root/logs/command-exec.jsonl" \
    -- adb shell -T "$cmd app-server --listen stdio://" || exec_rc=$?
  bash "$root/scripts/repeat-runtime-smoke.sh" 3 || repeat_rc=$?
  printf 'command_exec_rc=%s\nrepeat_rc=%s\n' "$exec_rc" "$repeat_rc" | tee "$root/logs/runtime-results.txt"
  (( exec_rc == 0 && repeat_rc == 0 )) || exit 1
else
  echo "Unknown mode $mode" >&2; exit 2
fi
