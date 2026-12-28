## Engineering workflow

Respect project-specific instructions outside this block. Start by checking
the working tree and relevant decisions. Preserve unrelated edits. For issue
work, read the current request, comments, parent and live blockers. Use closed
roadmaps as history. Ask about consequential ambiguity in one round.

- State the observable outcome, constraints and how to verify it. Use the
  smallest change that satisfies the request. Default to solo execution.
  Delegate only with explicit permission and distinct ownership. Independent
  tests and review should start from the original requirements.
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
