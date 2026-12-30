#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
src=$(cd "${1:?path to checked out upstream root}" && pwd)
mkdir -p "$root/logs" "$root/dist"
git -C "$src" rev-parse HEAD | tee "$root/logs/upstream-sha.txt"
source "$root/scripts/ndk-env.sh"
cd "$src/codex-rs"
rustup show | tee "$root/logs/rustup.txt"
rustup target add armv7-linux-androideabi
rustc --version | tee "$root/logs/rustc-version.txt"
cargo --version | tee "$root/logs/cargo-version.txt"
"$CC_armv7_linux_androideabi" --version | tee "$root/logs/clang-version.txt"
cargo tree --locked --target armv7-linux-androideabi -p codex-cli > "$root/logs/dependencies.txt" 2>"$root/logs/dependency-errors.txt"
export CARGO_TARGET_DIR="$src/target-android-armv7"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export CARGO_PROFILE_RELEASE_DEBUG=0
# First-pass CLI only, not a complete package; preserve compiler errors.
cargo build --locked --target armv7-linux-androideabi --release -p codex-cli --bin codex 2>&1 | tee "$root/logs/build.log"
install -m 755 "$CARGO_TARGET_DIR/armv7-linux-androideabi/release/codex" "$root/dist/codex"
"$root/scripts/validate-elf.sh" "$root/dist/codex" | tee "$root/logs/codex-elf.txt"
