/* Diagnostic only: exercise API-30 spawn primitives needed by a future
 * process implementation. No shell commands, credentials, or policy changes. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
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

typedef int (*addchdir_fn)(posix_spawn_file_actions_t *, const char *);
static char *const child_env[] = {"PATH=/system/bin", "ARMV7_SPAWN_CHILD=1", NULL};

static void wait_report(const char *name, pid_t pid) {
    int status;
    pid_t got;
    do { got = waitpid(pid, &status, 0); } while (got < 0 && errno == EINTR);
    if (got < 0) printf("%s wait_errno=%d\n", name, errno);
    else if (WIFEXITED(status)) printf("%s exit=%d\n", name, WEXITSTATUS(status));
    else if (WIFSIGNALED(status)) printf("%s signal=%d\n", name, WTERMSIG(status));
}

static int fd_closed(const char *value) {
    char *end;
    long fd = strtol(value, &end, 10);
    if (*end || fd <= STDERR_FILENO || fd > INT_MAX) return 0;
    return fcntl((int)fd, F_GETFD) == -1 && errno == EBADF;
}

static int child_check(const char *expected_cwd, const char *read_fd, const char *write_fd) {
    struct sigaction action;
    sigset_t mask;
    char cwd[PATH_MAX];
    const char *token = getenv("ARMV7_SPAWN_CHILD");
    int cwd_ok = getcwd(cwd, sizeof(cwd)) && strcmp(cwd, expected_cwd) == 0;
    int env_ok = token && strcmp(token, "1") == 0;
    int group_ok = getpgrp() == getpid();
    int signal_ok = sigaction(SIGPIPE, NULL, &action) == 0 && action.sa_handler == SIG_DFL;
    int mask_ok = sigprocmask(SIG_SETMASK, NULL, &mask) == 0 && sigismember(&mask, SIGUSR1) == 0;
    int fds_ok = fd_closed(read_fd) && fd_closed(write_fd);
    printf("child uid=%u group=%d cwd=%d env=%d sigpipe_default=%d mask=%d pipe_fds_closed=%d\n",
           (unsigned)getuid(), group_ok, cwd_ok, env_ok, signal_ok, mask_ok, fds_ok);
    return !(group_ok && cwd_ok && env_ok && signal_ok && mask_ok && fds_ok);
}

/* Keep every setup error distinct from a spawn error or a child failure. */
static void probe_self(const char *name, const char *self, const char *cwd, addchdir_fn chdir_action) {
    int fds[2], rc, attrs_ready = 0, actions_ready = 0;
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attrs;
    sigset_t defaults, mask;
    pid_t pid;
    char read_fd[24], write_fd[24];
    if (pipe(fds)) { printf("%s pipe_errno=%d\n", name, errno); return; }
    if (fds[0] <= STDERR_FILENO || fds[1] <= STDERR_FILENO ||
        fcntl(fds[0], F_SETFD, FD_CLOEXEC) < 0 || fcntl(fds[1], F_SETFD, FD_CLOEXEC) < 0) {
        printf("%s pipe_setup_failed\n", name); goto close_pipe;
    }
    rc = posix_spawn_file_actions_init(&actions);
    if (rc) goto setup_error;
    actions_ready = 1;
    rc = posix_spawnattr_init(&attrs);
    if (rc) goto setup_error;
    attrs_ready = 1;
    rc = posix_spawn_file_actions_addclose(&actions, fds[0]);
    if (!rc) rc = posix_spawn_file_actions_adddup2(&actions, fds[1], STDOUT_FILENO);
    if (!rc) rc = posix_spawn_file_actions_addclose(&actions, fds[1]);
    if (!rc && chdir_action) rc = chdir_action(&actions, cwd);
    if (!rc) rc = posix_spawnattr_setpgroup(&attrs, 0);
    if (rc) goto setup_error;
    if (sigemptyset(&defaults) || sigaddset(&defaults, SIGPIPE) || sigemptyset(&mask)) {
        rc = errno; goto setup_error;
    }
    rc = posix_spawnattr_setsigdefault(&attrs, &defaults);
    if (!rc) rc = posix_spawnattr_setsigmask(&attrs, &mask);
    if (!rc) rc = posix_spawnattr_setflags(&attrs, POSIX_SPAWN_SETPGROUP | POSIX_SPAWN_SETSIGDEF | POSIX_SPAWN_SETSIGMASK);
    if (rc) goto setup_error;
    snprintf(read_fd, sizeof(read_fd), "%d", fds[0]);
    snprintf(write_fd, sizeof(write_fd), "%d", fds[1]);
    char *const argv[] = {(char *)self, "--child", (char *)cwd, read_fd, write_fd, NULL};
    rc = posix_spawn(&pid, self, &actions, &attrs, argv, child_env);
    printf("%s spawn_errno=%d\n", name, rc);
    close(fds[1]); fds[1] = -1;
    if (!rc) {
        char buf[256]; ssize_t n;
        while ((n = read(fds[0], buf, sizeof(buf))) != 0) {
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) { printf("%s read_errno=%d\n", name, errno); break; }
            printf("%.*s", (int)n, buf);
        }
        wait_report(name, pid);
    }
    goto cleanup;
