#include <stdarg.h>
#include <unistd.h>
#include <sys/syscall.h>

static pid_t trace_fork(void) {
    pid_t result = fork();
    if (result == 0) syscall(__NR_write, 2, "TRACE_CHILD_AFTER_FORK\n", 23);
    return result;
}
static int trace_execl(const char *path, const char *arg, ...) {
    (void)arg;
    syscall(__NR_write, 2, "TRACE_CHILD_BEFORE_EXEC\n", 24);
    char *const args[] = { (char *)path, "--child", NULL };
    return execv(path, args);
}
#define fork trace_fork
#define execl trace_execl
#define main restricted_probe_main
#include "seccomp-restricted-probe.c"
#undef main
#undef execl
#undef fork
int main(int argc, char **argv) {
    if (argc == 2) syscall(__NR_write, 2, "TRACE_CHILD_AFTER_EXEC\n", 23);
    return restricted_probe_main(argc, argv);
}
