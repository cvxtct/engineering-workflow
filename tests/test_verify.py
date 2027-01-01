"""Offline gate replay with a real linked worktree and a read-only gh stand-in."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import ew_verify

ROOT = Path(__file__).resolve().parents[1]


def connection(*items):
    return dict(nodes=list(items), pageInfo=dict(hasNextPage=False))


class Gates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        repo = self.root / "repo"
        self.path = self.root / "work"
        self.env = dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}", EW_EVENTS="0",
                        EW_EVENT_DIR=str(self.root / "events"), GIT_CONFIG_GLOBAL=os.devnull)
        def git(path, *args):
            return subprocess.check_output(["git", "-C", path, "-c", "user.name=Demo",
                                            "-c", "user.email=demo@example.org", *args],
                                           text=True, env=self.env).strip()
        self.git = git
        git(self.root, "init", "-q", "-b", "main", "repo")
        git(repo, "remote", "add", "origin", "https://github.com/demo/app.git")
        (repo / "VERSION").write_text("1.0.0")
        git(repo, "add", "VERSION")
        git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")
        git(repo, "worktree", "add", "-qb", "feature", str(self.path))
        git(repo, "commit", "-qm", "base movement", "--allow-empty")
        self.moved = git(repo, "rev-parse", "HEAD")
        (self.path / "VERSION").write_text("1.1.0")
        (self.path / "CHANGELOG.md").write_text("# Changelog\n\n## 1.1.0\n\n- Added feature.")
        git(self.path, "add", ".")
        git(self.path, "commit", "-qm", "feature")
        head = git(self.path, "rev-parse", "HEAD")
        protection = dict(isAdminEnforced=True, allowsDeletions=False, allowsForcePushes=False,
                          requiresApprovingReviews=True, requiredApprovingReviewCount=1, dismissesStaleReviews=True,
                          bypassPullRequestAllowances=dict(totalCount=0), requiresStatusChecks=True,
                          requiresStrictStatusChecks=True, requiredStatusCheckContexts=["unit"])
        ref = dict(name="main", target=dict(oid=base), rules=connection(), branchProtectionRule=protection)
        self.repo = dict(nameWithOwner="demo/app", viewerPermission="WRITE", defaultBranchRef=ref)
        self.issue = dict(number=8, state="OPEN", parent=None, labels=connection(dict(name="ready-for-agent")),
                          assignees=dict(totalCount=0), blockedBy=connection(), timelineItems=connection())
        self.ci = dict(state="SUCCESS", contexts=connection(dict(name="unit", conclusion="SUCCESS", status="COMPLETED")))
        body = "\n".join("## " + k + "\nsecret" for k in
                         ["Criteria", "Evidence", "Skipped checks", "Risks", "Rollback", "Version"])
        self.pr = dict(number=42, state="OPEN", baseRefName="main", baseRefOid=base, headRefOid=head,
                       headRepository=dict(nameWithOwner="demo/app"), headRefName="feature",
                       body=body, author=dict(login="writer"), mergeable="MERGEABLE", mergeStateStatus="CLEAN",
                       reviewDecision="APPROVED", isDraft=False, reviewThreads=connection(),
                       closingIssuesReferences=connection(dict(number=8, repository=dict(nameWithOwner="demo/app"))),
                       latestOpinionatedReviews=connection(dict(author={"__typename":"User","login":"peer"},
                                                               state="APPROVED", commit=dict(oid=head))),
                       commits=connection(dict(commit=dict(oid=head, statusCheckRollup=self.ci))))
        self.tag = dict(ref="refs/tags/1.1.0-" + head[:12], object=dict(sha=head, type="commit"))
        self.gh = self.root / "gh"
        self.gh.write_text("""#!/usr/bin/env python3
import json,sys,pathlib
root=pathlib.Path(__file__).parent
repo,issue,pr,tag=json.loads((root/'responses').read_text())
cmd=' '.join(sys.argv)
if 'mutation' in cmd or '--method' in cmd or not ('graphql' in cmd or 'matching-refs' in cmd):
    (root/'write').touch()
    sys.exit(1)
if 'matching-refs' in cmd:
    print(json.dumps([tag]))
