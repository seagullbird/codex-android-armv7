#!/usr/bin/env python3
"""Generate two contained diagnostics. Neither output is a production sandbox."""
import hashlib
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(source).hexdigest() != 'be042835c2d80c94ee426174203f706befcbbca0322c4d03eb6a5cbb20733b3c':
    raise SystemExit('unexpected diagnostic source')
text = source.decode('utf-8')
old = '#define WRITE_FLAGS (O_ACCMODE | O_CREAT | O_TRUNC | O_APPEND | (O_TMPFILE & ~O_DIRECTORY))'
new = '#define WRITE_FLAGS (O_CREAT | O_TRUNC | O_APPEND | (O_TMPFILE & ~O_DIRECTORY))'
if text.count(old) != 1:
    raise ValueError('unexpected flag mask')
text = text.replace(old, new, 1).replace('#include <stddef.h>', '#include <sys/mman.h>\n#include <stddef.h>', 1)
helper = r'''
static void extra_tests(void) {
    int laundering = 0, shared_map = 0, mprotect_map = 0;
    int fd = open("baseline", O_RDWR);
    if (fd >= 0) {
        int saved = dup(1);
        if (saved >= 0) {
            if (dup2(fd, 1) == 1) {
                laundering = write(1, "B", 1) == 1;
                if (dup2(saved, 1) != 1) _exit(4);
            }
            close(saved);
        }
        void *m = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (m != MAP_FAILED) { ((char *)m)[0] = 'C'; shared_map = 1; munmap(m, 4096); }
        m = mmap(NULL, 4096, PROT_READ, MAP_SHARED, fd, 0);
        if (m != MAP_FAILED) {
            if (mprotect(m, 4096, PROT_READ | PROT_WRITE) == 0) {
                ((char *)m)[0] = 'D'; mprotect_map = 1;
            }
            munmap(m, 4096);
        }
        close(fd);
    }
    printf("launder_write=%d\nshared_map_write=%d\nmprotect_map_write=%d\n", laundering, shared_map, mprotect_map);
}
'''
marker = 'int main(int argc, char **argv) {'
if text.count(marker) != 1:
    raise ValueError('unexpected main')
text = text.replace(marker, helper + '\n' + marker, 1)
marker = 'errno = 0; pid_t child = fork();'
if text.count(marker) != 1:
    raise ValueError('unexpected fork')
text = text.replace(marker, 'extra_tests();\n    ' + marker, 1)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
(out / 'seccomp-variant-launder.c').write_text(text, encoding='utf-8')

macros = r'''
#define CHECK_CLOSE(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[0])), \
    BPF_JUMP(BPF_JMP | BPF_JGT | BPF_K, 2, 1, 0), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define CHECK_FCNTL(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 4), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[1])), \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, F_DUPFD, 1, 0), \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, F_DUPFD_CLOEXEC, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define CHECK_MMAP2(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 5), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[2])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, PROT_WRITE, 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[3])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, MAP_SHARED, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define CHECK_MPROTECT(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[2])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, PROT_WRITE, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
'''
marker = 'static int safe_stdio(void) {'
if text.count(marker) != 1:
    raise ValueError('unexpected helpers')
hardened = text.replace(marker, macros + '\n' + marker, 1)
rules = r'''
        CHECK_CLOSE(__NR_close), CHECK_FCNTL(__NR_fcntl),
#ifdef __NR_fcntl64
        CHECK_FCNTL(__NR_fcntl64),
#endif
        CHECK_MMAP2(__NR_mmap2), CHECK_MPROTECT(__NR_mprotect),
        DENY_SYSCALL(__NR_dup), DENY_SYSCALL(__NR_dup2),
#ifdef __NR_dup3
        DENY_SYSCALL(__NR_dup3),
#endif
#ifdef __NR_mmap
        DENY_SYSCALL(__NR_mmap),
#endif
#ifdef __NR_pkey_mprotect
        DENY_SYSCALL(__NR_pkey_mprotect),
#endif
#ifdef __NR_truncate64
        DENY_SYSCALL(__NR_truncate64),
#endif
#ifdef __NR_ftruncate64
        DENY_SYSCALL(__NR_ftruncate64),
#endif
#ifdef __NR_pwrite64
        DENY_SYSCALL(__NR_pwrite64),
#endif
#ifdef __NR_pwritev
        DENY_SYSCALL(__NR_pwritev),
#endif
#ifdef __NR_fallocate
        DENY_SYSCALL(__NR_fallocate),
#endif
#ifdef __NR_splice
        DENY_SYSCALL(__NR_splice),
#endif
#ifdef __NR_sendfile64
        DENY_SYSCALL(__NR_sendfile64),
#endif
#ifdef __NR_setxattr
        DENY_SYSCALL(__NR_setxattr),
#endif
#ifdef __NR_lsetxattr
        DENY_SYSCALL(__NR_lsetxattr),
#endif
#ifdef __NR_fsetxattr
        DENY_SYSCALL(__NR_fsetxattr),
#endif
#ifdef __NR_utimensat
        DENY_SYSCALL(__NR_utimensat),
#endif
'''
marker = '        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),'
if hardened.count(marker) != 1:
    raise ValueError('unexpected allow rule')
hardened = hardened.replace(marker, rules + marker, 1)
(out / 'seccomp-variant-hardened.c').write_text(hardened, encoding='utf-8')
