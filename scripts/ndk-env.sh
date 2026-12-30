#!/usr/bin/env bash
# Source from a shell which exports ANDROID_NDK_HOME.
: "${ANDROID_NDK_HOME:?Set ANDROID_NDK_HOME to an installed NDK}"
ndk_bin="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
test -x "$ndk_bin/armv7a-linux-androideabi30-clang" || return 1
export PATH="$ndk_bin:$PATH"
export CARGO_TARGET_ARMV7_LINUX_ANDROIDEABI_LINKER="$ndk_bin/armv7a-linux-androideabi30-clang"
export CC_armv7_linux_androideabi="$ndk_bin/armv7a-linux-androideabi30-clang"
export CXX_armv7_linux_androideabi="$ndk_bin/armv7a-linux-androideabi30-clang++"
export AR_armv7_linux_androideabi="$ndk_bin/llvm-ar"
export RANLIB_armv7_linux_androideabi="$ndk_bin/llvm-ranlib"
# Leave foreign pkg-config, TLS sources and sandbox behavior untouched until
# the actual dependency graph and error log identify what must change.
