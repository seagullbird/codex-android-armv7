#!/usr/bin/env python3
"""Generate diagnostic variants; none is a usable sandbox."""
import hashlib
import re
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(source).hexdigest() != 'be042835c2d80c94ee426174203f706befcbbca0322c4d03eb6a5cbb20733b3c':
    raise SystemExit('unexpected diagnostic source')
text = source.decode('utf-8')
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

def remove_once(value, item):
    if value.count(item) != 1:
        raise ValueError('unexpected rule context: ' + item)
    return value.replace(item, '', 1)

ioctl = ['DENY_SYSCALL(__NR_ioctl),']
socket = ['DENY_SYSCALL(__NR_socket),', 'DENY_SYSCALL(__NR_socketpair),',
          'DENY_SYSCALL(__NR_connect),', 'DENY_SYSCALL(__NR_sendmsg),',
          'DENY_SYSCALL(__NR_recvmsg),']
write = ['CHECK_WRITE(__NR_write),', 'CHECK_WRITE(__NR_writev),']
opens = ['CHECK_OPEN(__NR_open, 1),', 'CHECK_OPEN(__NR_openat, 2),']
for name, rules in [('ioctl', ioctl), ('socket', socket), ('write', write), ('open', opens)]:
    variant = text
    for rule in rules:
        variant = remove_once(variant, rule)
    (out / ('seccomp-variant-' + name + '.c')).write_text(variant, encoding='utf-8')
variant = text
for rule in write + opens:
    variant = remove_once(variant, rule)
variant, count = re.subn(r'DENY_SYSCALL\(__NR_[A-Za-z0-9_]+\),', '', variant)
if count < 25:
    raise ValueError('unexpected deny rule count')
(out / 'seccomp-variant-allow.c').write_text(variant, encoding='utf-8')

flags = [('accmode', 'O_ACCMODE'), ('create', 'O_CREAT'), ('trunc', 'O_TRUNC'),
         ('append', 'O_APPEND'), ('tmpfile', '(O_TMPFILE & ~O_DIRECTORY)')]
original = '#define WRITE_FLAGS (' + ' | '.join(value for _, value in flags) + ')'
if text.count(original) != 1:
    raise ValueError('unexpected open flag mask')
for name, _ in flags:
    replacement = '#define WRITE_FLAGS (' + ' | '.join(value for key, value in flags if key != name) + ')'
    variant = text.replace(original, replacement, 1)
    (out / ('seccomp-variant-' + name + '.c')).write_text(variant, encoding='utf-8')
