"""Save only disposable third-party build products. Never publish from cache."""
import json
import os
from pathlib import Path
import subprocess


def prune(root, target):
    if root.name != "codex-rs" or root.parent.name != ".upstream":
        raise ValueError("not in a disposable upstream checkout")
    if not target.is_dir() or target.resolve() != root.parent / "target-android-armv7":
        raise ValueError("unexpected target directory")
    metadata = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--no-deps", "--format-version", "1"]))
    if Path(metadata["target_directory"]).resolve() != target.resolve():
        raise ValueError("Cargo target mismatch")
    names = {pkg["name"] for pkg in metadata["packages"] if pkg["id"] in metadata["workspace_members"]}
    if "codex-cli" not in names or len(names) != len(metadata["workspace_members"]):
        raise ValueError("unexpected workspace")
    command = ["cargo", "clean", "--offline", "--locked", "--release", "--target", "armv7-linux-androideabi"]
    for name in sorted(names):
        command.extend(["-p", name])
    subprocess.run(command, check=True)
    if (target / "armv7-linux-androideabi/release/codex").exists():
        raise ValueError("CLI still present")
    mib = int(subprocess.check_output(["du", "-sm", str(target)]).split()[0])
    print(f"Pruned dependency cache size {mib} MiB")
    return 0 < mib <= 3072


if __name__ == "__main__":
    if prune(Path.cwd(), Path(os.environ["CARGO_TARGET_DIR"])):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("ready=true", file=out)
