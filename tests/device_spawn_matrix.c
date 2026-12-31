/* Standalone read-only diagnostics: only spawn this binary, reap each child,
 * report numeric outcomes. No account, network, shell or system changes. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#if !defined(__ANDROID__) || !defined(__arm__) || !defined(__ARM_ARCH_7A__)
#error Target must be Android ARMv7-A
#endif
_Static_assert(sizeof(void *) == 4, "Expected 32-bit pointers");
extern char **environ;
static char *const child_env[] = {"ARMV7_DIAGNOSTIC=1", NULL};
static int wait_result(const char *name, pid_t pid) {
    int st; pid_t got;
    do { got = waitpid(pid, &st, 0); } while (got < 0 && errno == EINTR);
    if (got < 0) { printf("%s wait_errno=%d\n", name, errno); return 1; }
    if (WIFEXITED(st)) { printf("%s exit=%d\n", name, WEXITSTATUS(st)); return WEXITSTATUS(st) != 0; }
    if (WIFSIGNALED(st)) printf("%s signal=%d\n", name, WTERMSIG(st));
    return 1;
}
static int fork_case(const char *name, const char *self, int reexec) {
    char *const args[] = {(char *)self, "--child-env", NULL};
    pid_t p = fork();
    if (p < 0) { printf("%s fork_errno=%d\n", name, errno); return 1; }
    if (p == 0) { if (reexec) { execve(self, args, child_env); _exit(127); } _exit(0); }
    printf("%s fork_errno=0\n", name); return wait_result(name, p);
}
static void *thread_worker(void *arg) { char c; int fd = *(int *)arg; while (read(fd, &c, 1) < 0 && errno == EINTR) {} return NULL; }
static void threaded_fork(const char *self) {
    int fds[2]; pthread_t worker;
    if (pipe(fds)) { printf("threaded_fork setup_errno=%d\n", errno); return; }
    int rc = pthread_create(&worker, NULL, thread_worker, &fds[0]);
    if (rc) printf("threaded_fork setup_errno=%d\n", rc);
    else { fork_case("threaded_fork_exec_self", self, 1); close(fds[1]); fds[1] = -1; pthread_join(worker, NULL); }
    close(fds[0]); if (fds[1] >= 0) close(fds[1]);
}
/* Attribute cases are isolated: one flag/one file-action group at a time. */
static void spawn_case(const char *name, const char *self, const char *child_mode, int flag, int redirect, int explicit_env) {
    int rc, action_ready = 0, attr_ready = 0, fds[2] = {-1, -1};
    posix_spawnattr_t attr; posix_spawn_file_actions_t actions; sigset_t set; pid_t pid;
    char *const args[] = {(char *)self, (char *)child_mode, NULL};
    if (flag) {
        rc = posix_spawnattr_init(&attr); if (rc) goto fail; attr_ready = 1;
        if (flag == POSIX_SPAWN_SETPGROUP) rc = posix_spawnattr_setpgroup(&attr, 0);
        else {
            if (sigemptyset(&set) || (flag == POSIX_SPAWN_SETSIGDEF && sigaddset(&set, SIGPIPE))) { rc = errno; goto fail; }
            rc = flag == POSIX_SPAWN_SETSIGDEF ? posix_spawnattr_setsigdefault(&attr, &set) : posix_spawnattr_setsigmask(&attr, &set);
        }
        if (rc) goto fail;
        rc = posix_spawnattr_setflags(&attr, (short)flag); if (rc) goto fail;
    }
    if (redirect) {
        if (pipe(fds)) { rc = errno; goto fail; }
        if (fds[0] <= 2 || fds[1] <= 2) { rc = EINVAL; goto fail; }
        if (fcntl(fds[0], F_SETFD, FD_CLOEXEC) < 0 || fcntl(fds[1], F_SETFD, FD_CLOEXEC) < 0) { rc = errno; goto fail; }
        rc = posix_spawn_file_actions_init(&actions); if (rc) goto fail; action_ready = 1;
        rc = posix_spawn_file_actions_addclose(&actions, fds[0]);
        if (!rc) rc = posix_spawn_file_actions_adddup2(&actions, fds[1], STDOUT_FILENO);
        if (!rc) rc = posix_spawn_file_actions_addclose(&actions, fds[1]);
        if (rc) goto fail;
    }
    rc = posix_spawn(&pid, self, action_ready ? &actions : NULL, attr_ready ? &attr : NULL, args, explicit_env ? child_env : environ);
    printf("%s spawn_errno=%d\n", name, rc);
    if (fds[1] >= 0) { close(fds[1]); fds[1] = -1; }
    if (!rc) {
        if (redirect) {
            char buf[32]; ssize_t n; do { n = read(fds[0], buf, sizeof(buf)); } while (n < 0 && errno == EINTR);
            printf("%s pipe_marker=%d\n", name, n == 2 && !memcmp(buf, "OK", 2));
        }
        wait_result(name, pid);
    }
    goto cleanup;
fail: printf("%s setup_errno=%d\n", name, rc);
cleanup:
    if (action_ready) posix_spawn_file_actions_destroy(&actions);
    if (attr_ready) posix_spawnattr_destroy(&attr);
    if (fds[0] >= 0) close(fds[0]);
    if (fds[1] >= 0) close(fds[1]);
}
int main(int argc, char **argv) {
    if (getuid() != 2000) return 1;
    if (argc == 2) {
        if (!strcmp(argv[1], "--child")) return 0;
        if (!strcmp(argv[1], "--child-env")) { const char *v = getenv("ARMV7_DIAGNOSTIC"); return !v || strcmp(v, "1"); }
        if (!strcmp(argv[1], "--child-group")) return getpgrp() != getpid();
        if (!strcmp(argv[1], "--child-sigdef")) { struct sigaction a; return sigaction(SIGPIPE, NULL, &a) || a.sa_handler != SIG_DFL; }
        if (!strcmp(argv[1], "--child-sigmask")) { sigset_t set; return sigprocmask(SIG_SETMASK, NULL, &set) || sigismember(&set, SIGUSR1) != 0; }
        if (!strcmp(argv[1], "--child-pipe")) return write(STDOUT_FILENO, "OK", 2) != 2;
        return 2;
    }
    if (argc != 1 || argv[0][0] != '/') return 2;
    setvbuf(stdout, NULL, _IONBF, 0); alarm(25);
    fork_case("bare_fork", argv[0], 0); fork_case("fork_exec_self", argv[0], 1); threaded_fork(argv[0]);
    spawn_case("bare_spawn_self", argv[0], "--child", 0, 0, 0);
    spawn_case("spawn_explicit_env", argv[0], "--child-env", 0, 0, 1);
    spawn_case("spawn_group", argv[0], "--child-group", POSIX_SPAWN_SETPGROUP, 0, 1);
    spawn_case("spawn_pipe", argv[0], "--child-pipe", 0, 1, 1);
    struct sigaction ignored = {0}, previous;
    sigset_t blocked, old_mask;
    ignored.sa_handler = SIG_IGN;
    if (sigemptyset(&ignored.sa_mask) || sigemptyset(&blocked) || sigaddset(&blocked, SIGUSR1) || sigaction(SIGPIPE, &ignored, &previous)) return 2;
    if (sigprocmask(SIG_BLOCK, &blocked, &old_mask)) { sigaction(SIGPIPE, &previous, NULL); return 2; }
    spawn_case("spawn_sigdef", argv[0], "--child-sigdef", POSIX_SPAWN_SETSIGDEF, 0, 1);
    spawn_case("spawn_sigmask", argv[0], "--child-sigmask", POSIX_SPAWN_SETSIGMASK, 0, 1);
    if (sigprocmask(SIG_SETMASK, &old_mask, NULL) || sigaction(SIGPIPE, &previous, NULL)) return 2;
    alarm(0); puts("SPAWN_MATRIX_COMPLETE"); return 0;
}
