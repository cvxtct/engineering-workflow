"""Exercise the launcher with disposable Git repos and a stand-in for Codex."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in ("alpha", "beta api", "gamma"):
            subprocess.run(["git", "init", "-q", self.root / name], check=True)
            subprocess.run(["git", "-C", self.root / name, "remote", "add", "origin",
                            "https://github.com/example/" + name.split()[0] + ".git"], check=True)
        self.repo = {
            "viewerPermission": "WRITE",
            "defaultBranchRef": {
                "name": "main", "rules": {"pageInfo": {"hasNextPage": False}, "nodes": []},
                "branchProtectionRule": {
                    "isAdminEnforced": True, "allowsForcePushes": False, "allowsDeletions": False,
                    "requiresApprovingReviews": True, "requiredApprovingReviewCount": 1,
                    "dismissesStaleReviews": True, "bypassPullRequestAllowances": {"totalCount": 0},
                    "requiresStatusChecks": True, "requiresStrictStatusChecks": True,
                    "requiredStatusCheckContexts": ["Unit tests"],
                },
            },
        }
        self.gh = self.root / "gh"
        self.gh.write_text("""#!/usr/bin/env python3
import json, os, sys
repo = json.loads(os.environ["TEST_REPO"])
name = next(arg[5:] for arg in sys.argv if arg.startswith("name="))
repo["nameWithOwner"] = "example/" + name
print(json.dumps({"data": {"viewer": {"login": "worker"}, "repository": repo}}))
""")
        self.gh.chmod(0o755)
        self.started = self.root / "started"
        self.fake = self.root / "codex"
        self.fake.write_text("""#!/usr/bin/env python3
