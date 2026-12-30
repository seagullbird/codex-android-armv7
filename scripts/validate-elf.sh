#!/usr/bin/env bash
set -euo pipefail
f=${1:?provide ELF path}
test -s "$f"
file "$f"
header=$(readelf -hW "$f")
printf '%s\n' "$header"
grep -Eq 'Class:[[:space:]]+ELF32' <<<"$header"
grep -Eq 'Machine:[[:space:]]+ARM[[:space:]]*$' <<<"$header"
readelf -AW "$f"
program=$(readelf -lW "$f")
printf '%s\n' "$program"
grep -Fq '[Requesting program interpreter: /system/bin/linker]' <<<"$program"
dynamic=$(readelf -dW "$f")
printf '%s\n' "$dynamic"
if grep -Eq 'libc\.so\.6|ld-linux|libpthread\.so\.0|libstdc\+\+\.so\.6' <<<"$dynamic"; then
  echo 'ERROR: unexpected GNU/Linux dependency' >&2
  exit 1
fi
sha256sum "$f"
