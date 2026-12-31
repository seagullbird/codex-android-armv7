#include <errno.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef __NR_landlock_create_ruleset
#define __NR_landlock_create_ruleset 444
#endif
#ifndef LANDLOCK_CREATE_RULESET_VERSION
#define LANDLOCK_CREATE_RULESET_VERSION 1
#endif

int main(void) {
    errno = 0;
    long abi = syscall(__NR_landlock_create_ruleset, NULL, 0,
                       LANDLOCK_CREATE_RULESET_VERSION);
    int landlock_errno = errno;
    errno = 0;
    int seccomp = prctl(PR_GET_SECCOMP, 0, 0, 0, 0);
    int seccomp_errno = errno;
    printf("landlock_version=%ld\nlandlock_errno=%d\n", abi, landlock_errno);
    printf("seccomp_mode=%d\nseccomp_errno=%d\n", seccomp, seccomp_errno);
    return 0;
}
