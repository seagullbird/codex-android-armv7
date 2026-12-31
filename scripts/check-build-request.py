"""Fail closed on stale, repeated, concurrent, or over-budget automatic builds."""
import json
import os
from pathlib import Path
import re
import subprocess

REPO = "seagullbird/codex-android-armv7"
WORKFLOW = ".github/workflows/ci-first-pass.yml"
INITIAL = 52851751142
LIMIT = 15  # Initial run + 15 sequential requests = 16 cumulative runs

def require(condition, why):
    if not condition:
        raise ValueError(why)

def validate(paths, diff, before, request, prior, current_id, runs):
    count = len(paths)
    require(1 <= count <= LIMIT, "automatic build budget exhausted or no request")
    expected = [f"automation/requests/{i:02}.json" for i in range(1, count + 1)]
    require(paths == expected and diff == "A\t" + expected[-1], "add exactly one new sequential request in a separate commit")
    require(request.get("base_sha") == before and re.fullmatch("[a-f0-9]{40}", before), "stale request")
    require(request.get("reason") in ("fix", "next-gate"), "not a build request")
    predecessor = request.get("previous_run")
    require(type(predecessor) is int and predecessor > 0 and (count != 1 or predecessor == INITIAL), "invalid predecessor")
    require(prior["id"] == predecessor and prior["repository"]["full_name"] == REPO
            and prior["path"] == WORKFLOW and prior["head_branch"] == "main"
            and prior["status"] == "completed" and prior["conclusion"] in ("success", "failure", "timed_out"),
            "prior CI is not a completed project run")
    require(request["reason"] != "next-gate" or prior["conclusion"] == "success", "previous gate did not pass")
    require(prior["head_sha"] != before, "no changes since prior run")
    older = [r for r in runs if r["id"] != current_id]
    require(len(older) < LIMIT + 1, "cumulative run budget exhausted")
    require(older and max(older, key=lambda r: r["run_number"])["id"] == predecessor,
            "another build superseded this request")
    require(all(r["status"] == "completed" for r in older), "another build is active")

def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    before = event["before"]
    require(event["ref"] == "refs/heads/main" and not event["forced"]
            and event["repository"]["full_name"] == REPO, "main fast-forward only")
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()
    require(git("rev-parse", "HEAD^") == before and git("rev-parse", "HEAD") == event["after"],
            "push the request separately after the tested changes")
    diff = git("diff", "--name-status", before, "HEAD")
    paths = sorted(str(p) for p in Path("automation/requests").glob("*.json"))
    require(0 < len(paths) <= LIMIT, "missing request or budget exhausted")
    path = Path(paths[-1])
    require(not path.is_symlink() and path.stat().st_size < 1024, "invalid request")
    request = json.loads(path.read_text())
    prev = request["previous_run"]
    require(type(prev) is int and prev > 0, "invalid prior ID")
    def get(url):
        return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{url}"], timeout=30))
    prior = get(f"runs/{prev}")
    runs = get("workflows/ci-first-pass.yml/runs?branch=main&per_page=30")["workflow_runs"]
    validate(paths, diff, before, request, prior, int(os.environ["GITHUB_RUN_ID"]), runs)
    if "retest" in request:
        from retest import stage
        stage(request, prior, get, REPO)
    elif request["reason"] == "fix" and request.get("build_profile", "iteration") == "iteration":
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("build_profile=iteration", file=out)
    print("Accepted", path, "after run", prev)

if __name__ == "__main__":
    main()
