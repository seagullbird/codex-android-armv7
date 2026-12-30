#!/usr/bin/env python3
"""Validate a public candidate mailbox and optionally hash a transferred package.

Does not download an executable, extract archives, execute code or access ADB.
Exit 3 = cloud candidate has not been announced. Exit 2 = invalid/failed.
"""
import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

REPO = "seagullbird/codex-android-armv7"
MAILBOX = f"https://raw.githubusercontent.com/{REPO}/main/handoff/ready.json"
MAX_MANIFEST = 128 * 1024
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SHA1 = re.compile(r"^[0-9a-f]{40}$")
IDENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

def valid_artifact_url(value):
    if not isinstance(value, str):
        return False
    u = urlparse(value)
    if u.scheme != "https" or u.username or u.password or u.port is not None or u.fragment:
        return False
    if u.hostname == "github.com":
        return u.path.startswith(f"/{REPO}/releases/download/") and not u.query
    if u.hostname == "api.github.com":
        return bool(re.fullmatch(rf"/repos/{re.escape(REPO)}/actions/artifacts/[0-9]+/zip", u.path)) and not u.query
    return False

def validate(m):
    if not isinstance(m, dict):
        raise ValueError("manifest must be a JSON object")
    same = {"schema_version": 1, "cloud_gate": "PASS",
            "target": "armv7-linux-androideabi", "android_api": 30}
    for field, expected in same.items():
        if type(m.get(field)) is not type(expected) or m[field] != expected:
            raise ValueError(f"unexpected {field}")
    if not isinstance(m.get("candidate_id"), str) or not IDENT.fullmatch(m["candidate_id"]):
        raise ValueError("invalid candidate_id")
    for field in ("upstream_sha", "workflow_commit"):
        if not isinstance(m.get(field), str) or not SHA1.fullmatch(m[field]):
            raise ValueError(f"invalid {field}")
    for field in ("package_sha256", "executable_sha256"):
        if not isinstance(m.get(field), str) or not SHA256.fullmatch(m[field]):
            raise ValueError(f"invalid {field}")
    if not valid_artifact_url(m.get("artifact_url")):
        raise ValueError("artifact_url must identify an asset or Actions artifact in the project repository")
    evidence = m.get("cloud_evidence")
    if not isinstance(evidence, list) or not evidence or not all(isinstance(x, str) and x.strip() for x in evidence):
        raise ValueError("missing cloud runtime evidence")
    return m

def read_manifest(path):
    if path:
        with open(path, "rb") as f:
            raw = f.read(MAX_MANIFEST + 1)
    else:
        req = urllib.request.Request(MAILBOX, headers={"Accept": "application/json", "User-Agent": "codex-armv7-worker"})
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError("manifest is too large")
    return json.loads(raw)

def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, help="previously fetched manifest; otherwise fetch the fixed project mailbox")
    p.add_argument("--package", type=Path, help="transferred package to hash; not extracted or executed")
    args = p.parse_args()
    try:
        try:
            m = validate(read_manifest(args.manifest))
        except urllib.error.HTTPError as err:
            if args.manifest is None and err.code == 404:
                print(json.dumps({"status":"WAITING_FOR_CLOUD_GATE"}))
                return 3
            raise
        status = "MANIFEST_VALID_PACKAGE_NOT_CHECKED"
        if args.package:
            if hash_file(args.package) != m["package_sha256"]:
                raise ValueError("package SHA-256 mismatch")
            status = "MANIFEST_AND_PACKAGE_SHA256_VALID"
        print(json.dumps({"status": status, "candidate_id": m["candidate_id"],
                          "artifact_url": m["artifact_url"],
                          "package_sha256": m["package_sha256"],
                          "executable_sha256": m["executable_sha256"]}, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, urllib.error.URLError) as err:
        print(json.dumps({"status": "INVALID_OR_UNAVAILABLE", "error": str(err)}), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
