# Changelog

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
