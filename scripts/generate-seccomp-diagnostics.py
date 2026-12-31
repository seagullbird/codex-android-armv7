#!/usr/bin/env python3
"""Generate test-only variants to isolate launcher failures."""
import re
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_text(encoding='utf-8')
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
old = 'int dup_denied = dup2(inherited_fd, 1) < 0 && errno == EBADF;'
new = 'int dup_denied = dup2(inherited_fd, 1) < 0 && (errno == EBADF || errno == EPERM);'
if source.count(old) != 1:
    raise ValueError('unexpected descriptor check')
source = source.replace(old, new, 1)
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

if source.count('CHECK_MPROTECT(__NR_mprotect),') != 1:
    raise ValueError('unexpected mprotect rule')
variant = source.replace('CHECK_MPROTECT(__NR_mprotect),', '', 1)
replacement = r'''#define CHECK_MMAP2(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[3])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, MAP_SHARED, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define CHECK_MPROTECT(number)'''
variant, count = re.subn(r'#define CHECK_MMAP2\(number\).*?#define CHECK_MPROTECT\(number\)', lambda _: replacement, variant, count=1, flags=re.S)
if count != 1:
    raise ValueError('unexpected mmap rule')
(out / 'seccomp-variant-hardened-noshared.c').write_text(variant, encoding='utf-8')