setup_error:
    printf("%s setup_errno=%d\n", name, rc);
cleanup:
    if (attrs_ready) posix_spawnattr_destroy(&attrs);
    if (actions_ready) posix_spawn_file_actions_destroy(&actions);
close_pipe:
    close(fds[0]);
    if (fds[1] >= 0) close(fds[1]);
}

int main(int argc, char **argv) {
    if (getuid() != 2000) return 1;
    if (argc == 5 && strcmp(argv[1], "--child") == 0) return child_check(argv[2], argv[3], argv[4]);
    if (argc != 2 || argv[0][0] != '/' || argv[1][0] != '/') return 2;
    char cwd[PATH_MAX], missing[PATH_MAX];
    if (!getcwd(cwd, sizeof(cwd))) return 2;
    alarm(20);
    /* Android API 30 may expose a subset of file actions; don't link a newer
     * required symbol or misrepresent absence as an implemented operation. */
    addchdir_fn action = (addchdir_fn)dlsym(RTLD_DEFAULT, "posix_spawn_file_actions_addchdir_np");
    printf("addchdir_symbol=%d\n", action != NULL);
    /* Make the attribute checks meaningful: the parent deliberately ignores
     * SIGPIPE and blocks SIGUSR1. The child must restore default/unblocked
     * state through its spawn attributes. This touches only the probe. */
    struct sigaction ignore = {0}, old_action;
    sigset_t blocked, old_mask;
    ignore.sa_handler = SIG_IGN;
    if (sigemptyset(&ignore.sa_mask) || sigemptyset(&blocked) || sigaddset(&blocked, SIGUSR1) ||
        sigaction(SIGPIPE, &ignore, &old_action)) return 2;
    if (sigprocmask(SIG_BLOCK, &blocked, &old_mask)) {
        sigaction(SIGPIPE, &old_action, NULL); return 2;
    }
    probe_self("arm_self_pipes_pgroup_signals", argv[0], cwd, NULL);
    if (action) probe_self("arm_self_chdir", argv[0], argv[1], action);
    else puts("arm_self_chdir unavailable");
    if (sigprocmask(SIG_SETMASK, &old_mask, NULL) || sigaction(SIGPIPE, &old_action, NULL)) return 2;
    int n = snprintf(missing, sizeof(missing), "%s/armv7-nonexistent-executable", argv[1]);
    if (n > 0 && (size_t)n < sizeof(missing) && access(missing, F_OK) == -1 && errno == ENOENT) {
        pid_t pid;
        char *const args[] = {missing, NULL};
        int rc = posix_spawn(&pid, missing, NULL, NULL, args, child_env);
        printf("missing_executable spawn_errno=%d\n", rc);
        if (!rc) wait_report("missing_executable", pid);
    } else puts("missing_executable not_tested");
    alarm(0);
    return 0;
}
