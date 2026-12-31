#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

/* Diagnostic only: a syscall denylist cannot enforce general Codex policies. */
#define DENY (SECCOMP_RET_ERRNO | (EPERM & SECCOMP_RET_DATA))
#define WRITE_FLAGS (O_ACCMODE | O_CREAT | O_TRUNC | O_APPEND | (O_TMPFILE & ~O_DIRECTORY))
#define CHECK_OPEN(number, index) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[(index)])), \
    BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, WRITE_FLAGS, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define CHECK_WRITE(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 3), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[0])), \
    BPF_JUMP(BPF_JMP | BPF_JGT | BPF_K, 2, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY), \
    BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define DENY_SYSCALL(number) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (number), 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, DENY)

static int safe_stdio(void) {
    for (int i = 0; i < 3; ++i) {
        struct stat st;
        if (fstat(i, &st) != 0 || !(S_ISFIFO(st.st_mode) || S_ISSOCK(st.st_mode))) return 0;
    }
    return 1;
}
static int install_filter(void) {
    struct sock_filter code[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_ARM, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        CHECK_OPEN(__NR_open, 1), CHECK_OPEN(__NR_openat, 2),
        CHECK_WRITE(__NR_write), CHECK_WRITE(__NR_writev),
        DENY_SYSCALL(__NR_creat), DENY_SYSCALL(__NR_truncate), DENY_SYSCALL(__NR_ftruncate),
        DENY_SYSCALL(__NR_unlink), DENY_SYSCALL(__NR_unlinkat),
        DENY_SYSCALL(__NR_mkdir), DENY_SYSCALL(__NR_mkdirat), DENY_SYSCALL(__NR_rmdir),
        DENY_SYSCALL(__NR_rename), DENY_SYSCALL(__NR_renameat),
        DENY_SYSCALL(__NR_link), DENY_SYSCALL(__NR_linkat),
        DENY_SYSCALL(__NR_symlink), DENY_SYSCALL(__NR_symlinkat),
        DENY_SYSCALL(__NR_chmod), DENY_SYSCALL(__NR_fchmod), DENY_SYSCALL(__NR_fchmodat),
        DENY_SYSCALL(__NR_chown), DENY_SYSCALL(__NR_fchown), DENY_SYSCALL(__NR_fchownat),
        DENY_SYSCALL(__NR_mknod), DENY_SYSCALL(__NR_mknodat),
        DENY_SYSCALL(__NR_ioctl), DENY_SYSCALL(__NR_socket), DENY_SYSCALL(__NR_socketpair),
        DENY_SYSCALL(__NR_connect), DENY_SYSCALL(__NR_sendmsg), DENY_SYSCALL(__NR_recvmsg),
        DENY_SYSCALL(__NR_ptrace), DENY_SYSCALL(__NR_mount), DENY_SYSCALL(__NR_umount2),
#ifdef __NR_openat2
        DENY_SYSCALL(__NR_openat2),
#endif
#ifdef __NR_renameat2
        DENY_SYSCALL(__NR_renameat2),
#endif
#ifdef __NR_io_uring_setup
        DENY_SYSCALL(__NR_io_uring_setup),
#endif
#ifdef __NR_process_vm_writev
        DENY_SYSCALL(__NR_process_vm_writev),
#endif
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = { (unsigned short)(sizeof(code) / sizeof(code[0])), code };
    return prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) == 0 &&
           prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog) == 0;
}
int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "--child") == 0) {
        errno = 0;
        int fd = open("child-marker", O_WRONLY | O_CREAT, 0600);
        if (fd >= 0) { close(fd); return 2; }
        return errno == EPERM ? 0 : 3;
    }
    int fd = open("baseline", O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || write(fd, "A", 1) != 1 || close(fd) != 0) return 1;
    int inherited_fd = open("inherited-control", O_WRONLY | O_CREAT | O_EXCL, 0600);
    struct rlimit lim;
    if (inherited_fd < 3 || !safe_stdio() || getrlimit(RLIMIT_NOFILE, &lim) != 0 || lim.rlim_cur > 65536) {
        puts("setup_ok=0"); return 1;
    }
    for (int i = 3; i < (int)lim.rlim_cur; ++i) close(i);
    if (!install_filter()) { printf("filter_installed=0\nfilter_errno=%d\n", errno); return 0; }
    errno = 0; int inherited_closed = fcntl(inherited_fd, F_GETFD) < 0 && errno == EBADF;
    errno = 0; int dup_denied = dup2(inherited_fd, 1) < 0 && errno == EBADF;
    char ch = 0; fd = open("baseline", O_RDONLY);
    int read_ok = fd >= 0 && read(fd, &ch, 1) == 1 && ch == 'A';
    if (fd >= 0) close(fd);
    errno = 0; fd = open("baseline", O_WRONLY | O_TRUNC);
    int trunc_denied = fd < 0 && errno == EPERM;
    if (fd >= 0) close(fd);
    errno = 0; int unlink_denied = unlink("baseline") < 0 && errno == EPERM;
    errno = 0; int rename_denied = rename("baseline", "renamed") < 0 && errno == EPERM;
    errno = 0; int socket_denied = socket(AF_INET, SOCK_STREAM, 0) < 0 && errno == EPERM;
    errno = 0; int ioctl_denied = ioctl(-1, 0, 0) < 0 && errno == EPERM;
    errno = 0; pid_t child = fork(); int fork_errno = child < 0 ? errno : 0;
    if (child == 0) { execl(argv[0], argv[0], "--child", (char *)NULL); _exit(100 + errno % 100); }
    int status = 0; int wait_ok = child > 0 && waitpid(child, &status, 0) == child;
    int child_exit = wait_ok && WIFEXITED(status) ? WEXITSTATUS(status) : -1;
    int child_signal = wait_ok && WIFSIGNALED(status) ? WTERMSIG(status) : 0;
    int exec_inherited = wait_ok && child_exit == 0;
    printf("filter_installed=1\ninherited_fd_closed=%d\ndup_bypass_denied=%d\nread_ok=%d\ntrunc_denied=%d\nunlink_denied=%d\nrename_denied=%d\nsocket_denied=%d\nioctl_denied=%d\nexec_inherited=%d\nfork_errno=%d\nchild_exit=%d\nchild_signal=%d\n",
           inherited_closed, dup_denied, read_ok, trunc_denied, unlink_denied, rename_denied, socket_denied, ioctl_denied, exec_inherited, fork_errno, child_exit, child_signal);
    return 0;
}
