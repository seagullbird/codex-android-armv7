# Android isolated-process feasibility probe

The diagnostic APK built by [run 52938295689](https://github.com/seagullbird/codex-android-armv7/actions/runs/52938295689) was tested on the authorized Android 11 ARMv7 device. The Actions ZIP SHA-256 was `790feb7ebe1eda63f304b61b055b2643af0a7fb99aee1ac7f675f208a300851c`; the APK SHA-256 was `64f8ddb52dde16aa1127100ca17ca907524355b95ebed2b8f5e3806b869987ab`. Both were checked before transfer and the APK was checked again on the device. The unique temporary package was verified absent before installation and verified absent after successful uninstall. Its staged file was removed. No system settings were changed.

The diagnostic activity bound an Android isolated service and supplied only newly created test data. The reported checks were:

- The isolated service ran under a UID distinct from its host application.
- Direct access to the host application's private test file was denied.
- The service wrote a fixed marker through a file descriptor explicitly passed by the host application.
- The isolated service launched the system `id` executable; its reported UID matched the service UID.

The initial test connection timed out during result collection and the first cleanup attempt. The result was recovered from the probe's filtered log and cleanup was subsequently confirmed. A repeat with asynchronous activity launch returned the same four positive checks, then uninstalled the application and removed its staged file without interruption.

This test did not run Codex, pass a workspace to a subprocess, implement pathname or network policy, or establish an end-to-end sandbox. A private file descriptor used by Java service code is not proof that a child command can access the desired workspace safely. Authenticated Remote remains disabled and unverified.

The diagnostic exists only to inform a possible Android-native execution backend; the original ADB-shell-only design does not automatically inherit Android application isolation. See [sandbox guard verification](SANDBOX_GUARD_TEST.md) for the separate fail-closed mitigation.
