# Runtime and packaging preflight (pinned upstream)

Upstream: `openai/codex@cfbdbdcc4a6308425c91e70d30fca332f1bdd530`. These are source-review findings, not successful runtime results.

## Environment decision

The interactive cloud shell is x86_64 Linux and lacks Android SDK/NDK, ADB, QEMU and accessible KVM. Its existing synthetic harness passes, but it cannot validate native Android execution. The hosted CI therefore provisions the Android API 30 emulator independently of the ARMv7 build. Run [first CI](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) still reports both initial jobs queued at this checkpoint. No candidate has been built or executed.

## Source findings

- [Remote CLI](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/cli/src/remote_control_cmd.rs): `remote-control --no-daemon` selects embedded foreground app-server. This is a useful first runtime path; it does not demonstrate successful pairing or detached lifecycle.
- [Daemon lifecycle](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/app-server-daemon/src/lib.rs): the generic lifecycle gate accepts Rust Unix targets, but that is insufficient to establish Android compatibility.
- [Package validation and target mapping](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/app-server-daemon/src/prepare_install.rs#L571-L627): managed-package platform selection has no Android/ARM entry at this revision. A full package needs `codex-package.json`, `bin/codex`, adjacent `codex-code-mode-host`, and `codex-path/rg` (plus platform-specific requirements). Do not treat a bare binary as a managed daemon package. Do not bypass package checks or falsely claim a supported target.
- [CLI manifest](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/cli/Cargo.toml) and [runtime manifest](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/code-mode-runtime/Cargo.toml): V8 exists in code-mode runtime; it is not yet established whether the bare CLI's Android dependency graph links it, or whether the separate host can target ARMv7. Preserve actual Cargo tree and linker evidence.
- [Arg0 helper setup](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/arg0/src/lib.rs): helper aliases use a writable CODEX_HOME outside the system temporary directory. Keep the test's HOME and TMPDIR separate, and verify helper execution instead of assuming it works.

## Follow-up order

1. Wait for independent ARM probe and baseline compilation; fix only demonstrated failures.
2. Verify candidate ELF and execute it directly via non-root Android 11 ADB shell with isolated HOME, CODEX_HOME and TMPDIR. Retain version/help and app-server initialize evidence.
3. Demonstrate harmless executor/process lifecycle behavior without accounts or external secrets. Test foreground launch/cleanup separately from any managed daemon launch.
4. Assess native helper construction and managed package target support; if necessary, make auditable Android-specific changes and rerun tests. Only report features proven by actual runtime evidence.

The x86_64 emulator's ARM translation is still an intermediary and must not be described as genuine ARMv7 hardware.
