# Running a development session

Choose the repositories you want to work on today. One interactive Codex
thread coordinates developers, an independent reviewer and your merge decisions.
You can watch individual threads or ask the lead for a summary at any time.

## First run

Use a trusted workflow checkout, Python 3.10+, Git, a signed-in Codex CLI
with [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=cli)
and GitHub CLI. First [configure branch protection](protection.md) as the
owner. The examples below use `--solo` to share your GitHub login and keep
merging manual. Omit it for an isolated Write account with a separate
human approver. Each checkout needs one matching
HTTPS fetch and push URL on github.com for `origin`. Check the project's tests and dependencies
are available in a fresh worktree. Installing the managed block is optional.

[Put ew on your PATH](../README.md#install-once) or use the full path to
the executable. With projects checked out under `~/Dev`, try a preview.

```sh
ew session --solo storefront api --minutes 180 --dry-run
```

Check the directory list, time budget and policies. A preview prints the
shell-quoted command and exits without launching Codex or contacting GitHub.
Run the live read-only check next. A failure in any selected repository
blocks the entire launch. The printed preview is for inspection only.

```sh
ew session --solo storefront api --check
```

Starting a session authorizes **implementation, commits, branch pushes,
opening PRs, issue updates and post-merge PR tags**. Each live launch repeats the check.

```sh
ew session --solo storefront api --minutes 180
```

The terminal stays interactive. The lead checks the live queue, reports its
plan and starts eligible work. If Codex asks for trust or permissions, verify
the checkout and operation. Never grant a broader sandbox to fix a missing
project. Restart with the intended selection.

## Choose a different set each day

Run one of these examples. Project names are examples only.

```sh
ew session --solo                            # enter numbers such as 1 3 at the prompt
ew session --solo ui                         # one project
ew session --solo storefront api catalog     # three projects
ew session --solo --root ~/Labs api 'web ui'  # select siblings under another parent
ew session --solo storefront api --workers 2 --max-open-prs 1
ew session --help
```

The default parent is the directory containing the workflow checkout, even
when you launch through a symlink from elsewhere. Use direct Git checkout
names under one parent. Paths, symlinked projects and duplicates are rejected.
Two linked worktrees of the same repository count as duplicates.
The picker lists folders with a Git marker and validates your selection.
Names containing `=` are reserved for merge policies. Blank input cancels.

| Setting | Default | Effect |
| --- | --- | --- |
| `--solo` | Off | Share one GitHub account, allow zero approvals and require manual merging |
| `--minutes 90` | No deadline | Budget time for work and a final handoff |
| `--workers 2` | 3 | Limit concurrent developers, one writer per repository |
| `--max-open-prs 1` | 2 | Limit outstanding work per repository, including drafts and reserved slots |
| `--review supervised` | manual | Set the policy for all projects unless overridden by `name=policy` |
| `--dry-run` | Off | Preview the Codex command offline |
| `--check` | Off | Verify GitHub protection and agent access without starting agents |

All numeric options take positive integers. Codex capacity can further limit
parallel work. The lead rotates projects through available slots. One shared
reviewer works on one PR at a time.

## Work through a queue in batches

With five independent issues and two free PR slots, the lead works through
**2, then 2, then 1**. Merge the first pair on GitHub as each PR clears
review and CI. The lead verifies each merge, then picks the next batch from
the updated queue once both have merged. Other repositories run independently.
A batch can be smaller if a slot is occupied or the next issue depends on
the current change.

Keep the session open. While more work depends on a manual merge, the lead
checks GitHub during other work or every one to five minutes when idle.
You can report a merge to prompt an immediate check. Waiting counts toward
`--minutes`. With no deadline, ask the lead to wrap up to stop waiting.

## Follow one issue through the queue

1. **Select.** The lead checks existing branches, worktrees, PRs, CI, comments
   and blockers. Existing fixes come first. New issues must be open, specified,
   unblocked and labelled `ready-for-agent`. Active roadmap order takes priority.
2. **Implement.** A developer follows the repository's instructions on a
   dedicated branch in a linked worktree. They create or update `CHANGELOG.md`
   for every PR, test, inspect the diff, commit,
   push and open a PR with evidence, risks and a link to the issue.
3. **Continue.** While that PR waits, the developer may pick another independent
   issue in the same batch. Starting with one existing PR leaves one slot. Two open
   PRs, even drafts by other authors, pause new work in that project. Fixes
   to session PRs can still proceed. A blocked project leaves others running.
4. **Review.** A separate read-only agent checks the original criteria,
   complete diff, callers and tests using the [review checklist](../skills/ew-review/SKILL.md).
   Findings go back to the author. The lead checks the final revision and CI,
   then shows you the PR link, reviewed commit, evidence and residual risks.
   Agent review does not satisfy a required GitHub human approval.
5. **Finish.** After verifying the merge, the lead checks the actual outcome,
   links evidence, closes completed issues where authorized and updates linked
   roadmaps. Unmet criteria keep the issue open.

### Versions and tags

The developer applies one version bump in each PR and explains it in the PR
body. Breaking changes take MAJOR, compatible features and deprecations take
MINOR, and fixes or maintenance (including docs and tests) take PATCH.
The highest applicable level wins. Follow project conventions for 0.x.
You can specify a level, an exact version or no bump in chat. Skipping a
bump still requires the changelog entry and tag.

If two fixes start from `0.1.0`, the first to merge takes `0.1.1`. The
second must update to `0.1.2`, keep both changelog entries and pass fresh
checks and review before merge.

The lead creates a lightweight Git tag on GitHub for every merged
session PR. For example, `0.1.0-a8a5d919cc38` uses the project's version at
the merged revision and the first 12 characters of the resulting commit SHA,
even if another PR has since merged. This matches the image tag convention.
[SemVer](https://semver.org/) treats the suffix as a prerelease identifier.
If the version source is unclear, tagging waits for review. Matching tags need no
action. Conflicts, permission failures and possible release or deployment
triggers go into the handoff for review. Resume the session to reconcile
merges made after exit.

## GitHub issue lifecycle

The [core instructions](../templates/core.md#github-issue-lifecycle) apply both
to installed projects and to the session lead. Provision `in-progress` once
per repository. Keep the triage label so releasing a claim restores eligibility.
The lead verifies the claim before dispatch. Concurrent sessions can still
race to add a label. Recheck ownership and active PRs before resuming.

For example, after claiming issue 42, open the full fix against the default
branch with `Closes #42` in the description. Check the actual link with
`gh pr view 57 --json baseRefName,closingIssuesReferences`. Confirm the
repository and issue, and check for unintended closures. Use `Refs #42`
when more work or a separate closure decision remains. A plain mention
does not supply a closing link to the queue.

| Live evidence, in priority order | Open queue |
| --- | --- |
| Missing linked PR details or disagreeing PRs | Unknown |
| Claim only, draft, failed checks or changes requested | In progress |
| Outstanding GitHub review request or required review | Awaiting review |
| Non-draft, successful checks, clean merge state and no outstanding reviews or changes | Ready to merge |
| Remaining inconclusive checks or merge state | Unknown |

A local agent review does not create a GitHub review request. A PR can skip
Awaiting review when no GitHub review is requested or required. Check the
session's independent review and merge policy separately.

Before handoff, post any required explanation and check that all acceptance
criteria are covered. With auto-close enabled, merging the linked PR closes
the issue even after the session exits. The next open-issue refresh drops it.
On resume verify the merge and closure, clean up the claim and update the
roadmap. If auto-close was disabled or the link was deferred, verify and
close eligible work explicitly. A closed, unmerged PR leaves the issue open.
Record any pending cleanup in the handoff. No background worker runs after exit.

## Keep the final decision

Every session requires independent agent review and green CI. **With
`--solo`, only you merge.** Inspect the final diff and checks on GitHub.
When the branch requires zero approvals, use the merge button directly.
If another reviewer is still required, the launcher warns you. The flag
leaves those rules intact. It rejects `supervised` and `autonomous`, including
per-project overrides. Agents using your login have the same GitHub
permissions as you, so manual merging relies on them following instructions.

Without `--solo`, all three policies require a fresh human GitHub approval.
The reviewer agent reports findings and never submits a GitHub approval.
Your chat authorization is separate from GitHub review. High-impact business logic, migrations,
infrastructure, authentication and security-sensitive changes always go to
you for manual merge under the session instructions.

Keep project-specific prohibitions, verification requirements and additional
manual merge rules in `AGENTS.md` outside the managed block. The lead passes
them to developers and reviewers and checks compliance before handoff or
merge. Commit these rules so fresh checkouts and future sessions see them.

| Policy | Who merges? |
| --- | --- |
| `manual` | You merge on GitHub. The lead checks for merges while more work awaits them. |
| `supervised` | You review and authorize the specific PR and revision. The lead rechecks it and merges. |
| `autonomous` | The lead may merge eligible session PRs after human GitHub approval without a second chat prompt. |

For example, `ew session storefront=supervised api` makes Storefront supervised
and reserves API merges for you. Manual still permits pushes and PR creation.
A new head or changed base requires fresh review and any required approval.
Repository protections still apply. Deployments and live transactions are outside
the session.

## Inspect, steer and wrap up

Type `/subagents` in the running Codex CLI to inspect or switch threads.
Send instructions to the lead in the main thread. For example:

- “Show each issue, branch, PR, CI status and next action.”
- “Pause API and finish the active Storefront issue.”
- “Hold PR #42 for my final review. Explain the rollback risk.”
- “Send PR #42 back to its author for a regression test.”
- “I merged PR #42. Verify the outcome and reconcile issue closure.”
- “Wrap up now. Start no new issues and save handoffs.”

The lead hands off the final PRs when no further work can proceed after
those merges. It also yields for unresolved blockers or explicit holds.
No background scheduler runs after exit. Keep your laptop awake and ask
for a handoff before closing it. After an interruption start the same selection
again. The lead reconciles local notes, branches, GitHub and CI before retrying.
Check any missing handoff manually after an abrupt shutdown.

## What runs locally

The [launcher](../ew) starts interactive `codex -C` in the workflow checkout
with `--sandbox workspace-write` and an [additional writable directory](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
for each selected sibling. It sends a prompt naming the [session skill](../skills/ew-session/SKILL.md)
and the resolved settings. The checkout exposes `$ew-session` through
`.agents/skills/ew-session`. Mentioning the skill alone inside Codex does
not add writable directories. Prefer the launcher for project selection.

The workflow checkout holds ignored `.ew-worktrees/<project>/<issue>` and
`.ew-handoffs/<project>/<issue>.md` paths. Check `git worktree list` in the
selected repo before removing any completed worktree. Preserve unfinished
changes and keep notes free of secrets.

**Enforcement has several layers.** GitHub enforces configured branch rules.
The launcher checks the effective rules and signed-in role before startup.
It sets a process-local GitHub credential helper for Git and drops inherited
SSH agent and askpass variables. It cannot isolate accounts, control other
connected apps or prevent a process from changing its own environment.
Agent instructions govern time limits, manual merging and scope within
the writable roots. See [what remains under your control](protection.md).

## Printable guides

| A2 poster | Print | Preview |
| --- | --- | --- |
| Session orchestration | [PDF](../output/pdf/engineering-workflow-orchestration.pdf) | [PNG](../output/pdf/engineering-workflow-orchestration.png) |
| Pull request review | [PDF](../output/pdf/engineering-workflow-review.pdf) | [PNG](../output/pdf/engineering-workflow-review.png) |
