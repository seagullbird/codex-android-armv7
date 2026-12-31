# Status — 2026-12-30

Initial CI and synthetic harness prepared. The first baseline is pinned to openai/codex commit `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, whose toolchain is Rust 1.99.1.

Local validation evidence: shell syntax, Python AST, YAML parse, mock app-server initialize handshake (positive and early-exit negative test) passed; ELF gate correctly rejected local x86_64 /bin/ls. These results validate the harness only. The ARMv7 C probe has since passed. No Codex runtime result exists yet.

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

SDK lookup failure observed once. [Fix 442043c](https://github.com/seagullbird/codex-android-armv7/commit/442043c135d91025424482f88ba7198434f0cf04) prepends the runner SDK command-line tools directory in both jobs. Offline YAML parse and bash -n passed. Both snippets passed mock tests for a spaced SDK root with exact NDK argument, PATH fallback, missing tool and missing root. No Android execution inferred. Request 01 cleared the authorization and SDK steps.

## Automation checkpoint

[Operation and recovery](AUTOMATION.md) · [draft event channel](https://github.com/seagullbird/codex-android-armv7/pull/2) · [relay probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52861811494).

The [relay probe](https://github.com/seagullbird/codex-android-armv7/pull/2#issuecomment-8238489455) reached the PR and received an eyes acknowledgment. The [CI event](https://github.com/seagullbird/codex-android-armv7/pull/2#issuecomment-8238496301) matches the completed run. iPad wake and device execution remain unverified.

## Processed events

- CI:52851751142:1 processed. Automatic request 01/08 [9cab0d2](https://github.com/seagullbird/codex-android-armv7/commit/9cab0d27a010721af7a90d5ecb5346e636472734) was confirmed queued on the Actions page as [run 52865861987](https://github.com/seagullbird/codex-android-armv7/actions/runs/52865861987). Concluded with a CLI build failure. No same-commit retry or hardware handoff.

## Request 01 results (2026-12-31 UTC)

- [Probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52865861987/job/163658916489) passed ELF32 ARM v7 and API 30 translated execution on the x86_64 emulator (32-bit pointers, shell UID 2000). Artifact 18288532056. This covers only the probe.
- [Build](https://github.com/seagullbird/codex-android-armv7/actions/runs/52865861987/job/163658916475) failed with exit 101 in openssl-sys 0.9.118. No target OpenSSL was available via cross pkg-config. First occurrence. Artifact 18287973574. Candidate smoke skipped.
- [Overlay](https://github.com/seagullbird/codex-android-armv7/commit/f0d29b7f9ab47b50c52e0dea22ff573944b569b5) and [CI integration](https://github.com/seagullbird/codex-android-armv7/commit/ec89ab7cfcd7f5fbed0fdebb8cf1f362b3efa464) enable vendoring only for the ARMv7 CLI in the disposable checkout, retaining locked source versions. Offline YAML and Bash syntax passed. Synthetic TOML cases passed for new and existing edges and rejection of version drift, missing source edge, wrong package and duplicate table. Actual upstream lock compatibility and compilation remain unverified.
- CI:52865861987:1 processed. Automatic request 02/08 [023f700](https://github.com/seagullbird/codex-android-armv7/commit/023f700dfe19e4926a5b71a84419e81c8d992169) confirmed in progress on Actions as [run 52867677444](https://github.com/seagullbird/codex-android-armv7/actions/runs/52867677444). Concluded with an MXC build failure. No same-commit retry or hardware handoff.

## Request 02 results (2026-12-31 UTC)

- [Authorization and probe](https://github.com/seagullbird/codex-android-armv7/actions/runs/52867677444) passed again (artifact 18289062208). The pinned build got past OpenSSL discovery and compiled openssl-src. [CLI build](https://github.com/seagullbird/codex-android-armv7/actions/runs/52867677444/job/163664993873) failed with E0433 in mxc-sdk 1.2.0 at dispatch.rs lines 79, 132 and 172 (artifact 18289768296). First occurrence. Candidate smoke skipped.
- [Patch](https://github.com/seagullbird/codex-android-armv7/commit/b7833a7f89d15c624a7ddeb6663cc0844206db0b) excludes only three calls to the unavailable desktop policy hash logger on Android. Those hash logs will be absent. No change to policy checks or runner selection. MXC sandbox support remains unverified. [Workflow](https://github.com/seagullbird/codex-android-armv7/commit/78360ad0300ad364d5ec1d31e418b5241ab44eac) uses a fresh temporary Cargo home and archives the reverse dependency tree and diff.
- Offline YAML, Bash syntax, step order and synthetic Git fixture passed. Verified three guard insertions and rejected missing, extra, shifted or repeated sites, wrong revision, dirty file and non-isolated home. No local Rust compilation.
- CI:52867677444:1 processed. Automatic request 03/08 [71df59b](https://github.com/seagullbird/codex-android-armv7/commit/71df59bb6548d363ee243d92c757c41c6f3b5fe4) confirmed queued on Actions as [run 52870903438](https://github.com/seagullbird/codex-android-armv7/actions/runs/52870903438). Inspect the MXC diff, compiler diagnostics and smoke result on completion. No retry or hardware handoff.

## Request 03 results (2026-12-31 UTC)

- [Run 52870903438](https://github.com/seagullbird/codex-android-armv7/actions/runs/52870903438) passed authorization and Android probe (18290397428). The [build log](https://github.com/seagullbird/codex-android-armv7/actions/runs/52870903438/job/163675901505) shows three Android MXC guards and compilation advanced to codex-exec-server. E0308/E0277 at seven sites in no_follow/unix.rs (327–336 and 420–427), u32 stat mode vs u16 libc constants. First occurrence. Build evidence 18291757958, smoke skipped.
- [Fix](https://github.com/seagullbird/codex-android-armv7/commit/b3f7ded08f597f696d6ee33b3337c853c017ad21) widens only those constants via u32::from in the ARMv7 checkout. Local bash -n and synthetic seven-site transformation passed, with repeated, changed, shifted and truncated input rejected without writes. Python model checked symlink, directory and regular file classification across 65,536 low modes with high bits set. No local Rust build. Verify earlier overlays, android-stat.patch, compilation and candidate smoke in request 04. No retry or handoff.
- CI:52870903438:1 processed. Automatic request 04/08 [5da9aa9](https://github.com/seagullbird/codex-android-armv7/commit/5da9aa90c7225796df03f7a999f0b058b294a26e) confirmed queued on Actions as [run 52873646785](https://github.com/seagullbird/codex-android-armv7/actions/runs/52873646785). Await its result before further changes.


## Active recovery claim

- `CI:52873646785:1` claimed by `cloud-coordinator-52873646785-20261231T014400Z` at `2026-12-31T01:44:00Z`; inspecting the failed ARMv7 build and applying the smallest verified compatibility fix. Lease must not be duplicated while active.

## Request 04 results / Request 05

- Run 52873646785 attempt 1 completed with authorization and Android probe passing; codex-build failed at pagable 0.4.1 static assertion: 32-bit PagableArcInner<[usize; 4]> is 320 bits while the generic [usize; 12] assertion expects 384 bits. Candidate smoke was skipped. Build evidence artifact 18293525494.
- Verified fix commits 281a764d80d821f45911edf15249a42e57055eba and c736694665851750057d0e8b228f49bff2f49f4f add a guarded Android 32-bit [usize; 10] overlay and invoke it before the build. Synthetic overlay test, shell syntax, and Python compilation passed.
- Request 05.json was added in commit e697b6838db53178b63e706182c91ba97f9dfb4f with previous_run=52873646785; Actions run 52881175508 attempt 1 is in progress. No candidate or hardware handoff exists.
- Processed key: CI:52873646785:1. Probe 52861811494 remains link-health only.

## Iteration improvements while request 05 runs (2026-12-31 UTC)

- [Request 05](https://github.com/seagullbird/codex-android-armv7/actions/runs/52881175508) is still on e697b68 at this checkpoint. Authorization and the API 30 probe passed. Its live output reached codex-cli at 02:19:33 UTC and a TUI warning at 02:28:53 UTC. No CLI result yet. The following changes apply to subsequent requests. No new build request or active claim is added here.
- 04d898c avoids unused V8 submodules after an exact pin and locked CLI tree check, adds bounded dependency caching, adapts parallelism and collects independent errors. In request 04, the interval between the V8 fetch and the registry update was 7m52s. No measured speedup yet. 3781d71 separates repair and release optimizations. 7d365cc documents direct run lookup and in-session retries if results are late.
- 3399c0a adds read-only command/exec of id -u and three clean restart checks in the existing emulator session. 6deffce implements verified runtime-only retesting. Offline validation passed 24 unit tests, YAML and shell checks, mock RPC, four simulated device success/failure combinations, six request fixtures and 256 smoke dependency combinations. No real device or Remote validation is inferred.
- Next, process the terminal result of request 05 once. For a build failure, inspect all errors, fix and test them before a normal fix request. If all original jobs pass, the added runtime checks are ready for a next-gate request using the same CLI under [the retest procedure](AUTOMATION.md#runtime-only-follow-up). Verify both digests and preserve original build provenance. A failed or expired artifact cannot be imported. Keep the existing limits and hardware handoff requirements.


## Active recovery claim

- `CI:52881175508:1` claimed by `cloud-coordinator-52881175508-20261231T030500Z` at `2026-12-31T03:05:00Z`; inspecting the candidate-smoke RPC failure and applying the smallest verified app-server invocation fix.

## Request 05 results / Request 06

- Run 52881175508 attempt 1: authorization, ARMv7 build, and API 30 probe all passed. Candidate-smoke verified the ELF as 32-bit ARMv7 and downloaded artifact digest b212f3adb35d1f34626e472e8de544097d546414fc013a93badc193db3ebf5b3, but app-server RPC exited before initialize. The log shows the CLI printed app-server help; upstream's pinned SDK launcher explicitly invokes app-server with --listen stdio://.
- Verified fix commit e89e9ff37fefb2bbd75fa54f73d87961767c6334 changes only the existing RPC invocation to app-server --listen stdio://. Shell syntax and a synthetic invocation test passed.
- Request 06.json was added in commit f5456c4a0bd1edf5a395b4b176f4bcfaa69f8c95 with previous_run=52881175508. Actions run 52890904677 is queued.
- Processed key: CI:52881175508:1. No candidate handoff or hardware execution is authorized yet.

## Request 06 results / Request 07

- Run 52890904677 attempt 1 passed authorization, ARMv7 compilation, and API 30 probe, but candidate-smoke failed before RPC initialization. Artifact 18298767194 contains stderr: `CODEX_HOME points to .../.codex, but that path does not exist`. This is an environment setup failure, not a CLI protocol result.
- Verified fix commit 48baaf41616bb63f312038289f1a6d4bbc21e500 creates the isolated `.codex` directory before launching the candidate. Shell syntax and a synthetic directory-setup test passed.
- Request 07.json was added in commit aa9f3f659add5bcb906e40f4f9de7b983b32349e with previous_run=52890904677. Actions run 52894799605 is queued.
- Processed key: CI:52890904677:1. No candidate handoff or hardware execution is authorized yet.

## Request 07 results / PAUSED

- Run 52894799605 attempt 1 passed authorization, ARMv7 compilation, API 30 probe, ELF32 ARMv7 validation, and app-server JSON-RPC initialize. The first initialize result was `APP_SERVER_INITIALIZE_OK` and confirmed Android platform metadata; the command/exec UID follow-up returned `Bad address (os error 14)` from the Android process-spawn path. The same run's repeat lifecycle check also failed because repeat-runtime-smoke still used the old app-server invocation and did not create CODEX_HOME/.codex. Artifact 18301417763 contains the sanitized RPC evidence.
- Processed key: CI:52894799605:1. No new request was created.
- PAUSED: cumulative automatic build runs reached 8 (initial 52851751142 plus requests 01–07). Per the project stop rule, no request 08 or further build is dispatched. No handoff/ready.json was published; real Remote and hardware validation remain unverified.

## Control state — ACTIVE (owner-authorized continuation)

- Owner authorized exactly eight additional automatic iterations, for a maximum cumulative 16 CI rounds including the initial eight used. Preserve existing free standard runners, no paid services, same safety and acceptance requirements, three consecutive non-progressing same-root-cause stop rule, and bounded retries (retries count toward the new budget). Historical PAUSED above is superseded by this ACTIVE entry. Direct, tested main updates and sequential request files 08–15 are authorized; no 16.json.
- Confirmed request 07 current terminal jobs independently: authorize-build, android-probe and codex-build passed; candidate-smoke failed. The compiled artifact 18301666196 exists, but the original strict retest gate rejects failed runs, so no import or device handoff is permitted yet. Use cache for the next fix and reuse a fully successful direct build only when eligible.
- Request 08 preparation: align all stdio app-server invocations and create isolated CODEX_HOME in the repeat check. Add a diagnostic-only ARM probe of posix_spawn and fork/execv of /system/bin/id with numeric error/wait reports; keep all existing candidate gates mandatory. EFAULT root cause remains unresolved, and translated emulator behavior may differ from native hardware.
- Local checks: 20 unit tests, six handoff tests, shell syntax, YAML and mock RPC passed; host C syntax check passed with target assertions removed only in a temporary validation copy. No new Android or hardware result yet.
- Existing event and hourly recovery automation prompts updated to the cumulative 16-round limit; PR #2 verified open. Next: dispatch exactly request 08 as a separate commit against this tested changeset and save the resulting run. No handoff before command/exec and restart gates pass.

- Request 08 committed as b8dfb6a4de52683f481ccfc1e932b1a2d935a639 against tested fixes d02b934202f158af4b39d380851595a44e3bc8d0. CI [run 52902326065](https://github.com/seagullbird/codex-android-armv7/actions/runs/52902326065) confirmed in_progress (run number 9, attempt 1) on Actions. New authorization: 1/8 rounds dispatched, 7 remain. Wait for its terminal result, no concurrent build or candidate handoff.

## Active recovery claim

- `CI:52902326065:1` claimed by `cloud-coordinator-52902326065-20261231T045653Z-8244693026` at `2026-12-31T04:56:53Z`; investigate remaining command/exec failure and ARM process-spawn diagnostics. Lease must not be duplicated while active.

## Request 08 results / request 09 preparation

- [Run 52902326065](https://github.com/seagullbird/codex-android-armv7/actions/runs/52902326065) attempt 1 (round 9/16) concluded failure: authorize-build, android-probe, and codex-build succeeded; candidate-smoke failed. Cache hit, 4 cargo jobs, iteration compile 16m22s. Build and smoke ELF evidence agree on executable SHA-256 `588b2097929add0f85cdc7a24fd63b2a1642796a98550f1902e498d2976523a9`. The unverified CI archive 18305580115 is ineligible for retest because this run failed.
- Downloaded and matched archive SHA-256 for [probe evidence 18304496100](https://github.com/seagullbird/codex-android-armv7/actions/runs/52902326065/artifacts/18304496100) and [candidate smoke 18305346962](https://github.com/seagullbird/codex-android-armv7/actions/runs/52902326065/artifacts/18305346962). API 30 translated ELF32 ARMv7 execution and initialize passed; all three independent app-server initialize/exit cycles now passed as shell UID 2000. Actual command/exec still returned JSON-RPC -32603, `failed to spawn command: Bad address (os error 14)`. Separate C diagnostic on the x86_64 image: posix_spawn returned 0, executed id as UID 2000, exited 0; plain fork itself returned errno 14. This materially narrows the suspected native-bridge process creation limitation, but does not prove the exact Rust/Codex call path or native-hardware behavior.
- SDK inventory in the verified probe archive lists API-30 google_apis x86 and x86_64 images. The tested workflow change compares x86 using the same ARM binary/API/shell UID and distinct evidence, selects it only if both fixed UID-returning POSIX spawn and fork/execv succeed along with the ARMv7 preflight, otherwise retains x86_64. Actual candidate ELF, CLI, RPC command/exec and three restart gates remain mandatory; no code changes to sandbox, process permissions or upstream CLI. Record pinned Codex and Rust std process-spawn call sites to guide a precise next fix if the alternate also fails. The x86 image's ARM translation capability is not established yet.
- Offline: 24 unit tests (including mocked dual-probe evidence separation and fail-closed image selection), 6 handoff tests, shell syntax, Python AST, YAML and positive/negative mock RPC passed. Host has no Android/NDK validation; this is a targeted environment fix/diagnostic, not delivery. No artifact import or ready manifest. Next: request 09 once as a separate main commit after this exact tested changeset; verify its Actions run. Lease for CI:52902326065:1 remains active until dispatch is recorded and the event released.

- Request 09 committed separately as [d7d506d](https://github.com/seagullbird/codex-android-armv7/commit/d7d506dfa0cc16378ecb2d588868d5ed55bc45b9) against [tested changeset 0c90c71](https://github.com/seagullbird/codex-android-armv7/commit/0c90c710017fae64d0cbbdb819762a833a5f04ae). [Run 52905739688](https://github.com/seagullbird/codex-android-armv7/actions/runs/52905739688) verified queued (attempt 1, round 10/16) in the repository Actions listing. 2/8 resumed rounds dispatched, 6 remain. No identical retry or candidate handoff. Wait for the terminal run; inspect alternate probe and spawn-source evidence plus the full unchanged candidate gates before any next request.
- Processed key: CI:52902326065:1. Released lease `cloud-coordinator-52902326065-20261231T045653Z-8244693026` for `CI:52902326065:1` after confirming request 09 and run 52905739688; no active claim remains.

## Active recovery claim

- `CI:52905739688:1` claimed by `cloud-coordinator-52905739688-20261231T052157Z-8245132485` at `2026-12-31T05:21:57Z`; investigate verified Android spawn path and repeat-process cleanup. Lease must not be duplicated while active.

## Request 09 results / request 10 preparation

- [Run 52905739688](https://github.com/seagullbird/codex-android-armv7/actions/runs/52905739688) attempt 1 (round 10/16) concluded failure. Authorization, probe, and build succeeded; cache hit, four Cargo jobs, iteration compile 10m46s. Both build and candidate ELF files report executable SHA-256 `588b2097929add0f85cdc7a24fd63b2a1642796a98550f1902e498d2976523a9`. CI-only executable archive 18306171177 cannot be imported because the run failed.
- Downloaded and verified archive SHA-256 for [probe 18304524706](https://github.com/seagullbird/codex-android-armv7/actions/runs/52905739688/artifacts/18304524706), [build 18304919601](https://github.com/seagullbird/codex-android-armv7/actions/runs/52905739688/artifacts/18304919601), and [runtime 18305403107](https://github.com/seagullbird/codex-android-armv7/actions/runs/52905739688/artifacts/18305403107). Both API-30 x86 and x86_64 images executed the ARMv7 probe as UID 2000; each posix_spawn executed id successfully but plain fork returned errno 14. Selector correctly retained x86_64. CLI/initialize passed; actual command/exec still returned JSON-RPC -32603, failed to spawn command: Bad address (os error 14). All three repeat initialize calls returned normally, but the third post-exit process snapshot still contained the exact isolated translated candidate; repeat gate failed. No clean lifecycle pass claimed for request 09.
- New pinned source evidence: command_exec.rs:291–305 calls utils/pty spawn_pipe_process_no_stdin and reports the spawn error; utils/pty has posix_child.rs and a spawn helper already, but their complete Android eligibility, cwd and child setup semantics are not yet known from the captured snippets. Pinned Rust std unix.rs:426–456 explicitly excludes Android from the POSIX spawn implementation and sends it to the other path (do_fork calls libc::fork). A blanket cfg change or dropping pre_exec would not be safe. Request 09 rules out the alternate translation image; it is diagnostic progress, not a command execution fix.
- Tested changes: preserve complete pinned utils/pty and app-server command-exec source with archive SHA-256, and relevant Rust std files; gather NDK spawn-header and ARMv7 self-spawn diagnostics for explicit environment, redirected stdout, original pipe descriptor closure, signal default/mask, process group, optional API-available cwd action and nonexistent-executable behavior. They exercise the actual required primitives without changing the CLI, sandbox or permissions. Add bounded post-stdio-exit observation (immediate and up to five one-second polls, all snapshots retained); each of three cycles still requires exact candidate process absence before the next launch, and transport failure or a surviving process is fatal. Do not assume the prior process was a race until real evidence passes.
- Offline validation: 27 unit tests (including host-only GCC warning-clean spawn fixture and mock immediate/delayed/stuck/transport-error cleanup), 6 handoff tests, shell/YAML/Python checks and mock RPC passed. Host fixture removed the target/UID guard only in a temporary x86_64 test copy; checked-in C requires ARMv7/UID 2000. No Android result yet for the new diagnostic. Use the existing cache for the required new build, because failed archives remain ineligible. Next: dispatch request 10 once from this tested changeset using reason fix, save run, and inspect exact source plus capability results to make an auditable equivalent spawn repair if possible. All mandatory candidate gates remain; no handoff. Lease for CI:52905739688:1 remains active until dispatch is recorded and the event released.

- Request 10 committed separately as [5cf7ac6](https://github.com/seagullbird/codex-android-armv7/commit/5cf7ac6ef9b1ca86ddfffdbb03a049c16366dfc1) against [tested changeset 920da3e](https://github.com/seagullbird/codex-android-armv7/commit/920da3eaa6a394380e5bab0bb398fc8634a1faa4). [Run 52908744349](https://github.com/seagullbird/codex-android-armv7/actions/runs/52908744349) verified queued (attempt 1, round 11/16) in the repository Actions listing. 3/8 resumed rounds dispatched, 5 remain. No identical retry or candidate handoff. Wait for terminal results; inspect the complete spawn source, ARM capability evidence, and bounded lifecycle observations before a new fix. If no meaningful progress and the same root cause reaches the stop threshold, record PAUSED rather than continuing blind.
- Processed key: CI:52905739688:1. Released lease `cloud-coordinator-52905739688-20261231T052157Z-8245132485` for `CI:52905739688:1` after confirming request 10 and run 52908744349; no active claim remains.

## Active recovery claim

- `CI:52908744349:1` claimed by `cloud-coordinator-52908744349-20261231T054841Z-8245626448` at `2026-12-31T05:48:41Z`; verify full process evidence and stop-rule status. Lease must not be duplicated while active.

## Request 10 results — PAUSED (command/exec root-cause stop)

- [Run 52908744349](https://github.com/seagullbird/codex-android-armv7/actions/runs/52908744349) attempt 1 (round 11/16) completed failure. All three authorization/probe/build jobs succeeded; candidate-smoke failed. Cache hit, four Cargo jobs, iteration compile 13m05s. Build and candidate ELF agree on executable SHA-256 `588b2097929add0f85cdc7a24fd63b2a1642796a98550f1902e498d2976523a9`, identical to requests 08 and 09. Archive 18306957541 is CI-only and not eligible for retest or hardware handoff.
- Verified downloaded ZIP SHA-256 against Actions for [build 18305949553](https://github.com/seagullbird/codex-android-armv7/actions/runs/52908744349/artifacts/18305949553), [probe 18306563260](https://github.com/seagullbird/codex-android-armv7/actions/runs/52908744349/artifacts/18306563260), and [smoke 18307119698](https://github.com/seagullbird/codex-android-armv7/actions/runs/52908744349/artifacts/18307119698). Pinned upstream `cfbdbdcc4a6308425c91e70d30fca332f1bdd530`, Rust 1.99.1. Inner source archive SHA-256 `f4330b47501c1a5c091940ee5afac7d3e587e92ba48e82ffa594f07f395ff6d6` matches its recorded digest.
- ELF32 ARMv7, translated API 30 shell UID 2000, CLI and app-server initialize passed. The three repeat cycles each observed the exact candidate absent immediately (poll=0, repeat_rc=0), but actual command/exec returned JSON-RPC -32603 with the same EFAULT (os error 14), command_exec_rc=1. No command/exec pass or hardware result.
- Both API-30 x86 and x86_64 translated reference images independently give plain fork errno=14, simple posix_spawn of id succeeds as shell UID 2000, ARM self-spawn with pipes/process group/signal attributes returns errno=14, chdir file action unavailable (NDK header introduced in API 34; runtime symbol absent), missing executable returns spawn success then child exit 127. These distinguish simple native-program launch from the required equivalent ARM child launch; the combined probe does not identify which individual attribute fails.
- Exact archived source confirms utils/pty pipe launch requires NewSession, Explicit descriptor policy, preserved inherited descriptors, cwd/env, and correct reaping. Android takes the Tokio/std fork path; upstream POSIX child backend and registered process-setup helper are gated to supported OSes (Linux helper also depends on fresh image and Linux-specific setup). A blanket Android cfg change, using a shell-wrapper to conceal the failed spawn, dropping child setup/permissions, or treating simple id spawn as command/exec would not preserve the required semantics. No safe equivalent implementation has been demonstrated on either reference image.
- **PAUSED** under the three-consecutive-round same unresolved command/exec failure/no functional progress stop rule. Requests 08, 09, 10 have the same CLI hash and EFAULT; diagnostic learning and lifecycle recovery are useful but do not advance that mandatory command/exec gate. Cumulative CI 11/16; 3/8 extra authorized rounds used, 5 unspent. Do not create request 11, retry, import the failed artifact, publish ready.json, or contact the device. PR #2 remains open as the event channel; leave it and all permissions unchanged.
- A further attempt would require an explicitly reviewed new path, not another identical build: e.g. a genuine API-30 native ARM validation environment within authorized resources, or a narrowly scoped, tested equivalent Android process backend proving session and descriptor isolation, cwd, environment, bounded cleanup and exec-error reporting before full unchanged candidate smoke. A future diagnostic would have to isolate bare ARM self-exec and individual spawn actions rather than assume the combined EFAULT identifies a particular flag. Neither native hardware nor real ChatGPT Mobile Remote has been validated, and no device/account/security changes were made.
- Processed key: CI:52908744349:1. Released lease `cloud-coordinator-52908744349-20261231T054841Z-8245626448` for `CI:52908744349:1`; no active claim remains. The latest control state is PAUSED, superseding prior ACTIVE authorization until an explicit reviewed continuation.
