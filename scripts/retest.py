"""Import a successful direct build for an explicit runtime-only next gate."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(request, prior, get):
    require(request["reason"] == "next-gate" and prior["conclusion"] == "success"
            and prior["id"] == request["previous_run"] and prior["event"] == "push",
            "retest requires a successful previous automatic run")
    spec = request["retest"]
    artifact = spec["artifact_id"]
    require(type(artifact) is int and artifact > 0, "invalid artifact id")
    require(re.fullmatch("[0-9a-f]{64}", spec["executable_sha256"]), "invalid CLI hash")
    jobs = get(f"runs/{prior['id']}/attempts/{prior['run_attempt']}/jobs")["jobs"]
    for name in ("authorize-build", "codex-build", "android-probe", "candidate-smoke"):
        matched = [j for j in jobs if j["name"] == name]
        require(len(matched) == 1 and matched[0]["conclusion"] == "success",
                f"missing successful original {name}")
    item = get(f"artifacts/{artifact}")
    run = item["workflow_run"]
    require(item["id"] == artifact and item["name"] == "unverified-codex-cli"
            and item["expired"] is False and run["id"] == prior["id"]
            and run["head_sha"] == prior["head_sha"] and run["head_branch"] == "main"
            and run["head_repository_id"] == run["repository_id"] == prior["repository"]["id"],
            "expired or unrelated CLI artifact")
    require(re.fullmatch("sha256:[0-9a-f]{64}", item["digest"]), "missing package digest")
    return item["digest"]


def extract(archive, digest, expected, dest):
    archive.seek(0)
    require("sha256:" + hashlib.file_digest(archive, "sha256").hexdigest() == digest,
            "package digest mismatch")
    with zipfile.ZipFile(archive) as z:
        member, = z.infolist()
        require(member.filename == "codex" and 0 < member.file_size <= 1024**3,
                "expected exactly one CLI")
        with z.open(member) as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out)
    with dest.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, "CLI digest mismatch")


def stage(request, prior, get, repo):
    digest = verify(request, prior, get)
    spec = request["retest"]
    artifact = spec["artifact_id"]
    expected = spec["executable_sha256"]
    dest = Path("dist/codex")
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryFile() as tmp:
        subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact}/zip"],
                       stdout=tmp, check=True, timeout=150)
        extract(tmp, digest, expected, dest)
    print("Runtime-only source", prior["id"], prior["head_sha"], artifact, digest, expected)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print("retest_sha=" + expected, file=out)
