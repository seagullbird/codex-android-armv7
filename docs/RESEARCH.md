# Initial technical research (2026-12-30)

## Sources reviewed
- Upstream CLI manifest: https://github.com/openai/codex/blob/main/codex-rs/cli/Cargo.toml — package codex-cli, executable codex. Upstream is changing; record actual commit and inspect its manifest/lockfile.
- Upstream daemon: https://github.com/openai/codex/blob/main/codex-rs/app-server-daemon/README.md — lifecycle is experimental; documentation describes a complete CLI package prerequisite for bootstrap. Android is not explicitly listed in its supported platforms.
- Android ARM64 port: https://github.com/awesome-termux/codex-termux/blob/main/BUILDING.md — reference NDK environment and Android compatibility work. This is ARM64, not our target. Don't assume Termux-specific paths or dependencies work in plain adb shell.
- Linux ARMv7 port: https://github.com/Yumi-Lab/codex-cli-smartpi — published native snapshots are conditional on whether a release's dependency graph uses V8; fallback is emulation. Linux glibc builds cannot be used as-is.
- Upstream code-mode dependency example: https://github.com/openai/codex/blob/main/codex-rs/code-mode-runtime/Cargo.toml — V8 may be in the graph depending on chosen commit. First inspect actual cargo tree; do not blanket-disable features or promise V8 is available.
- Android NDK: https://developer.android.com/ndk/guides/other_build_systems — Android 32-bit ARM compiler uses armv7a-linux-androideabi30-clang; Rust triple differs.
- Android emulator: https://developer.android.com/studio/releases/emulator — API 30 x86/x86_64 images may support ARM ABI through translation, with documented compatibility caveats. A native ARMv7 shell binary may fail even if ABI is advertised.
- CI emulator: https://github.com/ReactiveCircus/android-emulator-runner — API level, ABI and image flavor configurable; KVM availability not assumed.
- Existing PRoot daemon issue: https://github.com/openai/codex/issues/55181 — reason to test native process/sockets instead of assume PRoot compatibility.

## Pinned first baseline
The official source revision cfbdbdcc4a6308425c91e70d30fca332f1bdd530 declares Rust 1.99.1, and workspace dependencies include a pinned V8 fork. This alone does not establish whether the final CLI links V8 on Android ARMv7. The build records the resolved cargo tree.

## Potential compile/runtime blockers (not confirmed for chosen SHA)
V8/code mode; 32-bit atomic assumptions; Android cfg gates vs Linux-only code; OpenSSL and C/C++ dependency cross-build; native dependencies such as SQLite; linker/loader/PIE and Android Bionic symbol versions; Android shell paths; TLS CA stores; Android SELinux; package helper/daemon binary layout; remote-control protocol drift. 
