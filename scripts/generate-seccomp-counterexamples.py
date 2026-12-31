#!/usr/bin/env python3
"""Generate contained syscall tests; these are not production sandbox policies."""
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_text(encoding='utf-8')
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
old = 'int inherited_fd = open("inherited-control", O_WRONLY | O_CREAT | O_EXCL, 0600);'
new = old + '\n    if (inherited_fd < 0 || write(inherited_fd, "X", 1) != 1) return 1;'
if source.count(old) != 1:
    raise ValueError('unexpected source setup')
source = source.replace(old, new, 1).replace('#include <stddef.h>', '#include <stdint.h>\n#include <stddef.h>', 1)
old = '    int laundering = 0, shared_map = 0, mprotect_map = 0;'
new = old + '\n    int sendfile_write = 0, sendfile_error = 0, copy_write = 0, copy_error = 0, utime_write = 0, utime_error = 0, pwrite_denied = 0;'
if source.count(old) != 1:
    raise ValueError('unexpected extra test variables')
source = source.replace(old, new, 1)
marker = '        close(fd);\n    }\n    printf("launder_write='
extra = r'''        int input = open("inherited-control", O_RDONLY);
        if (input >= 0) {
#ifdef __NR_sendfile
            off_t offset = 0; errno = 0;
            sendfile_write = syscall(__NR_sendfile, fd, input, &offset, 1) == 1;
            sendfile_error = sendfile_write ? 0 : errno;
#endif
#ifdef __NR_copy_file_range
            int64_t in_offset = 0, out_offset = 0; errno = 0;
            copy_write = syscall(__NR_copy_file_range, input, &in_offset, fd, &out_offset, 1, 0) == 1;
            copy_error = copy_write ? 0 : errno;
#endif
            close(input);
        }
#ifdef __NR_pwrite64
        errno = 0; pwrite_denied = syscall(__NR_pwrite64, fd, "Y", 1, 0, 0) < 0 && errno == EPERM;
#endif
        close(fd);
    }
#ifdef __NR_utime
    errno = 0; utime_write = syscall(__NR_utime, "baseline", NULL) == 0;
    utime_error = utime_write ? 0 : errno;
#endif
    printf("sendfile_write=%d\nsendfile_error=%d\ncopy_range_write=%d\ncopy_range_error=%d\nutime_write=%d\nutime_error=%d\npwrite_denied=%d\n", sendfile_write, sendfile_error, copy_write, copy_error, utime_write, utime_error, pwrite_denied);
    printf("launder_write='''
if source.count(marker) != 1:
    raise ValueError('unexpected extra test tail')
source = source.replace(marker, extra, 1)
(out / 'seccomp-variant-counterexample.c').write_text(source, encoding='utf-8')
rules = r'''
#ifdef __NR_sendfile
        DENY_SYSCALL(__NR_sendfile),
#endif
#ifdef __NR_copy_file_range
        DENY_SYSCALL(__NR_copy_file_range),
#endif
#ifdef __NR_utime
        DENY_SYSCALL(__NR_utime),
#endif
#ifdef __NR_utimes
        DENY_SYSCALL(__NR_utimes),
#endif
#ifdef __NR_futimesat
        DENY_SYSCALL(__NR_futimesat),
#endif
#ifdef __NR_utimensat_time64
        DENY_SYSCALL(__NR_utimensat_time64),
#endif
#ifdef __NR_removexattr
        DENY_SYSCALL(__NR_removexattr),
#endif
#ifdef __NR_lremovexattr
        DENY_SYSCALL(__NR_lremovexattr),
#endif
#ifdef __NR_fremovexattr
        DENY_SYSCALL(__NR_fremovexattr),
#endif
#ifdef __NR_pwritev2
        DENY_SYSCALL(__NR_pwritev2),
#endif
#ifdef __NR_vmsplice
        DENY_SYSCALL(__NR_vmsplice),
#endif
#ifdef __NR_tee
        DENY_SYSCALL(__NR_tee),
#endif
#ifdef __NR_fchmodat2
        DENY_SYSCALL(__NR_fchmodat2),
#endif
#ifdef __NR_close_range
        DENY_SYSCALL(__NR_close_range),
#endif
#ifdef __NR_pidfd_getfd
        DENY_SYSCALL(__NR_pidfd_getfd),
#endif
'''
marker = '        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),'
if source.count(marker) != 1:
    raise ValueError('unexpected allow rule')
(out / 'seccomp-variant-counterfix.c').write_text(source.replace(marker, rules + marker, 1), encoding='utf-8')
