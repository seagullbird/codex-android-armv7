#include <errno.h>
#include <fcntl.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

/* Demonstrates selected syscall restrictions only. This is not a sandbox. */
#define DENY (SECCOMP_RET_ERRNO | (EPERM & SECCOMP_RET_DATA))
#define WRITE_FLAGS (O_ACCMODE | O_CREAT | O_TRUNC | O_APPEND)
#define CHECK_OPEN(number, index) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[(index)])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, WRITE_FLAGS, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define DENY_SYSCALL(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY)

int main(void) {
    int fd = open("baseline", O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || write(fd, "A", 1) != 1 || close(fd) != 0) {
        puts("setup_ok=0");
        return 1;
    }
    int inherited_fd = open("inherited-control", O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (inherited_fd < 0) {
        puts("setup_ok=0");
        return 1;
    }
    struct sock_filter code[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        CHECK_OPEN(__NR_open, 1),
        CHECK_OPEN(__NR_openat, 2),
        DENY_SYSCALL(__NR_mkdir),
        DENY_SYSCALL(__NR_mkdirat),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = { (unsigned short)(sizeof(code) / sizeof(code[0])), code };
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 ||
        prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog) != 0) {
        printf("filter_installed=0\nfilter_errno=%d\n", errno);
        close(inherited_fd);
        return 0;
    }
    char ch = 0;
    fd = open("baseline", O_RDONLY);
    int read_ok = fd >= 0 && read(fd, &ch, 1) == 1 && ch == 'A';
    if (fd >= 0) close(fd);
    errno = 0;
    fd = open("baseline", O_WRONLY | O_TRUNC);
    int trunc_denied = fd < 0 && errno == EPERM;
    if (fd >= 0) close(fd);
    errno = 0;
    fd = open("new-file", O_WRONLY | O_CREAT, 0600);
    int create_denied = fd < 0 && errno == EPERM;
    if (fd >= 0) close(fd);
    errno = 0;
    int mkdir_denied = mkdir("new-directory", 0700) < 0 && errno == EPERM;
    /* Negative controls: both mutations remain possible in this toy filter. */
    int inherited_write_allowed = write(inherited_fd, "B", 1) == 1;
    close(inherited_fd);
    int unlink_allowed = unlink("baseline") == 0;
    printf("filter_installed=1\nread_ok=%d\ntrunc_denied=%d\ncreate_denied=%d\nmkdir_denied=%d\ninherited_write_allowed=%d\nunlink_allowed=%d\n",
           read_ok, trunc_denied, create_denied, mkdir_denied,
           inherited_write_allowed, unlink_allowed);
    return 0;
}
