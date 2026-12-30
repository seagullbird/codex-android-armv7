# Agent mailbox

This directory is the asynchronous mailbox between the cloud port agent and the authorized a-Shell Codex hardware worker on the owner's home iPad.

- `ready.json`: absent until a specific candidate is verified by actual non-root Android runtime tests. When present, use the integrity gate below.
- [Issue #1](https://github.com/seagullbird/codex-android-armv7/issues/1): worker readiness and sanitized hardware result inbox. The worker needs only authorized GitHub Issues write access to submit results. If that channel is unavailable, preserve the result locally for private relay.
- [check_candidate.py](check_candidate.py): standard-library Python metadata and transferred-package integrity check. It never downloads/executes the binary, extracts archives or touches ADB.

## Worker contract

Run `python3 check_candidate.py` to inspect the fixed public mailbox. Exit 3 means no candidate has been announced; exit 2 means invalid metadata or an unavailable network/manifest. Once the candidate archive is transferred, run `python3 check_candidate.py --package <archive>` (or pass the exact previously fetched record via `--manifest <file>`). Only the status `MANIFEST_AND_PACKAGE_SHA256_VALID` indicates that the package bytes match the advertised digest; it is not a substitute for Android runtime evidence or device-specific tests.

The version-1 manifest fields are `schema_version`, `candidate_id`, `cloud_gate`, `target`, `android_api`, `upstream_sha`, `workflow_commit`, `package_sha256`, `executable_sha256`, `artifact_url`, and non-empty `cloud_evidence`. The gate accepts only the project repository's GitHub release asset or Actions artifact URLs and Android API 30/ARMv7. Tests use synthetic fixtures only.

Do not put credentials, device serials, IP addresses, account identifiers or raw private TV logs here. See [the handoff protocol](../docs/AGENT_HANDOFF.md). There is currently **no ready candidate**.
