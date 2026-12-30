# Maintainer checklist

1. Inspect official upstream at the exact pinned revision. Do not execute arbitrary third-party installation scripts.
2. Start CI and review job logs. Diagnose failures, apply small auditable patches and rerun bounded tests.
3. Preserve the exact revision, toolchain, relevant evidence and next steps in STATUS.md. Do not expose credentials or real device information.
4. A build is not a release. Validate runtime first, then complete packaging, then Remote pairing in a controlled environment.
