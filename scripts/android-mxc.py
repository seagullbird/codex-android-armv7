"""Scope MXC's desktop-only policy logger to its supported targets in CI."""
import os
from pathlib import Path
import subprocess

REV = "d666552e8d88074f337ac522973341221f5f15cb"
FILE = "src/mxc-sdk/src/core/mxc_engine/dispatch.rs"
CALL = "    crate::mxc_engine::run::log_policy_hash(request, logger);"
GUARD = '    #[cfg(not(target_os = "android"))]'


def adapt(source):
    lines = source.splitlines(keepends=True)
    sites = [i for i, line in enumerate(lines, 1) if line.strip() == CALL.strip()]
    if sites != [79, 132, 172] or any(lines[i-1] != CALL + "\n" for i in sites):
        raise ValueError("MXC dispatch changed, review the pinned source")
    for i in reversed(sites):
        lines.insert(i-1, GUARD + "\n")
    return "".join(lines)


def main():
    home = Path(os.environ["CARGO_HOME"]).resolve()
    if home.parent != Path(os.environ["RUNNER_TEMP"]).resolve() or not home.name.startswith("armv7-"):
        raise ValueError("Require a disposable Cargo home")
    repo, = (home / "git/checkouts").glob("mxc-*/d666552*")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])
    path = repo / FILE
    if path.resolve() != path or git("rev-parse", "HEAD").decode().strip() != REV:
        raise ValueError("Unexpected MXC checkout")
    original = git("show", "HEAD:" + FILE)
    if path.read_bytes() != original:
        raise ValueError("Dirty dispatch source")
    path.write_bytes(adapt(original.decode()).encode())
    print(git("diff", "--no-ext-diff", "-U0", "--", FILE).decode(), end="")


if __name__ == "__main__":
    main()
