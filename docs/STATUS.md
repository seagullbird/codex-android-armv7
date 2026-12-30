# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. No ARMv7 binary or runtime test result exists yet.

## First CI run

- [Run #1](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) was successfully dispatched with the pinned revision above and workflow commit `bc65346d235344cebedf595fc8654dbc9fc15e43`.
- As of 2026-12-30 23:05 UTC, attempt 1 remains **queued**: both `android-probe` and `codex-build` have no started steps, logs or artifacts. This is still the only Actions run; candidate runtime smoke is gated on both jobs succeeding.
- The interactive cloud host cannot substitute for these jobs: it has no Android SDK/NDK, ADB, QEMU, or accessible KVM.
- Source review and package findings are checkpointed in [RUNTIME_AND_PACKAGING.md](RUNTIME_AND_PACKAGING.md). A later Android lifecycle gate is staged in [repeat-runtime-smoke.sh](../scripts/repeat-runtime-smoke.sh); local shell syntax and existing synthetic harness pass, but the new gate has not run on Android.

## Hardware worker handoff

- The owner's home iPad a-Shell Codex is the intended authorized on-LAN worker, replacing manual hardware tests by the owner.
- [Handoff protocol](AGENT_HANDOFF.md), [mailbox](../handoff/README.md), and [Issue #1](https://github.com/seagullbird/codex-android-armv7/issues/1) are prepared. The [worker's 23:00 UTC readiness receipt](https://github.com/seagullbird/codex-android-armv7/issues/1#issuecomment-8237361512) reports a successful read-only ADB shell health check against the TV, with no device changes. This establishes reported point-in-time connectivity and the result channel, not sustained iPad worker availability, candidate execution, or artifact access. The [mailbox-watch instructions](https://github.com/seagullbird/codex-android-armv7/issues/1#issuecomment-8237479958) are posted; continuous listening is not yet confirmed.
- [Candidate integrity gate](../handoff/check_candidate.py) passed six synthetic tests, including rejection of wrong ABI/API, unverified cloud gate, untrusted artifact URL, missing evidence and tampered package. This does not establish any native runtime result. No ready manifest exists (confirmed at this check).

## Next checkpoint

Hosted runner allocation is the external build blocker. Do not dispatch duplicate runs or infer a compiler/emulator failure without logs. When scheduling advances, fetch the existing run's job steps/logs/artifacts. The reported hardware preflight is now recorded; confirm fresh worker availability and approved artifact access when a cloud-verified candidate exists, before hardware testing. No verified candidate is available and no cost increase is authorized.

## Automation checkpoint

[Operation and recovery](AUTOMATION.md) · [draft event channel](https://github.com/seagullbird/codex-android-armv7/pull/2) · [relay probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52861811494).

The prior [prefix ACK](https://github.com/seagullbird/codex-android-armv7/issues/1#issuecomment-8237734782) establishes message delivery only. A direct PR ping triggered a background run. The separate Issue relay probe and the initial build were queued at the 23:29 UTC check. A locked iPad wake, full relay round trip and hardware execution are unconfirmed. 8 offline automation tests and 6 integrity tests passed, plus the synthetic harness. No new build requested. Continue from the actual initial run when it finishes.

## Active claim

CI:52851751142:1 | lease cdb0fa7e-04ab-11f2-8cff-59cea245523a-73471x6hdre | 2026-12-30 23:53:27 UTC
