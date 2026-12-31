#include <jni.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static jboolean run(JNIEnv *env, jint fd, jstring executable, int directory) {
    if (fd < 0 || !executable) return JNI_FALSE;
    const char *path = (*env)->GetStringUTFChars(env, executable, 0);
    if (!path) return JNI_FALSE;
    pid_t child = fork();
    if (child == 0) {
        if (directory ? fchdir(fd) < 0 : dup2(fd, STDOUT_FILENO) < 0) _exit(120);
        char *const argv[] = {(char *)path, directory ? "directory" : 0, 0};
        execv(path, argv);
        _exit(121);
    }
    int status = 0;
    int ok = child > 0 && waitpid(child, &status, 0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0;
    (*env)->ReleaseStringUTFChars(env, executable, path);
    return ok ? JNI_TRUE : JNI_FALSE;
}
JNIEXPORT jboolean JNICALL
Java_com_seagullbird_armv7isoprobe_NativeProbeActivity_runNative(
    JNIEnv *env, jclass cls, jint fd, jstring executable) {
    (void)cls;
    return run(env, fd, executable, 0);
}
JNIEXPORT jboolean JNICALL
Java_com_seagullbird_armv7isoprobe_NativeProbeActivity_runDirectory(
    JNIEnv *env, jclass cls, jint fd, jstring executable) {
    (void)cls;
    return run(env, fd, executable, 1);
}
