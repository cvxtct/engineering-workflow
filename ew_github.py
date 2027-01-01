"""GitHub protection checks shared by session launch and administrator setup."""

import json
from pathlib import Path
import re
import subprocess
import sys


def protections(repo, *, solo):
    """Count only enforced, non-bypassable protections on the default ref."""
    ref = repo["defaultBranchRef"]
    required = set()
    no_force = no_delete = False
    pr_rules = []
    classic = ref["branchProtectionRule"]
    if classic and classic["isAdminEnforced"] is True:
        no_force = classic["allowsForcePushes"] is False
        no_delete = classic["allowsDeletions"] is False
        if (classic["requiresApprovingReviews"] is True
                and classic["bypassPullRequestAllowances"]["totalCount"] == 0):
            pr_rules.append((classic["requiredApprovingReviewCount"], classic["dismissesStaleReviews"]))
        if classic["requiresStatusChecks"] is True and classic["requiresStrictStatusChecks"] is True:
            required.update(classic["requiredStatusCheckContexts"])

    rules = ref["rules"]
    if rules["pageInfo"]["hasNextPage"] is not False:
        raise ValueError("Incomplete ruleset results.")
    for rule in rules["nodes"]:
        source = rule["repositoryRuleset"]
        if source["enforcement"] != "ACTIVE" or source["bypassActors"]["totalCount"] != 0:
            continue
        kind, params = rule["type"], rule["parameters"]
        if kind == "PULL_REQUEST":
            pr_rules.append((params["requiredApprovingReviewCount"], params["dismissStaleReviewsOnPush"]))
        elif kind == "REQUIRED_STATUS_CHECKS" and params["strictRequiredStatusChecksPolicy"] is True:
            required.update(check["context"] for check in params["requiredStatusChecks"])
        elif kind == "NON_FAST_FORWARD":
            no_force = True
        elif kind == "DELETION":
            no_delete = True
    missing = []
    if any(type(count) is not int or count < 0 for count, _ in pr_rules):
        raise ValueError("Invalid required approval count.")
    if not pr_rules:
        missing.append("require pull requests")
    elif not solo and not any(count >= 1 and stale is True for count, stale in pr_rules):
        missing.append("require PR approval and dismiss stale reviews")
    elif solo and any(count for count, _ in pr_rules):
        print(f"{repo['nameWithOwner']} ({ref['name']}) still requires another review. "
              "Solo mode preserves existing rules.", file=sys.stderr)
    if not required or not all(isinstance(name, str) and name.strip() for name in required):
        missing.append("require named checks on an up-to-date branch")
    if not no_force or not no_delete:
        missing.append("prohibit force pushes and deletion")
    return required, missing


def origin(path):
    urls = []
    for mode in ([], ["--push"]):
        result = subprocess.run(["git", "-C", path, "remote", "get-url", "--all", *mode, "origin"],
                                capture_output=True, text=True)
        urls.append(result.stdout.rstrip("\n"))
        if result.returncode:
            raise ValueError("Cannot verify origin.")
    match = re.fullmatch(r"https://github\.com/([\w-]+)/([\w.-]+?)(?:\.git)?", urls[0], re.ASCII)
    if not match or urls[0] != urls[1]:
        raise ValueError("Expected one matching HTTPS GitHub fetch and push URL for origin.")
    return "/".join(match.groups())


def check_project(path, *, solo):
    """Verify the effective GitHub policy and gh identity without writing."""
    repo, login = repository(origin(path))
    ref = repo["defaultBranchRef"]
    checks, missing = protections(repo, solo=solo)
    if missing:
        raise ValueError("Protection incomplete (include admins, no bypass): " + ", ".join(missing))
    review = "PR required, you merge" if solo else "fresh approval required"
    print(f"{repo['nameWithOwner']} ({ref['name']}): {review}, strict CI [{', '.join(sorted(checks))}]",
          file=sys.stderr)
    role = repo["viewerPermission"]
    if role != "WRITE" and not (solo and role == "ADMIN"):
        raise ValueError(f"{login} has {role} access. Use WRITE or explicitly allow ADMIN with --solo.")
    print(f"Agent account: {login} ({role})", file=sys.stderr)


