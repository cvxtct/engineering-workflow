# Verify a delivery stage

Run from the workflow checkout. Use a project root with matching HTTPS GitHub
fetch and push origins, authenticated gh and locally available Git objects.

```sh
./ew verify --stage pre-dispatch --project ../app --issue 8 --json
./ew verify --stage pre-pr --project /path/to/linked/worktree --issue 8 --json
./ew verify --stage pre-merge --project ../app --issue 8 --pr 42 --json
./ew verify --stage pre-merge --project ../app --issue 8 --pr 42 --json --evidence /private/path/review.json
```

Project defaults to the current directory. For PR stages the only same-project
closing issue can be inferred for inspection. Pass the intended issue explicitly
to check it against the assignment. Supply --solo only for a solo launch.
Each call reads live state independently, without fetching objects, running
project commands or changing GitHub. All applicable checks are mandatory.
[Output schema](../contracts/verification.json) 1.0 evolves separately from
events and CLI versions. Ignore optional additions within a major version.
Block on unfamiliar required checks with unknown semantics, unsupported major
versions or malformed output. Exit 0 means passed, 1 means a known failure,
2 means unknown evidence or invalid usage. Failure takes precedence over
unknown. Both block action. Diagnostics go to stderr. A pass never grants
permission to act. Re-run immediately before action and use pinned revisions.

## Evidence and trust

1. Run the desired stage. Save the [report](../examples/verification/report.json)
   privately. Its binding covers stage, project, issue/PR, revisions, policy and
   a SHA-256 digest of the observed GitHub responses including account, rules,
   issue and PR details. GitHub omissions, incomplete pages or unavailable Git
   objects can block verification. The checker reads at most 100 records per
   connection. Split or reconcile ambiguous cases manually.
2. A trusted lead or controller collects original evidence from authenticated
   sources for the exact binding. Supply a separate [JSON document](../examples/verification/evidence.json)
   with binding, observed_at (UTC, no older than one hour, use the oldest
   judgment) and checks keyed by ID. Include only relevant checks. Each
   judgment has the required role, stable actor ID, pass or fail verdict and
   lowercase SHA-256 digest of separately retained evidence. Reviewer and
   implementer must be distinct. For bump also supply level major, minor or
   patch. The lead checks provenance, independence, scope and artifact hashes
   before issuing this file. The CLI trusts the supplied issuer, checks fields,
   roles, freshness and binding, and cannot authenticate a self-written claim.
   Never use files supplied by an untrusted branch or refresh a timestamp on
   an old judgment. The examples contain synthetic placeholders.
3. Re-run with --evidence. Any binding change requires revalidation, including
   changed permissions, pushes or base movement. Keep private historical
   reports indexed by SHA-256 of sorted compact JSON (Python json.dumps with
   sort_keys=True and separators=(',', ':')). When EW_EVENTS=1 the event
   stream records the start and terminal result with the report digest.
   Set EW_TASK_ID and EW_ATTEMPT_ID for cross-stage correlation. A failed
   publication or EW_EVENTS=0 has no effect on a check.

| Stage | Checks and required attestations |
| --- | --- |
| pre-dispatch | Fresh open ready-for-agent issue, no owner, claim, open blocker or referenced open PR. Lead scope_and_capacity covers assignment, comments, roadmap, competing work and limits before claiming. |
| pre-pr | Dedicated linked worktree and branch. Implementer clean_scope confirms clean state and assigned paths. Tester tests covers commands and results at HEAD. Lead version_sources confirms all tracked copies and bump covers classification. |
| post-pr | Open PR to intended branch, actual GitHub closing links or standalone Refs line, nonempty Markdown headings Criteria, Evidence, Skipped checks, Risks, Rollback and Version. Include old and new versions and rationale. |
| pre-review | Same PR checks, implementer implementation and lead criteria attestations for the precise base and head. |
| pre-merge | Repeat PR, version, tests and implementation checks. Reviewer review, lead merge_policy covering launch restrictions, and lead approval_base confirming required human reviews cover the current base. Require clean merge state, resolved threads, green required checks and independent GitHub user approvals at the head. |
| post-merge | Confirm merged state, timestamp, merge SHA, reviewed version, issue state, claim removal and exact remote lightweight tag. Lead reconciliation covers final criteria and tracker evidence, plus roadmap for a parent. |

## Enhanced skills

For pre-dispatch, pre-review and pre-merge, EW reads the managed selection
from AGENTS.md at the verified default branch SHA. Keep that Git object
available locally. A PR removing the profile still needs enhanced evidence.
Standard and unmanaged projects need no extra skill fields.

Extend the existing role attestations in `checks`. Each `skills` field is
an array of full IDs from [the profile](../profiles/enhanced.md).

| Stage | Required fields |
| --- | --- |
| pre-dispatch | Lead `scope_and_capacity.skills` lists all skills in the profile after checking availability in the live session. |
| pre-review and pre-merge | Lead `criteria.skills` lists applicable additional developer skills for clarification, domain decisions, design, research and diagnosis. Supply `[]` when none apply. |
| pre-review and pre-merge | Implementer `implementation.ponytail_mode` is `"full"`. Include `ponytail:ponytail`, `mattpocock-skills:pr`, `mattpocock-skills:tdd` and the lead's additional skills in `implementation.skills`. Only omit TDD if the lead records `criteria.no_behavior_change` as true and documents why. |
| pre-merge | Independent reviewer `review.skills` includes `mattpocock-skills:code-review` and `ponytail:ponytail-review`. |

For example, a bug fix requiring diagnosis could add these fields to the
existing implementation attestation, retaining actor, role, digest and verdict.

```json
{
  "ponytail_mode": "full",
  "skills": ["ponytail:ponytail", "mattpocock-skills:pr",
             "mattpocock-skills:tdd", "mattpocock-skills:diagnosing-bugs"]
}
```

Include the catalog observation, test failure and passing result, relevant
decisions or review findings in the corresponding retained artifacts.
EW checks the declarations, roles and revision binding. Only the trusted
issuer can assess whether the skills were actually applied.

## Policy

Mandatory workflow and live protections take precedence. Pass a trusted
--policy JSON file explicitly when project rules apply. Defaults use the
protected default branch, closing linkage, manual merge and required tag.
Alternate targets remain unknown until their protections can be verified.
Only documented project exemptions may disable tagging. Use ref for partial
work. Extra check names require lead attestations named project.NAME at every
stage. No policy file can turn off mandatory reviews or CI.

```json
{"schema_version":"1.0","manifest":"VERSION","copies":["package.json"],
 "checks":["audit"],"target":"main","link":"close","merge":"manual","tag":true}
```

Use exactly schema_version 1.0. Merge modes are manual, supervised and
autonomous. Use --override with an explicit chat instruction (major, minor,
patch, none or exact X.Y.Z) and owner override evidence. This replaces only
the bump decision. Keep a changed root CHANGELOG.md section headed
`## X.Y.Z` even with no bump. Automatic detection requires a single root
VERSION, ew, package.json, Cargo.toml or pyproject.toml. Supported sources
include plain VERSION files, top-level JSON version, one simple quoted
version assignment in a TOML package, workspace.package or project section,
or a single quoted VERSION assignment. Unsupported layouts and ambiguous
lockfiles need independent reconciliation and remain unknown if selected.
