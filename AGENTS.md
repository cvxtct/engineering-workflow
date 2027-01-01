<!-- engineering-workflow: v0.6.0 profiles=python sha256=d5771bb7e097bf5427e491145fc4a612fa8b94e43814d71766b6b216744eec6e -->
## Engineering workflow

Respect project-specific instructions outside this block. Start by checking
the working tree and relevant decisions. Preserve unrelated edits. For issue
work, read the current request, comments, parent and live blockers. Use closed
roadmaps as history. Read the project glossary and relevant architecture
decisions when present. Verify plans and generated indexes against source
and tests. Reuse earlier decisions and resolve routine choices independently.
For consequential ambiguity, recommend answers in one round. For costly
design choices, compare alternatives and agree on boundaries before coding.

- State the observable outcome, constraints and how to verify it. Use the
  smallest change that satisfies the request. Default to solo execution.
  Delegate only with explicit permission and distinct ownership. Independent
  tests and review should start from the original requirements.
- Prefer existing code and standard libraries. Check callers and preserve
  precision and data integrity. Edit source templates and regenerate outputs.
  Keep function documentation and concrete examples current.
- Use synthetic fixtures and isolated temporary state for routine checks.
  Keep credentials and private data out of logs, fixtures and public reports.
  Verify user-facing changes in the affected interface, including empty states.
- For a behavior change, demonstrate a failure through a public interface
  where feasible. Implement one behavior at a time, then refactor. Use the
  project's documented baseline and checks for affected failure modes.
- After three failed corrections for one symptom, revisit the diagnosis.
  Continue with new evidence or describe the blocker. Keep assertions intact.
  Check external state before repeating an interrupted action.
- Review the full diff against acceptance criteria. Report evidence, checks
  skipped and residual risk. Record recurring mistakes as regression tests
  or automated checks when possible.
- For interrupted work, record branch, commit, uncommitted changes, decisions,
  evidence and next step. On resume reconcile this with the actual checkout,
  issue and CI. Keep handoffs local unless authorized to publish.

### Every pull request

- Choose one SemVer bump per PR against the latest target branch version.
  Honor explicit user instructions in chat (including a specific version,
  bump level or no bump). Otherwise use the highest applicable change:
  MAJOR for breaking public changes, MINOR for compatible features or
  deprecations, PATCH for fixes, docs, tests and other maintenance. Reset
  lower components to zero. Follow documented project rules for 0.x.
- Update the canonical version used by the build and any tracked copies
  or lockfiles in the PR. Hold if the version source is unclear. Include
  a concise entry in the root `CHANGELOG.md` for every PR. Follow its format
  or start with `# Changelog` and a heading for the resulting version.
  Explain the old and new versions and rationale in the PR.
- Before merge or handoff, recheck the final diff against the current base.
  If it changed, recompute the bump, preserve other changelog entries and
  rerun checks and review. Flag conflicts with explicit overrides.
- After a verified merge, the lead (or solo implementer) creates the remote
  Git tag `<version>-<sha12>` at the PR's GitHub merge commit when authorized.
  Read the project’s MAJOR.MINOR.PATCH version at that commit using the
  image build's version source or the canonical project manifest. Append a
  hyphen and the first 12 lowercase hex characters of that commit SHA.
  Require valid SemVer. If the version is missing, ambiguous or invalid,
  report a blocker instead of guessing or bumping it.
  Never tag an open or unmerged PR, the branch tip or an assumed latest commit.
  Verify the remote tag target. Accept an existing match, never move or
  delete a tag. Report conflicts, missing authorization or failed verification
  in the handoff. Respect project release rules and flag any tag-triggered
  deployment or publication for explicit approval before tagging.

### GitHub issue lifecycle

For authorized GitHub issue work only. Respect local closure and merge rules.
The lead (or solo implementer) verifies each change on GitHub. Report failed
writes or missing access and reconcile before retrying.

1. Before starting, recheck the open issue, blockers, owner and existing PRs.
   Skip work already claimed unless resuming it. Add and verify `in-progress`
   without replacing triage or other labels. Stop if the claim cannot be
   verified. Keep the label through review.
2. For a PR that fully resolves an authorized issue on the default branch,
   record completion evidence and any required closure comment before merge.
   Put `Closes #123` (actual issue number) in the PR body and verify GitHub's
   closing link. Use `Refs #123` for partial work, roadmaps, other bases or
   deferred closure. Recheck before handoff or merge. Remove unintended
   closing links if scope changes.
3. Recheck the linked PR after pushes, reviews and CI. **In progress** covers
   no PR, drafts, failed checks and requested changes. **Awaiting review**
   requires an outstanding or required review on a non-draft without failures
   or requested changes. **Ready to merge** requires a non-draft, green checks,
   GitHub `CLEAN` and no pending reviews or changes. Report inconclusive or
   conflicting data as **Unknown**. Queue status never authorizes a merge.
4. After merge (including manual) or on resume, verify the outcome and issue
   state. Explain and close a still-open issue only after a verified merge
   when complete and authorized. Report premature closure. Update linked
   roadmaps for completed work and remove our `in-progress`
   label when finished or explicitly released with no other active work.
   Abandoned work stays open. Closed issues leave the open queue.

### Python

Use the repository's interpreter, environment and dependency lock. Run focused
tests, then the documented suite, lint and type checks. Verify error paths
and resource cleanup. For async code test cancellation and timeouts.
<!-- /engineering-workflow -->
