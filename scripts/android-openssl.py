# Add a target-only feature edge in the disposable checkout. Keep all
# versions and checksums pinned, including the OpenSSL source crate.
from pathlib import Path
import tomllib

manifest = Path("cli/Cargo.toml")
lock = Path("Cargo.lock")
original = manifest.read_text()
if tomllib.loads(original)["package"]["name"] != "codex-cli":
    raise SystemExit("Unexpected CLI package")
raw = lock.read_text()
packages = tomllib.loads(raw)["package"]
sys, = [p for p in packages if p["name"] == "openssl-sys"]
if sys["version"] != "0.9.118" or "openssl-src" not in sys["dependencies"]:
    raise SystemExit("Review upstream OpenSSL source lock before building")
cli, = [p for p in packages if p["name"] == "codex-cli"]
if "openssl-sys" not in cli["dependencies"]:
    start = raw.index('\nname = "codex-cli"\n')
    pos = raw.index('dependencies = [\n', start) + len('dependencies = [\n')
    raw = raw[:pos] + ' "openssl-sys",\n' + raw[pos:]
    cli["dependencies"].insert(0, "openssl-sys")
    if tomllib.loads(raw)["package"] != packages:
        raise SystemExit("Unexpected lock change")
patch = """
[target.armv7-linux-androideabi.dependencies.openssl-sys]
version = "=0.9.118"
features = ["vendored"]
"""
tomllib.loads(original + patch)
manifest.write_text(original + patch)
lock.write_text(raw)
