# Codex Android ARMv7 — native Android port

**Status: stopped and incomplete.** The project did not achieve its goal of a verified, usable Codex CLI and ChatGPT Mobile Remote workflow on the target Android ARMv7 TV. Development and device testing have stopped at the owner's request. CI artifacts are experimental and are not releases.

A cross-compiled CLI started and ran basic commands on the TV. A mock-model tool call also ran through an experimental executor under a separate Android application UID. These results do not establish a complete, usable port.

A native test found that an explicitly requested read-only sandbox did not prevent a file write. An Android fail-closed guard passed targeted tests, but it does not implement a sandbox or establish protection for every execution path. Further seccomp experiments exposed additional file-mutation paths and did not produce a validated isolation solution. Real-account login, ChatGPT Mobile Remote pairing and real model-driven work were not verified. Do not use these builds for authenticated remote tasks.

At project closure, the three remaining project-owned staging directories on the TV, including the tested executables and their private homes, were removed. A subsequent check found no project-named staging directories, diagnostic app package or project processes. Existing ADB authorization and TV settings were left unchanged. Android-managed system logs and history cannot be certified erased.

For the supporting evidence and its limitations, see [native hardware findings](docs/NATIVE_HARDWARE_FINDINGS.md), [guard verification](docs/SANDBOX_GUARD_TEST.md), [executor experiment](docs/EXEC_SERVER_DEVICE_EXPERIMENT.md), and [kernel capability probe](docs/KERNEL_POLICY_PROBE.md).

This is an unofficial experimental compatibility project.

## Original goal

Run Codex CLI and the mobile Remote/App Server workflow directly from Android 11 ADB shell on a 32-bit Android TV device, without root, bootloader unlock, Termux, PRoot, Debian or on-device CPU emulation.

- Rust target: `armv7-linux-androideabi`; NDK ABI `armeabi-v7a`, minimum API 30.
- Reference target: Android 11, ARMv7-A, a 2 GB memory budget, non-root shell. Device-specific configurations remain private.
- Development used cloud CI and authorized native-device testing. Translated emulator failures are distinct from native-device results.
- Remote control required genuine pairing and testing; an executable that prints a version is not a successful port.
- Do not commit credentials, device info, tokens, auth.json, home LAN details, or personal logs. Do not test against a real account in public CI.

## CI

The workflow `.github/workflows/ci-first-pass.yml` cross-builds and runs Android runtime probes. It deliberately does not release anything. Workflow input `upstream_ref` chooses an upstream tag or commit; builds record the exact SHA. The workflow has no login credentials.

See [plan](docs/PROJECT_PLAN.md), [test matrix](docs/TEST_MATRIX.md), [research](docs/RESEARCH.md), [decision log](docs/STATUS.md), [handoff](docs/HANDOFF.md), and the newer [native hardware findings](docs/NATIVE_HARDWARE_FINDINGS.md).

## Local harness check (no SDK needed)

```sh
bash scripts/local-check.sh
```

This validates project harness syntax and tests a simulated JSON-RPC peer. It does not compile Codex or boot Android.
