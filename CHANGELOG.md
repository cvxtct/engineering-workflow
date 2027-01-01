# Changelog

## 0.6.0

- Add optional enhanced skill requirements to installation, session dispatch
  and verification. Expand shared guidance on design choices, documentation,
  safe fixtures and user-facing checks.
- Carry project-specific safeguards from AGENTS.md through assignment,
  review and merge while keeping shared session rules domain-neutral.

## 0.5.0

- Correlate lifecycle, decision and verification events with the emitting Codex thread when known.

## 0.4.0

- Publish private lifecycle and decision events and verify delivery evidence at six stages.

## 0.3.0

- Have agents choose a SemVer bump and update the changelog in every PR.
  Accept version overrides in chat and have the session lead create and
  verify a `<version>-<sha12>` Git tag after each merge.

## 0.2.0

- Track GitHub issue work with `in-progress`, verified closing links, live
  review and CI status, and reconciliation after manual merges or interruptions.
- Support a single GitHub account with `ew session --solo` and `ew protect --solo`.
  Keep PRs and strict CI mandatory and reserve merging for the user.
- Add `ew protect` to inspect, preview and explicitly apply default branch rules.
- Add interactive Codex sessions with project selection, launch previews,
  issue queues, independent review and per-project merge policies.
- Document orchestration and handoffs with two printable posters.
- Default to manual merges. Check GitHub access, required PR reviews, stale
  approval dismissal, strict CI and branch protection before starting agents.

## 0.1.0

- Add local init, upgrade, preview and doctor commands for AGENTS.md.
- Add Rust, Python, Terraform and research profiles.
- Add reusable planning, review, recovery and experiment templates.
- Exercise CLI behavior on Linux and macOS in GitHub Actions.
