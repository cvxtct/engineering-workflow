# Local lifecycle stream

[Producer schema](../contracts/event.json) and [two UTC days of synthetic records and expected replay](../examples/events/)
are independent of CLI releases. Versions 1.0 and 1.1 use a closed producer allowlist.
Version 1.1 adds optional `codex_session_id`. The CLI uses the emitting
command’s canonical lowercase UUID from `CODEX_THREAD_ID`, matching the
Codex rollout's `session_meta.payload.id`. A parent and its workers can
share a session group, so never fall back to CODEX_SESSION_ID, paths or
timestamps. An absent or invalid thread ID leaves events unlinked (1.0).
Explicit 1.0 records remain unlinked. Direct producers may supply an
explicit thread UUID when known with schema 1.1. Only
associate the emitting thread, not another agent named in the payload.
Keep the original EW session_id and decision key across restarts. A
resolution can originate from a different thread. Treat the optional
identifier as private local metadata.
Within major 1 readers ignore additive optional fields and skip unfamiliar
events with a diagnostic. Incompatible meanings or requirements need a new
major. Quarantine unsupported, malformed or conflicting evidence as unknown.

```sh
ew event emit task_created '{"project":"demo/app","producer":"lead","session_id":"s1","task_id":"t1","attempt_id":"a1","mode":"interactive","task_type":"feature","complexity":"medium","risk":"low"}'
```

Explicit emit opts in. Session launches enable EW_EVENTS=1 and assign
EW_SESSION_ID. Set EW_EVENTS=0 to suppress all publishing. Outside sessions
set 1 for automatic verification observations. Exit 0 means written or
disabled, 1 warns of storage failure, 2 rejects invalid metadata. Keep the
original question or status visible and continue authorized work on errors.
These are notifications only. Never infer permission, approval or delivery.

Use a dedicated absolute EW_EVENT_DIR outside any checkout (default
`~/.local/state/engineering-workflow/events`). The launcher adds that private
directory to sandbox write access. POSIX writers use owner-only 0700 directory,
0600 regular files, exclusive flock, append one compact UTF-8 JSON object
plus LF to YYYY-MM-DD.jsonl by record UTC timestamp. Never overwrite or
auto-delete. Direct producers validate against the schema, use the same lock
and terminate a torn tail before appending. Use opaque IDs only. Never encode
prompts, transcripts, source, diffs, answers, credentials, environment or
raw tool results in fields. Summaries are fixed categories. Use SHA-256
digests for policy and evidence references to separately retained proof.

Read UTC days in order, then byte offsets. Buffer incomplete tails, skip bad
lines and deduplicate by globally unique event_id (UUID hex by default).
For exact retries reuse the entire record including timestamp and ID.
Conflicting duplicates or ambiguous cross-writer order require reconciliation.
A missing transition proves nothing. Stable project (owner/repo) and task_id
survive worktree or session changes. Allocate a new attempt_id after rejection
or terminal failure, retain prior attempts. Resume a checkpoint in the same
attempt. Use distinct assignment_id per delegation, agent_id per worker and
session_id per originating run. Several assignments can overlap. Omitted
values mean unknown. Record configured effort only when known, observed
duration_ms and failure_reason separately. Apply assignment_revised as a
new snapshot without changing the original estimates.

## Reporting and replay

The schema lists precise names and conditional fields. The lead creates and
starts tasks, alternates blocked and resumed, then completes, fails or cancels.
Lead assigns, workers start, optionally revise and complete, fail or interrupt.
Workers start implementation then complete or fail. Lead requests review,
independent reviewer starts, approves or requests changes and completes.
That verdict cannot stand in for GitHub approval. Lead requests rework,
worker starts and completes it before fresh review. Checkpoint before
interruption when possible and resume only after reconciling live state.
Tools confirm PR open, updates and readiness, then merge or unmerged close.
Each verification starts then passes, fails or remains unknown.

Declare required criteria up front. Count delivery only with matching
implementation, required independent judgment, fresh passing gates on the
same head/base and policy, confirmed merge and post-merge reconciliation,
plus owner_accepted with independently checked evidence if required.
A push invalidates old judgments. For research without a PR require explicit
owner_accepted tied to the artifact digest and verify the agreed criteria
against the owner's acceptance record. Task completion, a turn ending and
events alone never prove success. Fixtures model already checked evidence
for one PR policy and deliberately include gaps, stale proof and bad records.

## Human decisions

Ask in the originating session. Use one of the short question categories
in the schema. Never include a transcript or reply. For example, with
EW_SESSION_ID saved from launch, keep the same arguments across restarts.

```sh
set -- --project demo/app --session-id "$EW_SESSION_ID" --decision-id d1 --task-id t1 --attempt-id a1 --issue 7 --pr 42
ew decision request "$@" --summary 'Open follow-up PR?'
ew decision resolve "$@"
# Alternatively withdraw an unanswered request
ew decision cancel "$@"
```

Project, original session and decision ID are required. Include assignment ID
with --assignment-id where relevant. Standalone questions use the decision ID
as task and attempt defaults. Automated leads add --mode automated on all
calls or emit equivalent records directly. Generate a unique decision ID once
and checkpoint it before asking. Key by project, originating session, task,
attempt and decision ID. Keep assignment and issue/PR references consistent.
Ignore unknown terminals, flag conflicting metadata, keep the first matching
terminal forever and flag contradictory outcomes. Never reopen on retries.
Persist seen keys and offsets. Replay through EOF before notifying on cold
start, then notify once per new pending key. Neither a turn ending, unrelated
work nor dismissing an alert settles anything. Answers and authorization must
come through the original session or separately authorized controller.
