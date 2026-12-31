# Codex Android ARMv7 — native Android port

**Status: experimental and not ready for use.** A cross-compiled CLI has started and executed basic commands on the target TV, but a native test showed that an explicitly requested read-only sandbox did not prevent a file write. Do not use these builds for authenticated remote tasks. An Android fail-closed guard has passed targeted native tests; it does not implement a sandbox or establish protection of every execution path. A mock-model tool call has run under a separate Android application UID, but the experimental bridge and isolation are not production-ready. ChatGPT Mobile Remote pairing and real model-driven work remain unverified. See [native hardware findings](docs/NATIVE_HARDWARE_FINDINGS.md), [guard verification](docs/SANDBOX_GUARD_TEST.md), [executor experiment](docs/EXEC_SERVER_DEVICE_EXPERIMENT.md), and [kernel capability probe](docs/KERNEL_POLICY_PROBE.md).

This is an unofficial experimental compatibility project; CI artifacts are not releases.

## Goal

Run Codex CLI and the mobile Remote/App Server workflow directly from Android 11 ADB shell on a 32-bit Android TV device, without root, bootloader unlock, Termux, PRoot, Debian or on-device CPU emulation.

- Rust target: `armv7-linux-androideabi`; NDK ABI `armeabi-v7a`, minimum API 30.
- Reference target: Android 11, ARMv7-A, a 2 GB memory budget, non-root shell. Device-specific configurations remain private.
- Development uses cloud CI and authorized native-device testing. Translated emulator failures are distinct from native-device results.
- Remote control must be genuinely paired and tested; an executable that prints a version is not a successful port.
- Do not commit credentials, device info, tokens, auth.json, home LAN details, or personal logs. Do not test against a real account in public CI.

## CI

The workflow `.github/workflows/ci-first-pass.yml` cross-builds and runs Android runtime probes. It deliberately does not release anything. Workflow input `upstream_ref` chooses an upstream tag or commit; builds record the exact SHA. The workflow has no login credentials.

See [plan](docs/PROJECT_PLAN.md), [test matrix](docs/TEST_MATRIX.md), [research](docs/RESEARCH.md), [decision log](docs/STATUS.md), [handoff](docs/HANDOFF.md), and the newer [native hardware findings](docs/NATIVE_HARDWARE_FINDINGS.md).

## Local harness check (no SDK needed)

```sh
bash scripts/local-check.sh
```

This validates project harness syntax and tests a simulated JSON-RPC peer. It does not compile Codex or boot Android.
