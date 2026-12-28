# Protecting a project's default branch

Use `ew protect` from your own account to inspect or set up a GitHub.com
repository. `ew init`, `doctor` and `upgrade` never contact GitHub.

## Before enabling protection

A PR author cannot approve their own PR. With zero required approvals you
can inspect and merge your own PR after CI passes. Choose the same account
mode on every invocation of `ew protect` and `ew session`.

| Account mode | New ruleset | Session |
| --- | --- | --- |
| `--solo` | PR required, zero approvals | Shared Write or Admin account. You review and merge. |
| Default | PR required, at least one approval, dismiss stale approvals | Isolated Write account. A different person approves. |

Both require named CI checks on an up-to-date branch and block force pushes
and branch deletion. The new ruleset has no bypass actors. An admin
can still change the rules. See [GitHub's ruleset guide](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)
and [approval restrictions](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews).

## Inspect, preview and apply

Install and authenticate GitHub CLI. Replace the repository, PR number and
job names below. The target is always the named repository's default branch,
regardless of your working directory.

```sh
ew protect OWNER/REPO --solo
ew protect OWNER/REPO --solo --pr 42 --require 'Unit tests' --require 'Build'
ew protect OWNER/REPO --solo --pr 42 --require 'Unit tests' --require 'Build' --apply
ew protect OWNER/REPO --solo
```

1. **Inspect.** The first command checks effective classic protection and
   active rulesets. It reports unmet requirements and exits with status 2
   when a policy is missing and no jobs were supplied.
2. **Preview.** Pick the exact job names from GitHub Actions. Only select
   jobs that run on every PR. Conditional jobs can leave merges waiting
   indefinitely. The command checks for successful runs on the specified
   same-repository PR head, or on the default branch tip if you omit `--pr`.
   It checks up to 100 runs, then prints the proposed GitHub ruleset.
3. **Apply.** Only `--apply` with an admin login creates an additional
   ruleset. It leaves existing rules in place, including stronger protections.
   A compliant branch with the requested checks needs no write. GitHub must
   support rulesets for the repository. The command reads back the effective
   policy and reports a failure if it cannot verify it.
4. **Recover.** If the write is interrupted, inspect Settings → Rules →
   Rulesets and run the inspection again before retrying. To correct a typo
   or remove a job, edit the specific ruleset on GitHub. Adding another
   ruleset cannot loosen an existing requirement.

**Already require one approval?** Solo mode warns and preserves it. To
merge your own PRs, inspect the rules that target the default branch on
GitHub. Set the required approval count to zero in each applicable rule
while keeping the PR requirement enabled. Recheck with
`ew protect OWNER/REPO --solo`. Omitting `--solo` when applying a new ruleset
can add an approval requirement again.

## Check the agent account

For one account run `ew session --solo project-a project-b --check`. The
launcher accepts `ADMIN` or `WRITE` and rejects agent merge policies.

For the default mode, use a separate OS account or isolated environment.
Sign in to GitHub CLI with Write access only. Keep personal tokens, SSH keys,
production credentials and owner-authorized connectors out of that environment.
Use trusted workflow code and HTTPS GitHub origins. From that environment run

```sh
gh auth status
ew session project-a project-b --check
```

The default mode requires GitHub to report `WRITE`. In either mode, classic
rules must include administrators.
Only rulesets with no bypass actors count. Missing or unreadable rules,
partial results or a mismatched push URL stop the launch.
A fine-grained token owned by an administrator can still report an admin role.
Do not grant extra privileges to silence a failed check.

## What this cannot guarantee

Passing checks and review cannot guarantee correctness. GitHub cannot
distinguish a human from software using that person's credentials. Agents
using your admin account have its permissions, including the ability to
change rules and merge eligible PRs. Manual merging is an instruction to
the agent. To enforce exclusive merge authority, use separate server-side
restrictions where supported.
For projects with external effects, independently verify rollback and data
recovery before merging. See the [PR template](../templates/pull-request.md).
