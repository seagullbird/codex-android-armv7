# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. No ARMv7 binary or runtime test result exists yet.

## First CI run

- [Run #1](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) was successfully dispatched with the pinned revision above and workflow commit `bc65346d235344cebedf595fc8654dbc9fc15e43`.
- At every check so far, both `android-probe` and `codex-build` remained **queued**. Candidate runtime smoke is gated on both jobs succeeding. Neither runner has produced logs or artifacts.
- The interactive cloud host cannot substitute for these jobs: it has no Android SDK/NDK, ADB, QEMU, or accessible KVM.
- Source review and package findings are checkpointed in [RUNTIME_AND_PACKAGING.md](RUNTIME_AND_PACKAGING.md). A later Android lifecycle gate is staged in [repeat-runtime-smoke.sh](../scripts/repeat-runtime-smoke.sh); local shell syntax and existing synthetic harness pass, but the new gate has not run on Android.

## Hardware worker handoff

- The owner's home iPad a-Shell Codex is the intended authorized on-LAN worker, replacing manual hardware tests by the owner.
- [Handoff protocol](AGENT_HANDOFF.md), [mailbox](../handoff/README.md), and [Issue #1](https://github.com/seagullbird/codex-android-armv7/issues/1) are prepared. Issue comments remain empty at last check; worker availability/authentication is not yet proven.
- [Candidate integrity gate](../handoff/check_candidate.py) passed six synthetic tests, including rejection of wrong ABI/API, unverified cloud gate, untrusted artifact URL, missing evidence and tampered package. This does not establish any native runtime result. No ready manifest exists.

## Next checkpoint

Hosted runner allocation is the external build blocker. Do not dispatch duplicate runs or infer a compiler/emulator failure without logs. When scheduling advances, fetch the existing run's job steps/logs/artifacts. Separately, verify the iPad worker's readiness reply and approved artifact access before hardware testing. No verified candidate is available and no cost increase is authorized.
