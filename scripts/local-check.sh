#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
for s in scripts/*.sh; do bash -n "$s"; done
python3 - <<'PY'
import ast, pathlib
for path in [*pathlib.Path('scripts').glob('*.py'), *pathlib.Path('tests').glob('*.py')]:
    ast.parse(path.read_text())
try:
    import yaml
except ImportError:
    print("PyYAML unavailable; skipping YAML syntax check")
else:
    for path in pathlib.Path('.github/workflows').glob('*.yml'):
        obj = yaml.safe_load(path.read_text())
        assert "jobs" in obj
        print("YAML parsed:", path)
PY
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 scripts/rpc-smoke.py --output "$tmp/mock.jsonl" -- python3 tests/mock_server.py
if python3 scripts/rpc-smoke.py --output "$tmp/fail.jsonl" -- python3 -c 'pass' 2>/dev/null; then
  echo "RPC harness accepted a failed peer" >&2; exit 1
fi
echo 'LOCAL_HARNESS_CHECK_OK (NOT A CODEX OR ANDROID RUNTIME TEST)'
