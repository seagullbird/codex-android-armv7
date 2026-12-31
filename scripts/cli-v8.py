"""Resolve the pinned V8 manifest without its submodules for CLI-only CI."""
from pathlib import Path
import subprocess
import tomllib

UPSTREAM = "cfbdbdcc4a6308425c91e70d30fca332f1bdd530"
REV = "90a65f887a0c0f048f3784afbcb320b373c8a2e0"
URL = "https://github.com/openai-oss-forks/rusty_v8.git"
TARGET = "armv7-linux-androideabi"
LOCAL = "../../.v8-meta"


def plan(manifest, lock, v8):
    # Keep the actual upstream manifest and every dependency, including V8.
    # Only the source of this one unused package may change.
    expected = {"git": URL, "rev": REV}
    patch = tomllib.loads(manifest)["patch"]["crates-io"]["v8"]
    source = f"git+{URL}?rev={REV}#{REV}"
    package = tomllib.loads(v8)["package"]
    model = tomllib.loads(lock)
    entry, = [p for p in model["package"] if p["name"] == "v8"]
    if (patch != expected or package["name"] != "v8" or package["version"] != "152.2.0"
            or entry["version"] != package["version"] or entry.pop("source") != source):
        raise ValueError("unexpected V8 pin")
    original = f'v8 = {{ git = "{URL}", rev = "{REV}" }}'
    replacement = f'v8 = {{ path = "{LOCAL}" }}'
    if manifest.count(original) != 1:
        raise ValueError("unexpected V8 patch")
    manifest = manifest.replace(original, replacement)
    lock = lock.replace(f'source = "{source}"\n', "")
    if tomllib.loads(lock) != model:
        raise ValueError("unexpected lock changes")
    return manifest, lock


def check_tree(tree):
    crates = {line.split()[0] for line in tree.splitlines() if line.strip()}
    if "codex-cli" not in crates or "v8" in crates:
        raise ValueError("cannot prove V8 is absent from the CLI build")


def use_local(root, inspect):
    paths = [root / "Cargo.toml", root / "Cargo.lock"]
    original = [p.read_text() for p in paths]
    new = plan(*original, (root / LOCAL / "Cargo.toml").read_text())
    valid = False
    try:
        for path, data in zip(paths, new):
            path.write_text(data)
        check_tree(inspect())
        valid = True
    finally:
        if not valid:
            for path, data in zip(paths, original):
                path.write_text(data)


def main():
    root = Path.cwd()
    meta = root / LOCAL

    def sha(path):
        return subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()

    def inspect():
        tree = subprocess.check_output(
            ["cargo", "tree", "--locked", "--target", TARGET, "-p", "codex-cli",
             "--edges", "normal,build", "--prefix", "none"], text=True)
        (root / "../../logs/cli-build-tree.txt").write_text(tree)
        return tree

    try:
        if sha(root) != UPSTREAM or not (meta / ".git").is_dir() or sha(meta) != REV:
            raise ValueError("missing or different checkout")
        subprocess.run(["git", "-C", meta, "diff", "--quiet", "HEAD", "--", "Cargo.toml"], check=True)
        use_local(root, inspect)
    except (KeyError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Using original V8 git source ({exc})")
        return
    print(f"CLI excludes V8. Resolved {REV} without submodules.")


if __name__ == "__main__":
    main()