import json, sys
open('../started', 'w').close()
print(json.dumps(sys.argv[1:]))
""")
        self.fake.chmod(0o755)
        self.cli = self.root / "ew"
        self.cli.symlink_to(ROOT / "ew")

    def invoke(self, *args, selection="", code=0):
        result = subprocess.run([self.cli, "session", "--root", self.root, *args],
                                input=selection, cwd=self.root / "gamma", text=True, capture_output=True,
                                env=dict(os.environ, EW_EVENTS="1", EW_EVENT_DIR=str(self.root / "events"), TEST_REPO=json.dumps(self.repo), PATH=f"{self.root}:{os.environ['PATH']}"))
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stderr if "--check" in args else result.stdout

    def test_interactive_codex_scoped_to_selected_repositories(self):
        args = json.loads(self.invoke("beta api=supervised", "alpha", "--minutes", "45", "--workers", "1"))
        self.assertEqual(args[:-1], ["-C", str(ROOT), "--sandbox", "workspace-write",
                                    "--add-dir", str(self.root / "beta api"), "--add-dir", str(self.root / "alpha"),
                                    "--add-dir", str((self.root / "events").resolve())])
        self.assertIn("skills/ew-session/SKILL.md", args[-1])
        self.assertIn("SemVer bump", args[-1])
        self.assertIn("overrides it in chat", args[-1])
        self.assertIn("CHANGELOG.md", args[-1])
        self.assertIn("<version>-<sha12>", args[-1])
        session = json.loads(args[-1].splitlines()[-1])
        self.assertEqual(session["minutes"], 45)
        self.assertEqual(session["workers"], 1)
        self.assertEqual(session["max_open_prs"], 2)
        self.assertEqual(session["projects"], {str(self.root / "beta api"): "supervised",
                                              str(self.root / "alpha"): "manual"})

    def test_preview_matches_launch_and_requires_no_codex(self):
        projects = ("alpha", "beta api", "gamma", "--review", "autonomous", "--max-open-prs", "1")
        args = json.loads(self.invoke(*projects))
        self.fake.unlink()
        self.assertEqual(shlex.split(self.invoke(*projects, "--dry-run")), ["codex", *args])
        self.assertEqual(args.count("--add-dir"), 4)
        session = json.loads(args[-1].splitlines()[-1])
        self.assertEqual(set(session["projects"].values()), {"autonomous"})
        self.assertEqual(session["max_open_prs"], 1)

    def test_ruleset_and_read_only_check(self):
        ref = self.repo["defaultBranchRef"]
        ref["branchProtectionRule"] = None
        rules = ref["rules"]["nodes"]
        for kind, params in [
            ("PULL_REQUEST", {"requiredApprovingReviewCount": 1, "dismissStaleReviewsOnPush": True}),
            ("REQUIRED_STATUS_CHECKS", {"strictRequiredStatusChecksPolicy": True,
                                       "requiredStatusChecks": [{"context": "Unit tests"}]}),
            ("NON_FAST_FORWARD", None), ("DELETION", None),
        ]:
            rules.append({"type": kind, "parameters": params,
                          "repositoryRuleset": {"enforcement": "ACTIVE", "bypassActors": {"totalCount": 0}}})
        self.assertIn("Unit tests", self.invoke("alpha", "--check"))
        self.assertFalse(self.started.exists())
        self.repo["viewerPermission"] = "ADMIN"
        self.assertIn("still requires", self.invoke("alpha", "--solo", "--check"))
        rules[0]["parameters"].update(requiredApprovingReviewCount=0, dismissStaleReviewsOnPush=False)
        self.assertIn("Unit tests", self.invoke("alpha", "--solo", "--check"))
        self.assertFalse(self.started.exists())
        rules[0]["repositoryRuleset"]["bypassActors"]["totalCount"] = 1
        self.invoke("alpha", "--solo", code=2)
        rules.pop(0)
        self.invoke("alpha", "--solo", code=2)
        self.assertFalse(self.started.exists())

    def test_solo_admin_with_mandatory_pr_and_zero_approvals(self):
        self.repo["viewerPermission"] = "ADMIN"
        classic = self.repo["defaultBranchRef"]["branchProtectionRule"]
        classic.update(requiredApprovingReviewCount=0, dismissesStaleReviews=False)
        self.invoke("alpha", code=2)
        args = json.loads(self.invoke("alpha", "--solo"))
        self.assertIn("Watch for manual merges", args[-1])
        self.assertIn("repeat batches per repository", args[-1])
        self.assertIn("leave all merges to the user", args[-1])
        settings = json.loads(args[-1].splitlines()[-1])
        self.assertIs(settings["solo"], True)
        self.assertEqual(settings["max_open_prs"], 2)
        self.assertEqual(settings["projects"], {str(self.root / "alpha"): "manual"})
        self.assertEqual(shlex.split(self.invoke("alpha", "--solo", "--dry-run")), ["codex", *args])

    def test_solo_rejects_agent_merges_and_missing_protections(self):
        for args in [("alpha", "--review", "autonomous"), ("alpha=supervised", "--dry-run"),
                     ("alpha", "gamma=autonomous")]:
            self.invoke(*args, "--solo", code=2)
        classic = self.repo["defaultBranchRef"]["branchProtectionRule"]
        classic.update(requiredApprovingReviewCount=0, dismissesStaleReviews=False)
        for key, value in [("requiresApprovingReviews", False), ("requiredApprovingReviewCount", None),
                           ("isAdminEnforced", False), ("bypassPullRequestAllowances", {"totalCount": 1}),
                           ("requiredStatusCheckContexts", []), ("requiresStrictStatusChecks", False),
                           ("allowsForcePushes", True), ("allowsDeletions", True)]:
            with self.subTest(key=key):
                old = classic[key]
                classic[key] = value
                self.invoke("alpha", "--solo", code=2)
                classic[key] = old
        self.repo["viewerPermission"] = "READ"
        self.invoke("alpha", "--solo", code=2)
        self.assertFalse(self.started.exists())

    def test_no_launch_on_missing_safety_evidence(self):
        ref = self.repo["defaultBranchRef"]
        classic = ref["branchProtectionRule"]
        for obj, key, value in [
            (self.repo, "viewerPermission", "ADMIN"), (ref, "branchProtectionRule", None),
            (classic, "isAdminEnforced", False), (classic, "requiredApprovingReviewCount", 0),
            (classic, "dismissesStaleReviews", False), (classic, "allowsForcePushes", True),
            (classic, "allowsDeletions", True), (classic, "requiresStrictStatusChecks", False),
            (classic, "requiredStatusCheckContexts", []), (classic, "bypassPullRequestAllowances", None),
            (ref["rules"]["pageInfo"], "hasNextPage", True),
        ]:
            with self.subTest(key=key):
                old = obj[key]
                obj[key] = value
                self.invoke("alpha", code=2)
                obj[key] = old
        self.assertFalse(self.started.exists())

    def test_reject_mismatched_push_url_and_api_failure(self):
        subprocess.run(["git", "-C", self.root / "gamma", "remote", "set-url", "--push",
                        "origin", "https://github.com/example/other.git"], check=True)
        self.invoke("alpha", "gamma", code=2)
        self.gh.write_text("#!/bin/sh\nexit 1\n")
        self.invoke("alpha", code=2)
        self.invoke("alpha", "--dry-run")
        self.assertFalse(self.started.exists())

    def test_picker(self):
        subprocess.run(["git", "init", "-q", self.root / "alpha=autonomous"], check=True)
        preview = self.invoke("--dry-run", selection="1 3\n")
        self.assertIn(str(self.root / "alpha"), preview)
        self.assertIn(str(self.root / "gamma"), preview)
        self.assertNotIn(str(self.root / "beta api"), preview)
        self.assertNotIn("autonomous", preview)
        for selection in ("", "\n", "0\n", "1 4\n", "a\n"):
            self.invoke(selection=selection, code=2)

    def test_reject_invalid_targets_and_options_before_launch(self):
        (self.root / "link").symlink_to(self.root / "alpha")
        (self.root / "bad" / ".git").mkdir(parents=True)
        for args in [("alpha", "alpha=manual"), ("alpha", "missing"), ("link",), ("bad",),
                     (str(ROOT),), ("../alpha",), (".",), ("alpha=auto",),
                     ("alpha", "--minutes", "0"), ("alpha", "--workers", "-1"),
                     ("alpha", "--max-open-prs", "0")]:
            with self.subTest(args=args):
                self.invoke(*args, code=2)

    def test_propagate_codex_exit(self):
        self.fake.write_text("#!/bin/sh\nexit 17\n")
        self.invoke("alpha", code=17)

    def test_git_uses_checked_login_only_during_session(self):
        key = "credential.https://github.com.helper"
        subprocess.run(["git", "-C", self.root / "gamma", "config", key, "old-helper"], check=True)
        self.fake.write_text(f"""#!/bin/sh
