# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit cfbdbdcc4a6308425c91e70d30fca332f1bdd530, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. No ARMv7 binary or runtime test result exists yet.

## First CI run

- [Run #1](https://github.com/seagullbird/codex-android-armv7/actions/runs/52851751142) was successfully dispatched with the pinned revision above and workflow commit `bc65346d235344cebedf595fc8654dbc9fc15e43`.
- `android-probe` and `codex-build` were both **queued** when checked. Candidate runtime smoke is gated on both jobs succeeding.
- No binary or runtime result yet. Next: inspect actual job logs, classify any failures, and apply minimal fixes at the pinned upstream revision.

