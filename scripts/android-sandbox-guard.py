#!/usr/bin/env python3
"""Reject Android platform-sandbox requests when no sandbox is available.

This mitigation does not implement sandboxing. Explicitly unsandboxed requests
remain subject to their existing caller approval and permission semantics.
"""
import hashlib
import sys
from pathlib import Path

FILE = 'sandboxing/src/manager.rs'
PINNED_SHA256 = '43c9197f1089f6f46c829bfed07c3455dd9b6007d7c04852a6877ab733a5ab2e'
OLD = '''                if preference == SandboxablePreference::Require && sandbox == SandboxType::None {
                    return Err(SandboxTransformError::SandboxUnavailable);
                }
                sandbox'''
NEW = '''                if preference == SandboxablePreference::Require && sandbox == SandboxType::None {
                    return Err(SandboxTransformError::SandboxUnavailable);
                }
                // Android currently has no supported platform sandbox. Never silently
                // turn an Auto request that needs restrictions into a native launch.
                #[cfg(target_os = "android")]
                if sandbox == SandboxType::None
                    && self.should_sandbox(request.permissions, preference, enforce_managed_network)
                {
                    return Err(SandboxTransformError::SandboxUnavailable);
                }
                sandbox'''


def transform(root):
    path = Path(root) / FILE
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINNED_SHA256:
        raise ValueError('unexpected pinned source: ' + FILE)
    text = raw.decode('utf-8')
    if text.count(OLD) != 1:
        raise ValueError('unexpected source context: ' + FILE)
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')
    return str(path)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: android-sandbox-guard.py /path/to/codex-rs')
    print(transform(sys.argv[1]))
