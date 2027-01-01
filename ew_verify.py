"""Read-only delivery checks. Missing evidence is never a pass."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import ew_events
import ew_github

DEVELOPER_SKILLS = {"ponytail:ponytail", "mattpocock-skills:pr"}
REVIEW_SKILLS = {"mattpocock-skills:code-review", "ponytail:ponytail-review"}
CONDITIONAL_SKILLS = {"mattpocock-skills:" + name for name in
                      ("grilling", "domain-modeling", "codebase-design", "research", "diagnosing-bugs")}
CATALOG = DEVELOPER_SKILLS | REVIEW_SKILLS | CONDITIONAL_SKILLS | {"ponytail:ponytail-audit", "mattpocock-skills:tdd"}
STAGES = ("pre-dispatch", "pre-pr", "post-pr", "pre-review", "pre-merge", "post-merge")
ERRORS = (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError,
          subprocess.SubprocessError, OverflowError, RecursionError)
VERSION = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
PR = """
pullRequest(number: NUMBER) {
  number state isDraft baseRefName baseRefOid headRefOid headRefName
  headRepository { nameWithOwner }
  body mergeable mergeStateStatus reviewDecision mergedAt mergeCommit { oid }
  author { login }
  closingIssuesReferences(first:100) { nodes { number repository { nameWithOwner } } pageInfo { hasNextPage } }
  reviewThreads(first:100) { nodes { isResolved } pageInfo { hasNextPage } }
  latestOpinionatedReviews(first:100) {
    nodes { author { login __typename } state commit { oid } submittedAt }
    pageInfo { hasNextPage }
  }
  commits(last:1) { nodes { commit { oid statusCheckRollup {
    state contexts(first:100) {
      pageInfo { hasNextPage }
      nodes { ... on CheckRun { name status conclusion } ... on StatusContext { context state } }
    }
  } } } }
}"""
ISSUE = """
issue(number: NUMBER) {
  number state updatedAt parent { number }
  assignees { totalCount }
  labels(first:100) { nodes { name } pageInfo { hasNextPage } }
  blockedBy(first:100) { nodes { state } pageInfo { hasNextPage } }
  timelineItems(first:100,itemTypes:[CROSS_REFERENCED_EVENT]) {
    pageInfo { hasNextPage }
    nodes { ... on CrossReferencedEvent { source { ... on PullRequest { state } } } }
  }
}"""


def query(project, fragment, number):
    owner, name = project.split("/")
    query_text = ("query($owner:String!,$name:String!){repository(owner:$owner,name:$name){"
                  + fragment.replace("NUMBER", str(number)) + "}}")
    result = ew_github.api("graphql", "-f", "owner=" + owner, "-f", "name=" + name, "-f", "query=" + query_text)
    if result.get("errors"):
        raise ValueError
    return next(iter(result["data"]["repository"].values()))


def nodes(connection):
    if connection["pageInfo"]["hasNextPage"] is not False or not isinstance(connection["nodes"], list):
        raise ValueError
    return connection["nodes"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError
    return value


def git(path, *args):
    return subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", path, *args],
                          capture_output=True, text=True, timeout=15, check=True,
                          env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")).stdout.rstrip("\n")


def version(path, revision, filename):
    text = git(path, "show", revision + ":" + filename)
    versions = re.findall(r'''(?m)^(?:VERSION|version)\s*=\s*["']([^"']+)["']\s*$''', text)
    if filename.endswith(".json"):
        versions = [json.loads(text)["version"]]
    elif filename.endswith("VERSION"):
        versions = [text.strip()]
    elif filename.endswith(".toml"):
        sections = re.findall(r"(?ms)^\[(?:package|project|workspace.package)\]\s*$(.*?)(?=^\[|\Z)", text)
        versions = [v for part in sections for v in re.findall(r'''(?m)^version\s*=\s*["']([^"']+)["']''', part)]
    if len(versions) != 1 or not re.fullmatch(VERSION, versions[0]):
        raise ValueError
    return versions[0]


def read_document(path):
    def unique(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError
        return values
    return json.loads(path.read_text(), object_pairs_hook=unique)


def policy(args):
    config = read_document(args.policy) if args.policy else {"schema_version": "1.0"}
    if config["schema_version"] != "1.0" or config.keys() - {
        "schema_version", "manifest", "copies", "checks", "target", "link", "merge", "tag"
    }:
        raise ValueError
    if config.get("link", "close") not in ("close", "ref") or type(config.get("tag", True)) is not bool:
        raise ValueError
    if args.override and args.override not in ("major", "minor", "patch", "none") and not re.fullmatch(VERSION, args.override):
        raise ValueError
    if config.get("merge", "manual") not in ("manual", "supervised", "autonomous"):
        raise ValueError
    for name in ("checks", "copies"):
        if not isinstance(config.get(name, []), list):
            raise ValueError
    for filename in [config.get("manifest", "VERSION"), *config.get("copies", [])]:
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+(/[a-zA-Z0-9_.-]+)*", filename) or ".." in filename.split("/"):
            raise ValueError
    for key in config.get("checks", []):
        if not re.fullmatch("[a-z][a-z0-9_-]{0,39}", key):
            raise ValueError
    return config


def command(parsers, positive):
    parser = parsers.add_parser("verify", help="Check delivery evidence without making changes", allow_abbrev=False)
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--json", action="store_true", required=True)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--issue", type=positive)
    parser.add_argument("--pr", type=positive)
    parser.add_argument("--solo", action="store_true")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--override", help="Explicit owner version, bump level or none")


class Verification:
    def __init__(self, args):
        self.args = args
        self.checks = []
        self.report = dict(schema_version="1.0", stage=args.stage, project=None, issue=args.issue,
                           pr=args.pr, observed_at=ew_events.now(), policy=None, checks=self.checks)
        self.proof = {}
        self.event = None

    def check(self, key, value, remedy, source, applicable=True):
        result = ("inapplicable" if not applicable else "unknown" if value is None
                  else "passed" if value else "failed")
        self.checks.append(dict(id=key, applicable=applicable, required=applicable, result=result,
                                reason={"passed": "Confirmed", "inapplicable": "Excluded by policy"}.get(result, remedy),
                                evidence=[source]))

    def attest(self, key, role):
        item = self.proof.get(key, {})
        valid = None
        if (item.get("role") == role and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", item.get("actor", ""))
                and re.fullmatch("[0-9a-f]{64}", item.get("digest", ""))):
            valid = {"pass": True, "fail": False}.get(item.get("verdict"))
        source = "sha256:" + item["digest"] if valid is not None else "attestation"
        self.check(key, valid, "Obtain fresh " + role + " evidence for this revision", source)
        return item.get("actor") if valid else None

    def skills(self, key, required):
        """Check skill IDs inside an existing role-bound attestation."""
        supplied = self.proof.get(key, {}).get("skills")
        known = isinstance(supplied, list) and all(isinstance(s, str) for s in supplied)
        missing = sorted(required.difference(supplied if known else []))
        self.check(key + "_skills", not missing if known else None,
                   "Provide evidence for " + ", ".join(missing), "attestation")

    def observe(self, enhanced_at):
        a, r = self.args, self.report
        stage, path = a.stage, a.project
        config = policy(a)
        r["policy"] = digest([config, a.solo, a.override, "workflow-1"])
        project = ew_github.origin(path)
        if re.search("gh[pousr]_|github_pat_|AKIA|password|secret|token", project, re.I):
            raise ValueError
        r["project"] = project
        if os.getenv("EW_EVENTS") == "1":
            session = os.getenv("EW_SESSION_ID")
            self.event = dict(project=project, stage=stage, policy=r["policy"], producer="ew",
                              session_id=session or ew_events.identifier(),
                              task_id=os.getenv("EW_TASK_ID") or (f"issue-{a.issue}" if a.issue else f"pr-{a.pr}"),
                              attempt_id=os.getenv("EW_ATTEMPT_ID") or ew_events.identifier(),
                              mode="interactive" if session else "automated")
            self.event.update({k: r[k] for k in ("issue", "pr") if r[k] is not None})
            ew_events.publish("verification_started", **self.event)
        root = path.samefile(git(path, "rev-parse", "--show-toplevel"))
        repo, login = ew_github.repository(project)
        self.check("repository", root, "Select the checkout root and verify origin", "git+github")
        permission = repo["viewerPermission"]
        self.check("permissions", permission == "WRITE" or (a.solo and permission == "ADMIN"),
                   "Check authenticated account permissions", "github")
        required, missing = ew_github.protections(repo, solo=a.solo)
        self.check("merge_policy_mode", not a.solo or config.get("merge", "manual") == "manual",
                   "Keep solo mode manual", "policy")
        self.check("protection", not missing, "Restore strict protected branch rules", "github")
        ref = repo["defaultBranchRef"]
        target = config.get("target", ref["name"])
        r["base"] = sha(ref["target"]["oid"])
        if target != ref["name"]:
            # Protection information covers only the default branch.
            self.check("target_policy", None, "Verify protection on the alternate target", "github")
        pr = None
        if stage in ("pre-dispatch", "pre-pr"):
            if not a.issue or a.pr:
                raise ValueError
            if stage == "pre-pr":
                r["head"] = sha(git(path, "rev-parse", "HEAD"))
        else:
            if not a.pr:
                raise ValueError
            pr = query(project, PR, a.pr)
            if pr["number"] != a.pr:
                raise ValueError
            r["head"] = sha(pr["headRefOid"])
            self.check("source", pr["headRepository"]["nameWithOwner"].lower() == project.lower()
                       and pr["headRefName"] != target, "Verify the assigned branch and origin", "github")
            self.check("target", pr["baseRefName"] == target, "Retarget the PR", "github")
            if stage == "post-merge":
                merged = pr["state"] == "MERGED" and bool(pr["mergedAt"])
                self.check("merged", merged, "Confirm GitHub merge state and timestamp", "github")
                if not merged:
                    return
                r["merge"] = sha(pr["mergeCommit"]["oid"])
                r["base"] = sha(pr["baseRefOid"])
            else:
                self.check("open", pr["state"] == "OPEN", "Select an open PR", "github")
                self.check("current_base", True if sha(pr["baseRefOid"]) == r["base"] else None,
                           "Refresh the base and review again", "github")
            links = [(v["repository"]["nameWithOwner"].lower(), v["number"])
                     for v in nodes(pr["closingIssuesReferences"])]
            if not a.issue and len(links) == 1 and links[0][0] == project.lower():
                r["issue"] = links[0][1]
            close = config.get("link", "close") == "close"
            linked = (links == [(project.lower(), r["issue"])] if close else
                      not links and bool(re.search(rf"(?im)^Refs #{r['issue']}\s*$", pr["body"])))
            self.check("link", linked if r["issue"] else None, "Supply the intended issue and correct PR linkage", "github")
            if not r["issue"]:
                return
            if stage != "post-merge":
                metadata = all(re.search(rf"(?im)^#+ +{key}\s*\n\s*[^#\s]", pr["body"])
                               for key in ("Criteria", "Evidence", "Skipped checks", "Risks", "Rollback", "Version"))
                self.check("metadata", metadata, "Complete all six PR sections", "github")
        issue = query(project, ISSUE, r["issue"])
        if issue["number"] != r["issue"]:
            raise ValueError
        labels = {v["name"] for v in nodes(issue["labels"])}
        binding = {k: v for k, v in r.items() if k not in ("observed_at", "checks")}
        state = [repo, login, issue, pr]
        if stage == "pre-pr":
            branch = git(path, "branch", "--show-current")
            state.extend([str(path.resolve()), branch, git(path, "ls-files", "--stage")])
        binding["state"] = digest(state)
        r["binding"] = binding
        if a.evidence:
            doc = read_document(a.evidence)
            if set(doc) != {"binding", "observed_at", "checks"} or not isinstance(doc["checks"], dict):
                raise ValueError
            stamp = datetime.fromisoformat(doc["observed_at"].replace("Z", "+00:00"))
            age = (datetime.now(timezone.utc) - stamp).total_seconds()
            if digest(doc["binding"]) == digest(binding) and 0 <= age <= 3600:
                self.proof = doc["checks"]
            else:
                self.check("freshness", None, "Refresh stale or unsupported evidence", "attestation")
        for key in config.get("checks", []):
            self.attest("project." + key, "lead")
        if stage == "pre-dispatch":
            self.check("eligible", issue["state"] == "OPEN" and "ready-for-agent" in labels,
                       "Check readiness and issue state", "github")
            self.check("ownership", issue["assignees"]["totalCount"] == 0 and "in-progress" not in labels,
                       "Reconcile the current claim", "github")
            self.check("blockers", all(v["state"] == "CLOSED" for v in nodes(issue["blockedBy"])),
                       "Verify prerequisite completion", "github")
            existing = any(v["source"].get("state") == "OPEN" for v in nodes(issue["timelineItems"]))
            self.check("existing_work", not existing, "Check linked PRs", "github")
            self.attest("scope_and_capacity", "lead")
            if enhanced_at(path, r["base"]):
                self.skills("scope_and_capacity", CATALOG)
        if stage in ("pre-pr", "pre-merge"):
            if stage == "pre-pr":
                isolated = (r["base"] != r["head"] and bool(branch) and branch != target and
                            git(path, "rev-parse", "--git-dir") != git(path, "rev-parse", "--git-common-dir"))
                staged = git(path, "diff-index", "--cached", "--no-ext-diff", "--no-textconv", "--name-only", "HEAD", "--")
                self.check("index", not staged, "Commit the proposed revision before checking", "git")
                self.check("isolation", isolated, "Use a dedicated branch and linked worktree", "git")
                self.attest("clean_scope", "implementer")
            self.attest("tests", "tester")
            try:
                self.versions(config)
            except ERRORS:
                self.check("version", None, "Check local revisions, manifest and copies", "git")
        if stage in ("pre-review", "pre-merge"):
            implementer = self.attest("implementation", "implementer")
            self.attest("criteria", "lead")
            enhanced = enhanced_at(path, r["base"])
            if enhanced:
                mode = self.proof.get("implementation", {}).get("ponytail_mode")
                self.check("ponytail_mode", mode == "full" if mode is not None else None,
                           "Confirm Ponytail Full in implementation evidence", "attestation")
                criteria = self.proof.get("criteria", {})
                extra = criteria.get("skills")
                if isinstance(extra, list) and all(isinstance(s, str) and s in CONDITIONAL_SKILLS for s in extra):
                    developer = DEVELOPER_SKILLS.union(extra)
                    if criteria.get("no_behavior_change") is not True:
                        developer.add("mattpocock-skills:tdd")
                    self.skills("implementation", developer)
                else:
                    self.check("implementation_skills", None, "List applicable skills in criteria", "attestation")
            if stage == "pre-merge":
                reviewer = self.attest("review", "reviewer")
                if enhanced:
                    self.skills("review", REVIEW_SKILLS)
                self.check("independent", reviewer.lower() != implementer.lower() if reviewer and implementer else None,
                           "Obtain a separate reviewer", "attestation")
                classic = ref["branchProtectionRule"] or {}
                self.approvals = max([classic.get("requiredApprovingReviewCount") or 0] + [
                    rule["parameters"]["requiredApprovingReviewCount"] for rule in nodes(ref["rules"])
                    if rule["type"] == "PULL_REQUEST" and rule["repositoryRuleset"]["enforcement"] == "ACTIVE"])
                self.merge_checks(pr, required, login)
        if stage == "post-merge":
            merged_name = self.manifest(config, r["merge"])
            v = version(path, r["merge"], merged_name)
            self.check("merged_version", v == version(path, r["head"], merged_name),
                       "Reconcile the reviewed and merged versions", "git")
            self.check("issue_state", issue["state"] == ("CLOSED" if close else "OPEN"),
                       "Reconcile issue state", "github")
            self.check("cleanup", "in-progress" not in labels, "Reconcile the claim", "github")
            if issue["parent"]:
                self.attest("roadmap", "lead")
            else:
                self.check("roadmap", None, "", "github", False)
            self.attest("reconciliation", "lead")
            if config.get("tag", True):
                suffix = r["merge"][:12]
                tag = v + "-" + suffix
                result = ew_github.api(f"repos/{project}/git/matching-refs/tags/{tag}")
                targets = [x["object"] for x in result if x["ref"] == "refs/tags/" + tag]
                correct = (len(targets) == 1 and targets[0]["type"] == "commit"
                           and targets[0]["sha"] == r["merge"] and not re.fullmatch("0[0-9]+", suffix))
                self.check("tag", correct,
                           "Verify the exact lightweight tag without moving it", "github")
            else:
                self.check("tag", None, "", "github", False)

    def manifest(self, config, revision):
        if "manifest" in config:
            return config["manifest"]
        candidates = {"ew", "Cargo.toml", "pyproject.toml", "package.json", "VERSION"}
        files = git(self.args.project, "ls-tree", "--name-only", revision).splitlines()
        name, = candidates.intersection(files)
        return name

    def versions(self, config):
        a, r = self.args, self.report
        name = self.manifest(config, r["head"])
        old, new = [version(a.project, r[k], name) for k in ("base", "head")]
        copies = config.get("copies", [])
        self.check("manifest", True, "", "git")
        self.check("copies", all(version(a.project, r["head"], p) == new for p in copies),
                   "Synchronize tracked versions", "git", bool(copies))
        self.attest("version_sources", "lead")
        x, y, z = map(int, old.split("."))
        choices = {"major": f"{x+1}.0.0", "minor": f"{x}.{y+1}.0", "patch": f"{x}.{y}.{z+1}", "none": old}
        if a.override:
            self.attest("override", "owner")
            expected = choices.get(a.override, a.override)
        else:
            self.attest("bump", "lead")
            expected = choices.get(self.proof.get("bump", {}).get("level"))
            if expected == old:
                expected = None
        self.check("semver", new == expected if expected else None,
                   "Recompute the agreed bump against the current base", "git+attestation")
        files = git(a.project, "ls-tree", "--name-only", r["head"]).splitlines()
        log = git(a.project, "show", r["head"] + ":CHANGELOG.md") if "CHANGELOG.md" in files else ""
        prior = git(a.project, "ls-tree", "--name-only", r["base"]).splitlines()
        before = git(a.project, "show", r["base"] + ":CHANGELOG.md") if "CHANGELOG.md" in prior else ""

        def entry(text):
            match = re.search(rf"(?ms)^## +\[?{re.escape(new)}\]?(?: +- [^\n]*)?\n(.*?)(?=^## |\Z)", text)
            return match[1].strip() if match else ""
        self.check("changelog", bool(entry(log)) and entry(log) != entry(before),
                   "Add a root changelog entry under the resulting version", "git")

    def merge_checks(self, pr, required, login):
        self.attest("merge_policy", "lead")
        self.check("feedback", all(t["isResolved"] is True for t in nodes(pr["reviewThreads"]))
                   and not any(v["state"] == "CHANGES_REQUESTED" for v in nodes(pr["latestOpinionatedReviews"])),
                   "Resolve outstanding threads", "github")
        self.check("mergeable", None if "UNKNOWN" in (pr["mergeable"], pr["mergeStateStatus"]) else
                   pr["mergeable"] == "MERGEABLE" and not pr["isDraft"] and pr["mergeStateStatus"] == "CLEAN",
                   "Resolve conflicts, drafts and merge blockers", "github")
        reviews = nodes(pr["latestOpinionatedReviews"])
        approved = [v for v in reviews if v["state"] == "APPROVED" and
                    v["author"]["__typename"] == "User" and
                    v["author"]["login"].lower() not in (login.lower(), pr["author"]["login"].lower())]
        needed = not self.args.solo or pr["reviewDecision"] is not None or self.approvals > 0
        fresh = len({v["author"]["login"].lower() for v in approved
                     if v["commit"]["oid"] == self.report["head"]}) >= max(1, self.approvals)
        verdict = pr["reviewDecision"]
        uncertain = (approved and not fresh) or (verdict == "APPROVED" and not approved)
        self.check("approval", None if uncertain else fresh and verdict == "APPROVED",
                   "Obtain fresh independent GitHub approval", "github", needed)
        if needed:
            self.attest("approval_base", "lead")
        commit, = pr["commits"]["nodes"]
        if commit["commit"]["oid"] != self.report["head"]:
            raise ValueError
        rollup = commit["commit"]["statusCheckRollup"]
        contexts = nodes(rollup["contexts"])
        states = {}
        for ctx in contexts:
            name = ctx.get("name") or ctx["context"]
            if name in states:
                raise ValueError
            states[name] = ctx["state"] if "state" in ctx else (
                ctx["conclusion"] if ctx["status"] == "COMPLETED" else None)
        bad = {"ERROR", "FAILURE", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED"}
        green = rollup["state"] == "SUCCESS" and all(states.get(k) == "SUCCESS" for k in required)
        self.check("ci", False if bad.intersection(states.values()) or rollup["state"] in bad
                   else True if green else None, "Refresh required checks on the exact head", "github")


def run(args, enhanced_at):
    gate = Verification(args)
    report = gate.report
    try:
        gate.observe(enhanced_at)
    except ERRORS:
        gate.check("inputs", None, "Check selection, policy, evidence format, local commits and GitHub access",
                   "git+github+attestation")
    outcomes = {v["result"] for v in gate.checks}
    result = "failed" if "failed" in outcomes else "unknown" if "unknown" in outcomes else "passed"
    report["result"] = result
    print(json.dumps(report, sort_keys=True))
    if gate.event:
        gate.event.update({k: report[k] for k in ("issue", "base", "head", "merge") if report.get(k)})
        ew_events.publish("verification_" + result, evidence=digest(report), **gate.event)
    return {"passed": 0, "failed": 1, "unknown": 2}[result]