def api(*args, payload=None):
    """Call only github.com. Never retry a write with an uncertain result."""
    command = ["gh", "api", "--hostname", "github.com", *args]
    if payload is not None:
        command.extend(["--method", "POST", "--input", "-"])
    result = subprocess.run(command, input=json.dumps(payload) if payload is not None else None,
                            capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError("GitHub request failed. Check gh access and live rules before retrying.")
    return json.loads(result.stdout)


def repository(slug):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", slug, re.ASCII) or slug.split("/")[1] in (".", ".."):
        raise ValueError("Use a GitHub OWNER/REPO name.")
    owner, name = slug.split("/")
    query = Path(__file__).resolve().parent / "skills/ew-session/protection.graphql"
    payload = api("graphql", "-f", f"owner={owner}", "-f", f"name={name}", "-F", f"query=@{query}")
    if payload.get("errors"):
        raise ValueError("GitHub returned incomplete protection data.")
    data = payload["data"]
    repo, login = data["repository"], data["viewer"]["login"]
    if not login or repo["nameWithOwner"].lower() != slug.lower():
        raise ValueError("GitHub identity or repository mismatch.")
    if not repo["defaultBranchRef"]["name"]:
        raise ValueError("Missing default branch.")
    return repo, login


def protect(args):
    """Preview or add a ruleset. Never edit or remove existing rules."""
    repo, login = repository(args.repo)
    ref = repo["defaultBranchRef"]
    branch = ref["name"]
    print(f"{args.repo} ({branch}) as {login}")
    required, missing = protections(repo, solo=args.solo)
    checks = sorted(set(args.require))
    if not missing and required.issuperset(checks):
        print("Protection already meets the requested policy. Required checks: " + ", ".join(sorted(required)))
        return
    if missing:
        print("Missing protection: " + ", ".join(missing))
    if not checks:
        raise ValueError("Specify the exact GitHub Actions job names with --require.")
    if args.apply and repo["viewerPermission"] != "ADMIN":
        raise ValueError("Only a repository admin may apply protections.")
    base = f"repos/{args.repo}"
    sha = ref["target"]["oid"]
    if args.pr:
        pr = api(f"{base}/pulls/{args.pr}")
        if pr["base"]["ref"] != branch or pr["head"]["repo"]["full_name"].lower() != args.repo.lower():
            raise ValueError("Use a same-repository PR targeting the default branch.")
        sha = pr["head"]["sha"]
    runs = api(f"{base}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    passed = {run["name"] for run in runs if run["app"]["id"] == 15368 and run["conclusion"] == "success"}
    if not passed.issuperset(checks):
        raise ValueError("Missing successful GitHub Actions checks: " + ", ".join(sorted(set(checks) - passed)))
    policy = {
        "name": f"engineering-workflow ({branch})", "target": "branch",
        "enforcement": "active", "bypass_actors": [],
        "conditions": {"ref_name": {"include": [f"refs/heads/{branch}"], "exclude": []}},
        "rules": [
            {"type": "deletion"}, {"type": "non_fast_forward"},
            {"type": "pull_request", "parameters": {
                "required_approving_review_count": 0 if args.solo else 1, "dismiss_stale_reviews_on_push": True,
                "require_last_push_approval": False, "require_code_owner_review": False,
                "required_review_thread_resolution": False,
            }},
            {"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": True,
                "required_status_checks": [{"context": name, "integration_id": 15368} for name in checks],
            }},
        ],
    }
    if args.solo:
        print("This rule requires a PR with no minimum approvals. Existing rules still apply.")
    else:
        print("PR authors cannot approve their own changes. Use --solo for a single account.")
    print("Each required job must run on every PR.")
    if not args.apply:
        print(json.dumps(policy, indent=2))
        print("Preview only. Use --apply to create this additional ruleset.")
        return
    print("Creating ruleset. If interrupted, inspect GitHub before retrying.", flush=True)
    created = api(f"{base}/rulesets", payload=policy)
    print(f"Created ruleset {created['id']}. Checking effective protection.", flush=True)
    refreshed, _ = repository(args.repo)
    current = refreshed["defaultBranchRef"]
    required, missing = protections(refreshed, solo=args.solo)
    if current["name"] != branch or missing or not required.issuperset(checks):
        raise ValueError("Could not verify the new ruleset. Inspect GitHub before retrying.")
    print("Verified default branch protection.")