else:
    if 'pullRequest(number:' in cmd: repo={'pullRequest':pr}
    if 'issue(number:' in cmd: repo={'issue':issue}
    print(json.dumps(dict(data=dict(repository=repo,viewer=dict(login='lead')))))
""")
        self.gh.chmod(0o755)
        self.flags = []
        self.proof = self.root / "proof"

    def verify(self, stage, code):
        (self.root / "responses").write_text(json.dumps([self.repo,self.issue,self.pr,self.tag]))
        args = [ROOT / "ew", "verify", "--json", "--stage", stage, "--issue", "8", *self.flags]
        if stage not in ("pre-pr", "pre-dispatch"):
            args.extend(["--pr","42"])
        if self.proof.exists():
            args.extend(["--evidence", self.proof])
        proc = subprocess.run(args, cwd=self.path, env=self.env, text=True, capture_output=True)
        self.assertFalse((self.root / "write").exists())
        self.assertNotIn("secret", proc.stdout + proc.stderr)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["result"], ["passed", "failed", "unknown"][code])
        schema = json.loads((ROOT / "contracts/verification.json").read_text())
        self.assertTrue(set(schema["required"]) <= data.keys())
        self.assertIn(data["schema_version"], schema["properties"]["schema_version"]["enum"])
        item = schema["properties"]["checks"]["items"]
        for check in data["checks"]:
            self.assertTrue(set(item["required"]) <= check.keys())
            self.assertIn(check["result"], item["properties"]["result"]["enum"])
        return data

    def prepare(self, stage):
        initial = self.verify(stage, 2)
        doc = json.loads((ROOT / "examples/verification/evidence.json").read_text())
        doc.update(binding=initial["binding"], observed_at=initial["observed_at"])
        self.proof.write_text(json.dumps(doc))
        return doc

    def merged(self):
        self.issue["state"] = "CLOSED"
        self.pr.update(state="MERGED", mergedAt="2026-01-02T00:00:00Z", mergeCommit=dict(oid=self.pr["headRefOid"]))

    def enhanced_base(self):
        repo = self.root / "repo"
        subprocess.run([ROOT / "ew", "init", "--skills", "enhanced"], cwd=repo,
                       check=True, capture_output=True)
        self.git(repo, "add", "AGENTS.md")
        self.git(repo, "commit", "-qm", "require enhanced skills")
        base = self.git(repo, "rev-parse", "HEAD")
        self.repo["defaultBranchRef"]["target"]["oid"] = self.pr["baseRefOid"] = base

    def test_dispatch_requires_active_skills(self):
        self.enhanced_base()
        doc = self.prepare("pre-dispatch")
        self.verify("pre-dispatch", 2)
        catalog = ["ponytail:ponytail", "ponytail:ponytail-review", "ponytail:ponytail-audit"]
        catalog += ["mattpocock-skills:" + name for name in
                    ("tdd", "pr", "code-review", "research", "codebase-design",
                     "domain-modeling", "grilling", "diagnosing-bugs")]
        doc["checks"]["scope_and_capacity"]["skills"] = catalog[:-1]
        self.proof.write_text(json.dumps(doc))
        report = self.verify("pre-dispatch", 1)
        self.assertIn("diagnosing-bugs", json.dumps(report["checks"]))
        doc["checks"]["scope_and_capacity"]["skills"] = catalog
        self.proof.write_text(json.dumps(doc))
        self.verify("pre-dispatch", 0)

    def test_base_requires_role_specific_skill_evidence(self):
        self.enhanced_base()
        for stage in ("pre-review", "pre-merge"):
            doc = self.prepare(stage)
            checks = doc["checks"]
            checks["criteria"]["skills"] = ["mattpocock-skills:research"]
            used = ["ponytail:ponytail", "mattpocock-skills:pr"]
            checks["implementation"]["skills"] = used
            checks["review"]["skills"] = ["mattpocock-skills:code-review"]
            self.proof.write_text(json.dumps(doc))
            self.verify(stage, 1)
            used.extend(["mattpocock-skills:tdd", "mattpocock-skills:research"])
            self.proof.write_text(json.dumps(doc))
            if stage == "pre-merge":
                self.verify(stage, 1)
                checks["review"]["skills"].append("ponytail:ponytail-review")
                self.proof.write_text(json.dumps(doc))
            self.verify(stage, 2)
            checks["implementation"]["ponytail_mode"] = "full"
            self.proof.write_text(json.dumps(doc))
            self.verify(stage, 0)
            used.remove("mattpocock-skills:tdd")
            self.proof.write_text(json.dumps(doc))
            self.verify(stage, 1)
            checks["criteria"]["no_behavior_change"] = True
            self.proof.write_text(json.dumps(doc))
            self.verify(stage, 0)
            checks["implementation"]["skills"].remove("mattpocock-skills:research")
            self.proof.write_text(json.dumps(doc))
            self.verify(stage, 1)
            self.proof.unlink()

    def test_all_stages(self):
        for stage in ew_verify.STAGES:
            with self.subTest(stage=stage):
                if stage == "post-merge":
                    self.merged()
                if stage == "post-pr":
                    self.verify(stage, 2)
                    self.proof.unlink()
                    self.verify(stage, 0)
                    self.pr["closingIssuesReferences"]["nodes"][0]["number"] = 9
                    self.verify(stage, 1)
                    self.pr["closingIssuesReferences"]["nodes"][0]["number"] = 8
                    self.gh.rename(self.root / "offline")
                    self.gh.write_text("#!/bin/sh\nexit 1\n")
                    self.gh.chmod(0o755)
                    self.verify(stage, 2)
                    (self.root / "offline").replace(self.gh)
                    continue
                doc = self.prepare(stage)
                passed = self.verify(stage, 0)
                self.assertEqual(passed["checks"], self.verify(stage, 0)["checks"])
                self.repo["viewerPermission"] = "READ"
                self.verify(stage, 1)
                self.repo["viewerPermission"] = "WRITE"
                doc["binding"]["schema_version"] = "2.0"
                self.proof.write_text(json.dumps(doc))
                self.verify(stage, 2)

    def test_stale(self):
        doc = self.prepare("pre-merge")
        doc["checks"]["review"]["actor"] = "dev"
        self.proof.write_text(json.dumps(doc))
        self.verify("pre-merge", 1)
        self.proof.unlink()
        self.prepare("pre-merge")
        self.ci["state"] = "FAILURE"
        self.verify("pre-merge", 1)
        self.ci["state"] = "SUCCESS"
        self.pr["headRefOid"] = "a"*40
        self.verify("pre-merge", 2)
        self.proof.unlink()
        self.prepare("pre-pr")
        self.repo["defaultBranchRef"]["target"]["oid"] = self.moved
        self.verify("pre-pr", 2)
        self.repo["defaultBranchRef"]["target"]["oid"] = self.pr["commits"]["nodes"][0]["commit"]["oid"]
        self.verify("pre-pr", 1)

    def test_tag(self):
        self.pr["state"] = "CLOSED"
        self.verify("post-merge", 1)
        self.merged()
        self.prepare("post-merge")
        self.tag["object"]["sha"] = "a"*40
        self.verify("post-merge", 1)

    def test_policy_and_events(self):
        policy = self.root / "policy"
        policy.write_text(json.dumps(dict(schema_version="1.0",checks=["audit"])))
        self.flags = ["--policy",policy,"--override","minor"]
        doc = self.prepare("pre-pr")
        self.verify("pre-pr", 2)
        doc["checks"]["project.audit"] = doc["checks"]["criteria"]
        self.proof.write_text(json.dumps(doc))
        self.verify("pre-pr", 0)
        events = self.root / "events"
        self.assertFalse(events.exists())
        self.env["EW_EVENTS"] = "1"
        self.verify("pre-pr", 0)
        self.assertEqual([json.loads(line)["event"] for f in events.iterdir() for line in f.read_text().splitlines()],
                         ["verification_started","verification_passed"])
        events.chmod(0o755)
        self.verify("pre-pr", 0)

    def test_staged_changes_and_expired_evidence(self):
        doc = self.prepare("pre-pr")
        doc["observed_at"] = "2020-01-01T00:00:00Z"
        self.proof.write_text(json.dumps(doc))
        self.verify("pre-pr", 2)
        (self.path / "VERSION").write_text("1.2.0")
        subprocess.run(["git", "add", "VERSION"], cwd=self.path, env=self.env, check=True)
        self.verify("pre-pr", 1)
