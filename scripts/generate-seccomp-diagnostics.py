#!/usr/bin/env python3
"""Generate test-only variants to isolate launcher failures."""
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_text(encoding='utf-8')
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
changes = {
    'nofork': ('pid_t child = fork();', 'pid_t child = -1;'),
    'nomprotect': ('CHECK_MPROTECT(__NR_mprotect),', ''),
    'noclose': ('CHECK_CLOSE(__NR_close),', ''),
    'nommap': ('CHECK_MMAP2(__NR_mmap2),', ''),
}
for name, (old, new) in changes.items():
    if source.count(old) != 1:
        raise ValueError('unexpected rule or child startup context: ' + name)
    (out / ('seccomp-variant-hardened-' + name + '.c')).write_text(source.replace(old, new, 1), encoding='utf-8')
