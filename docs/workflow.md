# Running a task

Start with observable behavior. Keep the existing tracker and project commands.
Use `ew init` to install instructions or [start a session](orchestration.md)
to coordinate issue work across selected projects.

## Example: prevent duplicate imports

An importer commits a row, then the client times out. Repeating the request must
return the original result without writing another row. Two different requests
with the same key must produce a conflict. Schema redesign is out of scope.

1. Write a failing test that commits the row and loses the response. Inspect
   persisted state as well as the response. Add a conflicting payload case.
2. Implement the smallest correction. Run the focused tests and the project's
   baseline. A fake storage adapter alone cannot establish database atomicity.
3. Exercise concurrent duplicates against a disposable database when available.
   If unavailable, state that concurrency remains unverified.
4. Link evidence to each criterion. Record how a rollback affects already
   stored keys. Keep a regression test for the original failure.

## Decide how much preparation is needed

Clear criteria and settled design allow direct implementation. For a few
consequential choices, propose answers in one round. For costly design
decisions, compare options and capture the outcome in an [ADR](../templates/adr.md).
Use [shared vocabulary](../templates/GLOSSARY.md) for ambiguous terms.

## Choose staffing independently

Solo is the default. Seek explicit permission for additional agents when
independent analysis or parallel work justifies the cost. Agree on ownership
before edits. One writer owns each file. Serialize changes to shared files.

| Role | Responsibility |
| --- | --- |
| Lead | Resolve scope, integrate, inspect the final diff and report evidence |
| Test engineer | Derive scenarios from requirements and demonstrate the failure |
| Implementer | Investigate while tests are prepared, then implement and refactor |
| Reviewer | Stay read-only, inspect the complete change and recheck fixes |

Use only the roles needed. Starting `ew session` explicitly requests project
workers and an independent reviewer. For solo work describe self-review accurately.
The `--solo` session flag selects a shared GitHub account. The independent
reviewer still participates.

## Select checks by risk

| Change | Additional evidence |
| --- | --- |
| Persistence | Restart, interrupted write, duplicate request and restore |
| API | Compatibility, malformed input, auth boundaries and timeouts |
| Frontend | Real browser, narrow viewport, offline and reconnect |
| Infrastructure | Target environment, plan, replacements and recovery |
| Performance | Same workload, hardware and duration before and after |
| Research | Freeze an [experiment plan](../templates/experiment.md) before evaluation |

After three unsuccessful corrections for one symptom, summarize what each
attempt ruled out. Try another approach only with a testable reason. When
blocked, capture a [handoff](../templates/handoff.md). Reconcile interrupted
external actions before retrying them.

## Improve the process

For five comparable changes, optionally add a line to the [PR evidence](../templates/pull-request.md).
Example: “Solo, one resumption, two failed corrections, browser check pending.”
Exclude intentional failing tests from correction counts. Use actual measured
time or token usage only. After five changes, identify repeated failures and
try one improvement. Prefer a regression test or automated check. Record
domain decisions locally. Avoid storing secrets, prompts or raw session logs.
