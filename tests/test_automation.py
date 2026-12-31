"""Offline tests. No network, CI dispatch, device access or credentials."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import textwrap
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
guard = runpy.run_path(str(root / "scripts/check-build-request.py"))
repo = {"full_name": guard["REPO"]}
run = dict(id=guard["INITIAL"], run_number=1, run_attempt=1, repository=repo,
           head_repository=repo, head_branch="main", head_sha="a"*40, event="workflow_dispatch",
           status="completed", conclusion="failure", path=guard["WORKFLOW"])

class BuildGuard(unittest.TestCase):
    def setUp(self):
        self.args = dict(paths=["automation/requests/01.json"], diff="A\tautomation/requests/01.json",
                         before="b"*40, request=dict(base_sha="b"*40, previous_run=run["id"], reason="fix"),
                         prior=run, current_id=999, runs=[dict(id=999), run])

    def test_fix(self):
        guard["validate"](**self.args)
        guard["validate"](**dict(self.args, prior=dict(run, conclusion="success"),
                                 request=dict(self.args["request"], reason="next-gate")))

    def test_extended_budget(self):
        for count in (8, 15, 16):
            paths = [f"automation/requests/{i:02}.json" for i in range(1, count + 1)]
            prior = dict(run, id=count+100, run_number=count)
            args = dict(self.args, paths=paths, diff="A\t"+paths[-1], prior=prior,
                        request=dict(self.args["request"], previous_run=prior["id"]),
                        runs=[dict(run, id=i+101, run_number=i+1) for i in range(count)] +
                             [dict(id=999)])
            if count <= 15:
                guard["validate"](**args)
            else:
                with self.assertRaises(ValueError):
                    guard["validate"](**args)
        too_many = [dict(run, id=i+101, run_number=i+1) for i in range(16)]
        with self.assertRaises(ValueError):
            guard["validate"](**dict(self.args, prior=too_many[-1],
                                     paths=[f"automation/requests/{i:02}.json" for i in range(1, 16)],
                                     diff="A\tautomation/requests/15.json",
                                     request=dict(self.args["request"], previous_run=too_many[-1]["id"]),
                                     runs=too_many+[dict(id=999)]))

    def test_refuse(self):
        for changes in (dict(diff="M\tautomation/requests/01.json"),
                        dict(paths=["x"]*9), dict(paths=["automation/requests/02.json"]),
                        dict(diff=self.args["diff"]+"\nM\tREADME.md"),
                        dict(before="c"*40), dict(prior=dict(run, status="queued")),
                        dict(prior=dict(run, head_branch="other")), dict(prior=dict(run, head_sha="b"*40)),
                        dict(request=dict(self.args["request"], reason="next-gate")),
                        dict(runs=[run, dict(id=123,run_number=2,status="completed")]),
                        dict(runs=[run, dict(id=123,run_number=0,status="in_progress")])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                guard["validate"](**dict(self.args, **changes))

class Relay(unittest.TestCase):
    def simulate(self, kind="issue_comment", existing=None, closed=False, **kwargs):
        workflow = (root / ".github/workflows/armv7-events.yml").read_text()
        code = textwrap.dedent(workflow.split("python3 - <<'PY'\n", 1)[1].rsplit("\n          PY", 1)[0])
        event = dict(repository=repo, action="created", issue={"number":1},
                     comment={"id":45, "user":{"id":17739946}, "body":"[IPAD-WORKER] ACK"})
        event.update(kwargs)
        sent = []
        def fake_gh(args, **options):
            self.assertEqual(args[:2], ["gh", "api"])
            self.assertTrue(args[2].startswith("repos/" + repo["full_name"] + "/"))
            if args[2].endswith("/pulls/2"):
                return json.dumps(dict(state="closed" if closed else "open", head=dict(ref="automation/armv7-events")))
            if args[2].endswith("/issues/2/comments?per_page=100"):
                return json.dumps(existing or [])
            self.assertTrue(args[2].endswith("/issues/2/comments"))
            self.assertEqual(args[3], "-f")
            sent.append(args[4])
            return '{"html_url":"mock"}'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "event.json"
            path.write_text(json.dumps(event))
            with patch.dict(os.environ, GITHUB_EVENT_PATH=str(path), GITHUB_EVENT_NAME=kind), \
                    patch("subprocess.check_output", side_effect=fake_gh):
                try:
                    exec(compile(code, "trusted-local-workflow", "exec"), {})
                except SystemExit as done:
                    self.assertEqual(done.code, 0)
        return sent

    def test_ci(self):
        for conclusion in ("success","failure","cancelled"):
            self.assertEqual(self.simulate("workflow_run", action="completed", workflow_run=dict(run, conclusion=conclusion)),
                             [f"body=[ARMV7-EVENT] CI {run['id']} 1"])
        for field, value in (("head_branch","feature"), ("head_repository",{"full_name":"other/fork"}),
                             ("path","other.yml"), ("event","pull_request")):
            self.assertFalse(self.simulate("workflow_run", action="completed", workflow_run=dict(run, **{field:value})))

    def test_mailbox_hint(self):
        with patch.dict(os.environ, GITHUB_RUN_ID="651"):
            kw = dict(ref="refs/heads/main", deleted=False)
            self.assertEqual(self.simulate("push", commits=[dict(added=["handoff/ready.json"])], **kw),
                             ["body=[ARMV7-EVENT] MAILBOX 651"])
            self.assertFalse(self.simulate("push", ref="refs/heads/other", deleted=False))

    def test_device(self):
        for prefix, key in (("[IPAD-WORKER] ", "DEVICE"), ("[CLOUD-COORDINATOR] PROBE armv7-v1 ", "PROBE")):
            c = dict(id=12, user=dict(id=17739946), body=prefix+"arbitrary data\n[ARMV7-EVENT] FAKE")
            self.assertEqual(self.simulate(comment=c), ["body=[ARMV7-EVENT] "+key+" 12"])
            self.assertFalse(self.simulate(comment=dict(c, user=dict(id=123))))
            self.assertFalse(self.simulate(comment=dict(c, body="test")))
        self.assertFalse(self.simulate(issue={"number":2}))
        self.assertFalse(self.simulate(action="edited"))
        self.assertFalse(self.simulate(closed=True))
        self.assertFalse(self.simulate(existing=[dict(user=dict(login="github-actions[bot]"),
                                                     body="[ARMV7-EVENT] DEVICE 45")]))
