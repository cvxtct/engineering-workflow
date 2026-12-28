"""GitHub protection previews, opt-in writes and read-back use a local gh double."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class ProtectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli = Path(__file__).resolve().parents[1] / "ew"
        self.record = self.root / "applied.json"
        gh = self.root / "gh"
        gh.write_text("""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
record = Path('applied.json')
if 'graphql' in sys.argv:
    ref = {'name':'trunk', 'target':{'oid':'a'*40}, 'branchProtectionRule':None,
           'rules':{'pageInfo':{'hasNextPage':False}, 'nodes':[]}}
    repo = {'nameWithOwner':'example/tools','viewerPermission':os.getenv('TEST_ROLE','ADMIN'),
            'defaultBranchRef':ref}
    if record.exists() and not os.getenv('TEST_STALE'):
        source = {'enforcement':'ACTIVE','bypassActors':{'totalCount':0}}
        for rule in json.loads(record.read_text())['rules']:
            p = rule.get('parameters', {})
            params = {'strictRequiredStatusChecksPolicy':p.get('strict_required_status_checks_policy'),
                      'requiredStatusChecks':p.get('required_status_checks'),
                      'dismissStaleReviewsOnPush':p.get('dismiss_stale_reviews_on_push'),
                      'requiredApprovingReviewCount':p.get('required_approving_review_count')}
            ref['rules']['nodes'].append({'type':rule['type'].upper(),'parameters':params,'repositoryRuleset':source})
    print(json.dumps({'data':{'viewer':{'login':'operator'}, 'repository':repo}}))
elif 'POST' in sys.argv:
    assert 'repos/example/tools/rulesets' in sys.argv and not record.exists()
    record.write_text(sys.stdin.read())
    print('{"id": 17}')
elif 'repos/example/tools/pulls/42' in sys.argv:
    print(json.dumps({'base':{'ref':'trunk'}, 'head':{'sha':'b'*40,'repo':{'full_name':'example/tools'}}}))
else:
    sha = os.getenv('TEST_SHA', 'a') * 40
    assert any(sha + '/check-runs' in arg for arg in sys.argv)
    print(json.dumps({'check_runs':[{'name':'Build','app':{'slug':'github-actions','id':15368},
                                      'conclusion':'success'}]}))
""")
        gh.chmod(0o755)

    def invoke(self, *args, code=0, **env):
        result = subprocess.run([self.cli, "protect", "example/tools", *args], cwd=self.root,
                                capture_output=True, text=True,
                                env=dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}", **env))
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_preview_apply_and_recheck(self):
        self.assertIn("refs/heads/trunk", self.invoke("--require", "Build"))
        self.assertFalse(self.record.exists())
        self.invoke("--require", "Build", "--apply")
        payload = json.loads(self.record.read_text())
        self.assertEqual(payload["conditions"]["ref_name"]["include"], ["refs/heads/trunk"])
        self.assertEqual(payload["enforcement"], "active")
        self.assertEqual(payload["bypass_actors"], [])
        self.assertEqual({r["type"] for r in payload["rules"]},
                         {"deletion", "non_fast_forward", "pull_request", "required_status_checks"})
        pr = next(r["parameters"] for r in payload["rules"] if r["type"] == "pull_request")
        self.assertEqual(pr["required_approving_review_count"], 1)
        self.assertTrue(pr["dismiss_stale_reviews_on_push"])
        self.assertIn("already", self.invoke("--solo", "--require", "Build", "--apply"))
        self.assertIn("already", self.invoke("--require", "Build", "--apply"))

    def test_solo_creates_mandatory_pr_with_no_approval_and_rechecks(self):
        self.assertIn('"required_approving_review_count": 0', self.invoke("--solo", "--require", "Build"))
        self.assertFalse(self.record.exists())
        self.invoke("--solo", "--require", "Build", "--apply")
        payload = json.loads(self.record.read_text())
        rules = {r["type"]: r.get("parameters") for r in payload["rules"]}
        self.assertEqual(rules["pull_request"]["required_approving_review_count"], 0)
        self.assertTrue(rules["required_status_checks"]["strict_required_status_checks_policy"])
        self.assertEqual(payload["bypass_actors"], [])
        self.assertIn("already", self.invoke("--solo", "--require", "Build", "--apply"))
        self.invoke(code=2)

    def test_fail_closed(self):
        self.invoke("--apply", code=2)
        self.invoke("--require", "Typo", "--apply", code=2)
        self.invoke("--require", "Build", "--apply", code=2, TEST_ROLE="WRITE")
        self.assertFalse(self.record.exists())
        self.invoke("--require", "Build", "--apply", code=2, TEST_STALE="yes")
        self.assertTrue(self.record.exists())

    def test_pr_only_check_uses_pr_head_in_preview(self):
        self.assertIn("Preview only", self.invoke("--pr", "42", "--require", "Build", TEST_SHA="b"))
        self.assertFalse(self.record.exists())