set -e
test "$GIT_TERMINAL_PROMPT" = 0
test -z "$SSH_AUTH_SOCK"
git config --get-all {key}
""")
        self.assertTrue(self.invoke("alpha").endswith("\n\n!gh auth git-credential\n"))
        self.assertEqual(subprocess.check_output(
            ["git", "-C", self.root / "gamma", "config", "--local", "--get-all", key], text=True),
            "old-helper\n")

    def test_linked_checkout_cannot_get_a_second_writer(self):
        git = ["git", "-C", self.root / "alpha", "-c", "user.name=Test",
               "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "test"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", "--detach", self.root / "linked"], check=True)
        self.invoke("linked", "--dry-run")
        self.invoke("alpha", "linked=manual", code=2)

    def test_local_skill_and_default_root(self):
        self.assertTrue((ROOT / ".agents/skills/ew-session/SKILL.md").samefile(
            ROOT / "skills/ew-session/SKILL.md"))
        preview = subprocess.check_output([self.cli, "session", ROOT.name, "--dry-run"],
                                          cwd=self.root, text=True, env=dict(os.environ, EW_EVENTS="0"))
        self.assertNotIn("--add-dir", shlex.split(preview))
        self.assertIn(str(ROOT), json.loads(shlex.split(preview)[-1].splitlines()[-1])["projects"])
