# Android kernel policy capability probe

A non-mutating ARMv7 diagnostic built by Actions run 53015803664 queried the Landlock ABI using `landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION)` and queried the current seccomp mode with `PR_GET_SECCOMP`. The artifact ZIP SHA-256 was `e7c01e5e273254926a4705f097bdb4c3309cbac29afe20c2e23dbd04938c6dc4`; the executable's digest was checked against its artifact metadata both before and after transfer to the device.

On the target device the Landlock version query returned `-1` with `ENOSYS`. The seccomp mode query succeeded. The temporary executable and staging directory were removed.

The observation rules out using the queried Landlock interface as an available path on this device. A successful seccomp query does not mean a suitable policy is installed or prove any particular filesystem restriction. This probe did not install filters, create a ruleset, change settings, or establish a sandbox.
