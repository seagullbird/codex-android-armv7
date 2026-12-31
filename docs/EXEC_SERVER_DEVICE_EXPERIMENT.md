# Android app-UID exec-server experiment

This is a diagnostic, not an end-to-end isolation or Mobile Remote solution.

A temporary Android application without the INTERNET permission launched the pinned Android ARMv7 Codex executable as an app-UID child and exposed a shell-UID-gated, experimental stdio bridge through its diagnostic content provider. The child used newly created app-private home, Codex home, temporary, and workspace directories. No account credentials were supplied.

On the target Android 11 ARMv7 device, an `initialize` request returned a session ID, `environment/info` returned a result, and an explicitly unsandboxed `process/start` ran a harmless shell command, emitted its expected marker and exited with status 0. The temporary app and its staging directory were removed after the test; a process check found no remaining diagnostic worker. Before installation, the app was absent; the installed APK was verified against the expected SHA-256 after an ambiguous installation timeout.

The diagnostic APK was produced by Actions run 53010681539. ZIP SHA-256: `413acfbe34891f258956b57142c36a15760a24e06b2e6ee7271f7cf6a5789b65`. APK SHA-256: `a3b33bd8b2e5ceef0a3442d1d2f6dc6804a9d4d184355121dd08e239d2773706`. Bundled stripped worker SHA-256: `f88f82c8277cb8715f4a9bb713799db57b81b17544785e1e588aaa7fabd3227c`.

The bridge is a short-lived probe, with no production lifecycle, cancellation, authentication design beyond its tested local shell gate, or reliability guarantee. Earlier cat tests included one unexplained failure. This experiment does not show that the primary app-server routes model actions through the worker, or that read-only, workspace, network, or process-tree policies are enforced. An Android UID boundary does not itself implement all Codex policy modes. The existing fail-closed Android sandbox guard remains necessary, and real-account login and remote operation remain disabled until the complete design is verified.
