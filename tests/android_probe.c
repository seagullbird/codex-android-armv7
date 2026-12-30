#include <stdio.h>
#include <stdint.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/utsname.h>
#include <unistd.h>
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
int main(void) {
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
