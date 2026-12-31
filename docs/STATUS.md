# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. No ARMv7 binary or runtime test result exists yet.

## First CI run

- [Run #1](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) was successfully dispatched with the pinned revision above and workflow commit `bc65346d235344cebedf595fc8654dbc9fc15e43`.
- Attempt 1 failed before compilation. Both [probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142/job/163610891427) and [build](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142/job/163610892054) exited 127 at SDK manager lookup. Smoke was skipped. Artifact 18286779220 contains build diagnostics only.
- The interactive cloud host cannot substitute for these jobs: it has no Android SDK/NDK, ADB, QEMU, or accessible KVM.
- Source review and package findings are checkpointed in [RUNTIME_AND_PACKAGING.md](RUNTIME_AND_PACKAGING.md). A later Android lifecycle gate is staged in [repeat-runtime-smoke.sh](../scripts/repeat-runtime-smoke.sh); local shell syntax and existing synthetic harness pass, but the new gate has not run on Android.

## Hardware worker handoff

- The owner's home iPad a-Shell Codex is the intended authorized on-LAN worker, replacing manual hardware tests by the owner.
- [Handoff protocol](AGENT_HANDOFF.md), [mailbox](../handoff/README.md), and [Issue #1](https://github.com/seagullbird/codex-android-armv7/issues/1) are prepared. The [worker's 23:00 UTC readiness receipt](https://github.com/seagullbird/codex-android-armv7/issues/1#issuecomment-8237361512) reports a successful read-only ADB shell health check against the TV, with no device changes. This establishes reported point-in-time connectivity and the result channel, not sustained iPad worker availability, candidate execution, or artifact access. The [mailbox-watch instructions](https://github.com/seagullbird/codex-android-armv7/issues/1#issuecomment-8237479958) are posted; continuous listening is not yet confirmed.
- [Candidate integrity gate](../handoff/check_candidate.py) passed six synthetic tests, including rejection of wrong ABI/API, unverified cloud gate, untrusted artifact URL, missing evidence and tampered package. This does not establish any native runtime result. No ready manifest exists (confirmed at this check).

## Next checkpoint

SDK lookup failure observed once. [Fix 442043c](https://github.com/seagullbird/codex-android-armv7/commit/442043c135d91025424482f88ba7198434f0cf04) prepends the runner SDK command-line tools directory in both jobs. Offline YAML parse and bash -n passed. Both snippets passed mock tests for a spaced SDK root with exact NDK argument, PATH fallback, missing tool and missing root. No Android execution inferred. Inspect the authorization job and both NDK steps when the new run finishes.

## Automation checkpoint

[Operation and recovery](AUTOMATION.md) · [draft event channel](https://github.com/seagullbird/codex-android-armv7/pull/2) · [relay probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52861811494).

The [relay probe](https://github.com/seagullbird/codex-android-armv7/pull/2#issuecomment-8238489455) reached the PR and received an eyes acknowledgment. The [CI event](https://github.com/seagullbird/codex-android-armv7/pull/2#issuecomment-8238496301) matches the completed run. iPad wake and device execution remain unverified.

## Processed events

- CI:52851751142:1 processed. Automatic request 01/08 [9cab0d2](https://github.com/seagullbird/codex-android-armv7/commit/9cab0d27a010721af7a90d5ecb5346e636472734) was confirmed queued on the Actions page as [run 52865861987](https://github.com/seagullbird/codex-android-armv7/actions/runs/52865861987). Await its result. No same-commit retry or hardware handoff.

## Active claim

CI:52865861987:1 | lease b955049c-04ad-11f2-8135-6c6cca35254b-krc6h4b49z | 2026-12-31 00:05:58 UTC
