#!/usr/bin/env bash
# Run after the first Android candidate smoke. No account/model calls.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
rounds=${1:-3}
[[ "$rounds" =~ ^[1-9][0-9]*$ && "$rounds" -le 10 ]] || { echo 'rounds must be 1..10' >&2; exit 2; }
test -s "$root/dist/codex"
mkdir -p "$root/logs/repeat"
dir="/data/local/tmp/codex-armv7-repeat-$$"
log="$root/logs/repeat"
adb wait-for-device
test "$(adb shell -T getprop ro.build.version.sdk | tr -d '\r\n')" = 30
test "$(adb shell -T id -u | tr -d '\r\n')" = 2000
adb shell -T 'echo API=$(getprop ro.build.version.sdk); echo ABIS=$(getprop ro.product.cpu.abilist); echo NATIVE_BRIDGE=$(getprop ro.dalvik.vm.native.bridge); uname -a; id; cat /proc/meminfo' | tee "$log/device.txt"
bash "$root/scripts/validate-elf.sh" "$root/dist/codex" | tee "$log/candidate-elf.txt"
adb shell -T "mkdir -m 700 '$dir' '$dir/home' '$dir/tmp' '$dir/home/.codex'"
trap 'adb shell -T "rm -rf '\''$dir'\''" >/dev/null 2>&1 || true' EXIT
adb push "$root/dist/codex" "$dir/codex"
adb shell -T "chmod 700 '$dir/codex'"
cmd="cd '$dir' && export HOME='$dir/home' CODEX_HOME='$dir/home/.codex' TMPDIR='$dir/tmp' SHELL=/system/bin/sh && '$dir/codex'"
for ((i=1; i<=rounds; i++)); do
  echo "=== App-server start/initialize/exit $i/$rounds ==="
  python3 "$root/scripts/rpc-smoke.py" --output "$log/rpc-$i.jsonl" -- adb shell -T "$cmd app-server --listen stdio://"
  # Inspect device processes after ADB has exited. Match only our isolated
  # executable path, never kill by a broad process name.
  adb shell -T 'ps -A -o PID,ARGS' > "$log/ps-after-$i.txt"
  if grep -F -- "$dir/codex" "$log/ps-after-$i.txt"; then
    echo "ERROR: candidate process remained after clean stdio exit" >&2
    exit 1
  fi
done
echo "ANDROID_CODEX_REPEAT_SMOKE_OK rounds=$rounds uid=2000"
