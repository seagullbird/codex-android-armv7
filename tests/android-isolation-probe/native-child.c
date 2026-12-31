#include <unistd.h>
int main(void) {
    static const char marker[] = "native-fd-probe";
    if (getuid() != geteuid()) return 2;
    return write(STDOUT_FILENO, marker, sizeof(marker) - 1) == (ssize_t)(sizeof(marker) - 1) ? 0 : 3;
}
