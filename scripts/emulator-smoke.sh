#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
mode=${1:?probe or candidate}
logdir="$root/logs"
# Preserve both images' evidence; never let the exploratory image overwrite
# the mandatory reference probe. Candidate logs stay in their original location.
if [[ "$mode" == probe ]]; then
  case "${ARMV7_PROBE_VARIANT:-x86_64}" in
    x86_64) ;;
    x86) logdir="$root/logs/x86" ;;
    *) echo 'Invalid probe variant' >&2; exit 2 ;;
  esac
fi
mkdir -p "$logdir"
dir="/data/local/tmp/codex-armv7-ci-$$"
adb wait-for-device
adb shell -T 'getprop ro.build.version.sdk; getprop ro.product.cpu.abilist; uname -a; id; cat /proc/meminfo' | tee "$logdir/emulator-$mode.txt"
test "$(adb shell -T getprop ro.build.version.sdk | tr -d '\r\n')" = 30
test "$(adb shell -T id -u | tr -d '\r\n')" = 2000
if [[ "$mode" == candidate && -n "${ARMV7_SMOKE_ARCH:-}" ]]; then
  case "$ARMV7_SMOKE_ARCH" in x86|x86_64) ;; *) exit 2 ;; esac
  abis=$(adb shell -T getprop ro.product.cpu.abilist | tr -d '\r\n')
  test "${abis%%,*}" = "$ARMV7_SMOKE_ARCH"
  case ",$abis," in *,armeabi-v7a,*) ;; *) exit 1 ;; esac
  printf '%s\n' "$ARMV7_SMOKE_ARCH" | tee "$logdir/smoke-image.txt"
fi
adb shell -T "mkdir -m 700 '$dir'"
trap 'adb shell -T "rm -rf '\''$dir'\''" >/dev/null 2>&1 || true' EXIT
if [[ "$mode" == probe ]]; then
  adb push "$root/dist/probe" "$dir/probe"
  adb shell -T "chmod 700 '$dir/probe' && '$dir/probe'" | tee "$logdir/probe-runtime.txt"
  grep -Fq 'ARMV7_ANDROID_PROBE_OK pointer_bits=32 uid=2000' "$logdir/probe-runtime.txt"
  # Diagnostics only: isolate the translated ARM process-spawn path from
  # Codex's Rust/runtime/sandbox implementation. The candidate RPC remains mandatory.
  spawn_rc=0
  adb shell -T "'$dir/probe' --spawn-diagnostic" 2>&1 | tee "$logdir/spawn-diagnostic.txt" || spawn_rc=$?
  printf 'spawn_diagnostic_rc=%s\n' "$spawn_rc" | tee -a "$logdir/spawn-diagnostic.txt"
  # The original fork error occurred before Codex-specific policies. Determine
  # whether Android's posix_spawn supports the required ARM helper, pipes,
  # group, signal and cwd semantics. Diagnostic only; never a candidate gate.
  capabilities_rc=0
  if [[ -s "$root/dist/spawn-capabilities" ]]; then
    adb push "$root/dist/spawn-capabilities" "$dir/spawn-capabilities"
    adb shell -T "chmod 700 '$dir/spawn-capabilities' && mkdir -m 700 '$dir/spawn-cwd' && cd '$dir' && '$dir/spawn-capabilities' '$dir/spawn-cwd'" 2>&1 | tee "$logdir/spawn-capabilities.txt" || capabilities_rc=$?
  else
    capabilities_rc=2
    echo 'spawn capabilities diagnostic missing' | tee "$logdir/spawn-capabilities.txt"
  fi
  printf 'spawn_capabilities_rc=%s\n' "$capabilities_rc" | tee -a "$logdir/spawn-capabilities.txt"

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
