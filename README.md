# Codex Android ARMv7 — native Android port

**Status: bootstrap prepared; upstream build and Android runtime NOT yet verified.**
Unofficial experimental compatibility project. Do not use any CI output on your TV until it passes the applicable runtime checks.

## Goal

Run Codex CLI and the mobile Remote/App Server workflow directly from Android 11 ADB shell on a 32-bit Android TV device, without root, bootloader unlock, Termux, PRoot, Debian or on-device CPU emulation.

- Rust target: `armv7-linux-androideabi`; NDK ABI `armeabi-v7a`, minimum API 30.
- Reference target: Android 11, ARMv7-A, a 2 GB memory budget, non-root shell. Device-specific configurations will remain private.
- Development: cloud CI; Android emulator first, real TV only for final device-specific acceptance.
- Budget: standard runner only; no paid infrastructure without approval.
- Remote control must be genuinely paired and tested; an executable that prints a version is not a successful port.
- Do not commit credentials, device info, tokens, auth.json, home LAN details, or personal logs. Do not test against a real account in public CI.

## Start the first CI run

The workflow ".github/workflows/ci-first-pass.yml" runs two independent probes: unmodified upstream Codex cross-build and Android 11 runtime baseline. If both pass, a candidate CLI gets an automated startup and JSON-RPC smoke test. It deliberately does not release anything.

Use the workflow input `upstream_ref` to choose an upstream tag or commit. The default is a pinned exploratory upstream commit; the actual SHA is recorded on every run. Pin a release/commit following dependency review. Reproduce failures by SHA. Only maintainers should run the workflow; permissions are read-only. Workflow has no login credentials.

See [plan](docs/PROJECT_PLAN.md), [test matrix](docs/TEST_MATRIX.md), [research](docs/RESEARCH.md), [decision log](docs/STATUS.md) and [handoff](docs/HANDOFF.md).

## Local harness check (no SDK needed)

```sh
bash scripts/local-check.sh
```

This only validates project harness syntax and tests a simulated JSON-RPC peer. It does not compile Codex or boot Android.
