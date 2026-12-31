#!/usr/bin/env python3
"""Apply the Android socket/tempdir overlay to the pinned Codex checkout."""
import hashlib
import sys
from pathlib import Path

FILES = {
    'uds/src/daemon_directory.rs': 'fd1eae1b3292f4fbc98e482a392d16246baa7fac4593dd7c1818a481fed070d6',
    'cli/src/remote_control_cmd.rs': '8baf41638339d280937c63b9fa9fadbd3a9e879c71113f21be1c0fe44747079e',
}
SOCKET_OLD = '    // Resolve the system alias /tmp -> /private/tmp on macOS.\n    let temporary_root = fs::canonicalize("/tmp")?;'
SOCKET_NEW = '''    // Android has no writable /tmp. This fixed system location does not depend
    // on caller-controlled HOME or TMPDIR; retain the owner/mode checks below.
    #[cfg(target_os = "android")]
    let temporary_root = fs::canonicalize("/data/local/tmp")?;
    #[cfg(not(target_os = "android"))]
    let temporary_root = fs::canonicalize("/tmp")?;'''
DIR_OLD = '''    #[cfg(not(windows))]
    let socket_dir = tempfile::Builder::new()
        .prefix("codex-rc-")
        .tempdir_in("/tmp")
        .or_else(|_| tempfile::tempdir())
        .context("failed to create private app-server socket directory")?;'''
DIR_NEW = '''    #[cfg(target_os = "android")]
    let socket_dir = {
        use std::os::unix::fs::PermissionsExt;
        tempfile::Builder::new()
            .prefix("codex-rc-")
            .permissions(std::fs::Permissions::from_mode(0o700))
            .tempdir()
            .context("failed to create private app-server socket directory")?
    };
    #[cfg(all(not(windows), not(target_os = "android")))]
    let socket_dir = tempfile::Builder::new()
        .prefix("codex-rc-")
        .tempdir_in("/tmp")
        .or_else(|_| tempfile::tempdir())
        .context("failed to create private app-server socket directory")?;'''

def transform(root):
    root = Path(root)
    replacements = [(list(FILES)[0], SOCKET_OLD, SOCKET_NEW), (list(FILES)[1], DIR_OLD, DIR_NEW)]
    prepared = []
    for name, old, new in replacements:
        path = root / name
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != FILES[name]:
            raise ValueError('unexpected pinned source: ' + name)
        text = raw.decode('utf-8')
        if text.count(old) != 1:
            raise ValueError('unexpected source context: ' + name)
        prepared.append((path, text.replace(old, new, 1)))
    for path, text in prepared:
        path.write_text(text, encoding='utf-8')
    return [str(p) for p, _ in prepared]

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: android-socket.py /path/to/codex-rs')
    print('\n'.join(transform(sys.argv[1])))
