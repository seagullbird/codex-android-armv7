#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdint.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/utsname.h>
#include <unistd.h>
#include <errno.h>
#include <spawn.h>
#include <string.h>
#include <sys/wait.h>
#if !defined(__ANDROID__) || !defined(__arm__) || !defined(__ARM_ARCH_7A__)
#error Target must be Android ARMv7-A
#endif
_Static_assert(sizeof(void *) == 4, "Expected 32-bit pointers");
static _Atomic uint64_t value = 0;
static _Thread_local int tls_value;
static void *worker(void *arg) {
    (void)arg;
    tls_value = 7;
    atomic_fetch_add(&value, (uint64_t)tls_value);
    return NULL;
}
/* Read-only diagnostics with no shell, credentials, or policy changes. */
extern char **environ;
static void report_wait(const char *method, pid_t pid) {
    int status;
    pid_t got;
    do { got = waitpid(pid, &status, 0); } while (got < 0 && errno == EINTR);
    if (got < 0) printf("%s wait_errno=%d\n", method, errno);
    else if (WIFEXITED(status)) printf("%s exit=%d\n", method, WEXITSTATUS(status));
    else if (WIFSIGNALED(status)) printf("%s signal=%d\n", method, WTERMSIG(status));
    fflush(stdout);
}
static int spawn_diagnostic(void) {
    char *const argv[] = {"/system/bin/id", "-u", NULL};
    pid_t pid;
    if (getuid() != 2000) return 1;
    alarm(20);
    int rc = posix_spawn(&pid, argv[0], NULL, NULL, argv, environ);
    printf("posix_spawn errno=%d\n", rc);
    fflush(stdout);
    if (rc == 0) report_wait("posix_spawn", pid);
    pid = fork();
    if (pid < 0) printf("fork errno=%d\n", errno);
    else if (pid == 0) {
        execv(argv[0], argv);
        int saved = errno;
        dprintf(STDERR_FILENO, "execv errno=%d\n", saved);
        _exit(127);
    } else report_wait("fork_execv", pid);
    alarm(0);
    return 0;
}
int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "--spawn-diagnostic") == 0)
        return spawn_diagnostic();
    if (argc != 1) return 1;
    pthread_t t;
    struct utsname uts;
    if (getuid() != 2000 || uname(&uts) || pthread_create(&t, NULL, worker, NULL) ||
        pthread_join(t, NULL) || atomic_load(&value) != 7 || tls_value != 0) return 1;
    int fd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (fd < 0) return 2;
    close(fd);
    printf("ARMV7_ANDROID_PROBE_OK pointer_bits=%zu uid=%d kernel=%s machine=%s\n",
           sizeof(void*)*8, (int)getuid(), uts.release, uts.machine);
    return 0;
}
