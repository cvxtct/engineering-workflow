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
