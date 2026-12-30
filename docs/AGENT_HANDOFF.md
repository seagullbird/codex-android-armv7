# Cloud ↔ iPad hardware-test worker handoff

## Roles

- Cloud port agent: builds pinned Codex, validates ELF, executes it via non-root Android 11 ADB shell in the reference environment, packages only evidenced candidates, and analyzes hardware result reports.
- Home iPad worker: a-Shell Codex already authorized by the owner and connected to the TV's local network. It performs isolated non-root ADB tests using the owner's existing ADB workflow, not firmware or system modifications.
- Owner: may facilitate initial authenticated artifact access or relay a handoff/result if the agents cannot communicate directly; ordinary test iterations should not need manual commands.

## Candidate mailbox

A candidate is eligible for the hardware worker only when a cloud handoff record explicitly states `cloud_gate: PASS` with:
- unique candidate ID, upstream SHA, build/workflow SHA, Android API/ABI, and artifact or package location
- exact SHA-256 of the transferred package and executable
- references to actual Android runtime/JSON-RPC evidence, tested features and known limitations
- read-only preflight, test steps and isolated installation/rollback instructions

The public repository is suitable for generic instructions and non-sensitive handoff metadata. A workflow artifact may require authenticated retrieval or expire; confirm that the iPad can retrieve the candidate through a supported channel. Do not treat an artifact as a ready candidate until the cloud gate passes. If needed, the owner can relay a verified package through a private file transfer (no account secrets in public CI). No verified candidate or mailbox entry exists yet.

## Hardware worker loop

1. Verify candidate ID and SHA-256 before running. Reject an absent, stale, unverified or mismatched handoff. Use an isolated directory under `/data/local/tmp`; do not change firmware, system partitions, SELinux, DRM, bootloader, TV settings or existing apps.
2. Run read-only Android API/ABI and UID preflight, then candidate CLI version/help and app-server handshake. Follow the candidate-specific test instructions. Account authentication or Remote enrollment is a separate user-authorized step; never put credentials into test reports.
3. Retain evidence and report pass/fail per test, exit codes, relevant sanitized diagnostics and candidate identity. Cleanly stop only the isolated candidate process and remove only its installation directory when the test plan requests rollback; never kill unrelated applications.
4. Cloud agent reads the result, classifies the discrepancy (reference runtime versus physical device), patches the pinned source, and repeats cloud validation before issuing the next candidate. A failed hardware candidate is not a release.

## Result schema (illustrative)

```json
{
  "candidate_id": "<verified candidate ID>",
  "package_sha256": "<verified SHA-256>",
  "test_host": "android-11-armv7-hardware",
  "tests": [
    {"id": "preflight", "status": "pass|fail|blocked", "exit_code": 0},
    {"id": "cli_startup", "status": "pass|fail|blocked", "exit_code": 0},
    {"id": "app_server_initialize", "status": "pass|fail|blocked"}
  ],
  "sanitized_diagnostics": [],
  "rollback_completed": true
}
```

Never commit raw device serials, IP addresses, authentication data, account identifiers, private filesystem paths, or other personal device information to the public repository. Share necessary private details only using an owner-approved private channel.

## Availability caveat

An unattended iPad worker is only available while its a-Shell/Shortcut process is running and the home network and TV are reachable. iPadOS may suspend a background app; do not claim continuous availability without an observed health check. The worker should checkpoint and resume safely rather than attempting destructive recovery or changing system settings.
