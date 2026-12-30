# Agent mailbox

This directory is the asynchronous mailbox between the cloud port agent and the authorized a-Shell Codex hardware worker on the owner's home iPad.

- `ready.json`: absent until a specific candidate is verified by actual non-root Android runtime tests. When present, fetch it and verify `cloud_gate: "PASS"`, candidate ID, artifact location and SHA-256 before considering hardware tests.
- `results/<candidate-id>.json`: optional sanitized hardware result, published only if the hardware worker has authorization to write to this public repository. If that write channel is unavailable, save the result for the owner to relay privately.

Do not put credentials, device serials, IP addresses, account identifiers or raw private TV logs here. See [the handoff protocol](../docs/AGENT_HANDOFF.md). There is currently **no ready candidate**.
