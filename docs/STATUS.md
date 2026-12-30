# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. No ARMv7 binary or runtime test result exists yet.

## First CI run

- [Run #1](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) was successfully dispatched with the pinned revision above and workflow commit `bc65346d235344cebedf595fc8654dbc9fc15e43`.
- At the latest check, confirmed in the GitHub UI roughly 15 minutes after dispatch, both `android-probe` and `codex-build` remained **queued**. Candidate runtime smoke is gated on both jobs succeeding. Neither runner has produced logs or artifacts.
- The interactive cloud host cannot substitute for these jobs: it has no Android SDK/NDK, ADB, QEMU, or accessible KVM.
- Source review and package findings are checkpointed in [RUNTIME_AND_PACKAGING.md](RUNTIME_AND_PACKAGING.md). A later Android lifecycle gate is staged in [repeat-runtime-smoke.sh](../scripts/repeat-runtime-smoke.sh); local shell syntax and existing synthetic harness pass, but the new gate has not run on Android.
- **External blocker:** hosted runner allocation. Do not dispatch duplicate runs or infer a compiler/emulator failure without logs. When scheduling advances, resume by fetching the existing run's job steps/logs and artifacts. No user device action or cost increase is currently necessary.
