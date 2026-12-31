#!/system/bin/sh
# Diagnostic adapter only. No policy enforcement, process-tree cancellation,
# private argument transport, or workspace synchronization is provided.
set -u
if [ "$#" -ne 1 ]; then echo 'invalid request' >&2; exit 125; fi
case "$1" in ''|*[!A-Za-z0-9_-]*) echo 'invalid request' >&2; exit 125;; esac
response=$(/system/bin/content call --uri content://com.seagullbird.armv7isoprobe.probe --method experimental-exec --extra "request:s:$1" 2>/dev/null) || { echo 'worker request failed' >&2; exit 125; }
encoded=$(printf '%s' "$response" | sed -n 's/.*result=\([A-Za-z0-9_-]*\).*/\1/p')
[ -n "$encoded" ] || { echo 'worker response missing' >&2; exit 125; }
decode() {
    token=$1
    case $((${#token} % 4)) in
        0) ;;
        2) token="${token}==" ;;
        3) token="${token}=" ;;
        *) return 1 ;;
    esac
    printf '%s' "$token" | tr '_-' '/+' | base64 -d
}
payload=$(decode "$encoded") || { echo 'invalid worker response' >&2; exit 125; }
case "$payload" in *'"stdout":"'*'"stderr":"'*|*'"stderr":"'*'"stdout":"'*) ;; *) echo 'invalid worker response' >&2; exit 125;; esac
out=$(printf '%s' "$payload" | sed -n 's/.*"stdout":"\([A-Za-z0-9_-]*\)".*/\1/p')
err=$(printf '%s' "$payload" | sed -n 's/.*"stderr":"\([A-Za-z0-9_-]*\)".*/\1/p')
status=$(printf '%s' "$payload" | sed -n 's/.*"exitCode":\(-\{0,1\}[0-9][0-9]*\).*/\1/p')
timeout=$(printf '%s' "$payload" | sed -n 's/.*"timedOut":\(true\|false\).*/\1/p')
truncated=$(printf '%s' "$payload" | sed -n 's/.*"truncated":\(true\|false\).*/\1/p')
case "$status" in ''|*[!0-9]*) echo 'invalid worker status' >&2; exit 125;; esac
case "$timeout:$truncated" in true:true|true:false|false:true|false:false) ;; *) echo 'invalid worker flags' >&2; exit 125;; esac
decode "$out" || { echo 'invalid worker stdout' >&2; exit 125; }
decode "$err" >&2 || { echo 'invalid worker stderr' >&2; exit 125; }
[ "$truncated" = false ] || printf '\n[worker output truncated]\n' >&2
[ "$timeout" = false ] || exit 124
[ "$status" -le 255 ] || exit 125
exit "$status"
