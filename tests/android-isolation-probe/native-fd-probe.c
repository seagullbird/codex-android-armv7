#include <jni.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

JNIEXPORT jboolean JNICALL
Java_com_seagullbird_armv7isoprobe_NativeProbeActivity_runNative(
    JNIEnv *env, jclass cls, jint output_fd, jstring executable) {
    (void)cls;
    if (output_fd < 0 || !executable) return JNI_FALSE;
    const char *path = (*env)->GetStringUTFChars(env, executable, 0);
    if (!path) return JNI_FALSE;
    pid_t child = fork();
    if (child == 0) {
        if (dup2(output_fd, STDOUT_FILENO) < 0) _exit(120);
        char *const argv[] = {(char *)path, 0};
        execv(path, argv);
        _exit(121);
    }
    int status = 0;
    int ok = child > 0 && waitpid(child, &status, 0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0;
    (*env)->ReleaseStringUTFChars(env, executable, path);
    return ok ? JNI_TRUE : JNI_FALSE;
}
