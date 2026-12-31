#!/usr/bin/env bash
# ADB can report a clean stdio exit before the translator process disappears.
# Bound the cleanup observation; never kill a process or accept one still present.
set -euo pipefail
dir=${1:?isolated candidate directory}
prefix=${2:?local process-log prefix}
[[ "$dir" =~ ^/data/local/tmp/codex-armv7-repeat-[0-9]+$ ]] || exit 2
for ((poll=0; poll<=5; poll++)); do
  adb shell -T 'ps -A -o PID,ARGS' > "$prefix-poll-$poll.txt"
  cp "$prefix-poll-$poll.txt" "$prefix.txt"
  if grep -F -- "$dir/codex" "$prefix.txt"; then
    if (( poll == 5 )); then
      echo 'ERROR: candidate process remained after five-second clean-stdio-exit deadline' >&2
      exit 1
    fi
    sleep 1
  else
    rc=$?
    # Distinguish a verified absence from a grep/read error.
    (( rc == 1 )) || exit "$rc"
    printf 'CANDIDATE_EXIT_OBSERVED poll=%s\n' "$poll"
    exit 0
  fi
done
exit 1
