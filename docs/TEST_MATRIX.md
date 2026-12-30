# Test matrix

| ID | Evidence | Acceptance | Status |
|---|---|---|---|
| P0 | local-check output | shell/Python/YAML checks; mock RPC | Local harness only |
| P1 | SDK and actual upstream SHA | reproducible source + compiler | Pending CI |
| P2 | probe ELF + adb output | Android API 30, UID 2000, target ARMv7 EABI, 32-bit ptr, basic thread/atomic/socket pass | Pending CI |
| B1 | dependency tree/build log | locked upstream dependency graph inspected, native ARMv7 Codex linked | Pending CI |
| B2 | readelf/hash | ELF32 ARM; dynamic Android interpreter /system/bin/linker, no glibc dependencies | Pending CI |
| R1 | adb logs | candidate --version, --help, app-server --help, remote-control --help | Pending CI |
| R2 | transcript | JSON-RPC initialize result and clean app-server exit | Pending CI |
| R3 | transcript | verify a harmless app-server command execution using upstream protocol; no model/account needed | Planned |
| R4 | process reports | non-root lifecycle, repeated starts/cleanup, network/TLS with synthetic traffic, RSS and 2GB budget | Planned |
| R5 | package inspection + smoke | complete compatible package including required helpers, foreground/daemon invocation | Planned |
| R6 | authorized test | real Remote auth + correct mobile pairing and remote execution | Requires controlled account/client |
| T1 | Sony ADB, read-only | actual firmware, ABI, SELinux and shell paths; install/rollback in isolated directory | Pending final confirmation |
| T2 | Sony logs | remote wake/reconnect, watch TV unaffected, command execution through mobile | Final device testing only |

An Android 11 x86_64 image with ARM translation is a feasibility probe, not a hardware replica. If ARM ELF cannot launch from ADB shell, mark P2 blocked and attempt a full ARM Android 11 image or genuine ARM reference hardware. No false success or bypass. Direct ADB startup is required; APK-only results are not equivalent. AOSP 32-bit Android image availability and suitable runner capacity are not established yet. 
