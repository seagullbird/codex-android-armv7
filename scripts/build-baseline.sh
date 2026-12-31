#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
src=$(cd "${1:?path to checked out upstream root}" && pwd)
mkdir -p "$root/logs" "$root/dist"
git -C "$src" rev-parse HEAD | tee "$root/logs/upstream-sha.txt"
source "$root/scripts/ndk-env.sh"
cd "$src/codex-rs"
# ARMv7 Bionic stat.st_mode is u32 but libc's file-type constants are u16.
# Widen constants only. Keep the full mode and all no-follow checks intact.
python3 - <<'PY'
from pathlib import Path

source = Path("exec-server/src/no_follow/unix.rs")
lines = source.read_text().splitlines(keepends=True)
sites = {
    327: "let kind = metadata.st_mode & libc::S_IFMT;",
    328: "if kind == libc::S_IFLNK {",
    335: "is_directory: kind == libc::S_IFDIR,",
    336: "is_file: kind == libc::S_IFREG,",
    420: "let kind = metadata.st_mode & libc::S_IFMT;",
    421: "if kind == libc::S_IFLNK {",
    427: "let flags = if kind == libc::S_IFDIR {",
}
for number, expected in sites.items():
    if number > len(lines) or lines[number - 1].strip() != expected:
        raise SystemExit(f"Review Android stat overlay at {source}:{number}")
    constant = expected.split("libc::")[1].split()[0].rstrip(";,")
    token = "libc::" + constant
    lines[number - 1] = lines[number - 1].replace(token, f"u32::from({token})")
source.write_text("".join(lines))
PY
git diff -- exec-server/src/no_follow/unix.rs | tee "$root/logs/android-stat.patch"
python3 "$root/scripts/android-socket.py" "$src/codex-rs"
git diff -- uds/src/daemon_directory.rs cli/src/remote_control_cmd.rs | tee "$root/logs/android-socket.patch"
python3 "$root/scripts/android-sandbox-guard.py" "$src/codex-rs"
git diff -- sandboxing/src/manager.rs | tee "$root/logs/android-sandbox-guard.patch"
python3 "$root/scripts/android-pagable.py" | tee "$root/logs/android-pagable.txt"
rustup show | tee "$root/logs/rustup.txt"
rustup target add armv7-linux-androideabi
rustc --version | tee "$root/logs/rustc-version.txt"
cargo --version | tee "$root/logs/cargo-version.txt"
"$CC_armv7_linux_androideabi" --version | tee "$root/logs/clang-version.txt"
cargo tree --locked --target armv7-linux-androideabi -p codex-cli > "$root/logs/dependencies.txt" 2>"$root/logs/dependency-errors.txt"
export CARGO_TARGET_DIR="$src/target-android-armv7"
# Keep parallelism within the CPU and memory available to this hosted job.
jobs=$(nproc)
mem_jobs=$(awk '/^MemAvailable:/ {print int($2 / 3145728)}' /proc/meminfo)
if (( jobs > mem_jobs )); then jobs=$mem_jobs; fi
if (( jobs < 1 )); then jobs=1; fi
if (( jobs > 4 )); then jobs=4; fi
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-$jobs}"
echo "cargo jobs=$CARGO_BUILD_JOBS" | tee "$root/logs/parallelism.txt"
export CARGO_PROFILE_RELEASE_DEBUG=0
case "${ARMV7_BUILD_PROFILE:-release}" in
  iteration)
    # Porting builds use the same target, features and locked graph. Reduce
    # time spent optimizing a binary that may never pass Android startup.
    export CARGO_PROFILE_RELEASE_LTO=off
    export CARGO_PROFILE_RELEASE_OPT_LEVEL=1
    export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
    echo "iteration: lto=off opt-level=1 codegen-units=16" ;;
  release) echo "release: upstream optimization settings" ;;
  *) echo "Unknown ARMV7 build profile" >&2; exit 2 ;;
esac > "$root/logs/build-profile.txt"
cat "$root/logs/build-profile.txt"
# Continue independent crates after errors. pipefail still blocks installation.
cargo build --locked --keep-going --timings --target armv7-linux-androideabi --release -p codex-cli --bin codex 2>&1 | tee "$root/logs/build.log"
install -m 755 "$CARGO_TARGET_DIR/armv7-linux-androideabi/release/codex" "$root/dist/codex"
"$root/scripts/validate-elf.sh" "$root/dist/codex" | tee "$root/logs/codex-elf.txt"
