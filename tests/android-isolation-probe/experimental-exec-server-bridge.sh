#!/system/bin/sh
# Diagnostic transport only. No credentials, production use, or security claims.
set -u
uri=content://com.seagullbird.armv7isoprobe.probe
reply=$(timeout 15 content call --uri "$uri" --method exec-server-start) || exit 1
session=$(printf '%s\n' "$reply" | sed -n 's/.*session=\([0-9a-f-]*\).*/\1/p')
case "$session" in ????????????????????????????????????) ;; *) exit 1 ;; esac
base="$uri/duplex/$session"
exec 3<&0
content write --uri "$base/input" <&3 3<&- >/dev/null 2>&1 &
writer=$!
trap 'kill "$writer" 2>/dev/null; wait "$writer" 2>/dev/null' EXIT HUP INT TERM
content read --uri "$base/output"
