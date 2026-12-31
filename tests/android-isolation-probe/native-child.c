#include <fcntl.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    static const char marker[] = "native-fd-probe";
    static const char dir_marker[] = "directory-probe";
    if (getuid() != geteuid()) return 2;
    if (argc == 2 && strcmp(argv[1], "directory") == 0) {
        int fd = open("workspace.txt", O_WRONLY | O_TRUNC | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0) return 4;
        int ok = write(fd, dir_marker, sizeof(dir_marker) - 1) == (ssize_t)(sizeof(dir_marker) - 1);
        close(fd);
        return ok ? 0 : 5;
    }
    return write(STDOUT_FILENO, marker, sizeof(marker) - 1) == (ssize_t)(sizeof(marker) - 1) ? 0 : 3;
}
