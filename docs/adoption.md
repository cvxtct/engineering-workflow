# Adopting and updating the workflow

## Existing repository

Start at the repository root with a clean working tree or a backup. Check
nested agent files and any global defaults for conflicts. For example:

```sh
git switch -c adopt-engineering-workflow
ew init --profile python --dry-run
ew init --profile python
ew doctor
git status --short
cat AGENTS.md
```

Git diff omits untracked files. Inspect a new AGENTS.md directly. Keep
domain rules and verification commands outside the marked section. Remove
duplicate guidance manually after comparing policies. A local block might say:

```markdown
## Project rules

- Read docs/decisions/ before changing storage.
- Run make check before delivery.
- Use only a disposable database for integration tests.
- Never send notifications from a test.
```

Review and commit the file normally. Start a new agent session and ask it to
summarize the verification commands and permission boundaries. Compare the
answer with the file. The CLI checks file consistency, not agent compliance.

## Reproducible upgrades

The installed section is a snapshot. Record the central checkout's commit
with `git rev-parse HEAD` in your adoption PR. For repeatability check out that
exact revision in a separate clone. A symlink follows the active checkout.
Updating it affects future CLI runs. Existing project files remain unchanged.

```sh
ew doctor
ew upgrade --dry-run
ew upgrade
ew doctor
```

A profile list on upgrade replaces the previous selection. To keep Rust and
add research, pass both. To return to core only, remove the entire marked
section after backing up the file, then run `ew init` without profiles.

## Conflicts and recovery

- **Local edits in the block**. Save the edits outside the markers. Restore
  only the original block from version control, review the preview and retry.
- **Missing or duplicate markers**. Inspect the file manually. Keep one intact
  section. The CLI has no force mode.
- **Different version**. Upgrade the central checkout before attempting to
  update a project from a newer release. Doctor compares local files only.
- **Override or symlink**. Resolve the file ownership and instruction precedence
  manually. The CLI refuses these cases at the target root.
- **Removal**. Delete the section including both HTML comments. Retain all
  project-owned text. Remove the optional CLI symlink only if you created it.
- **Rollback**. Restore the previous block from the adoption commit. Review
  other local changes before restoring a whole file.

The checksum detects accidental edits. It is not a signature. Review upstream
instructions before adoption. Use a trusted checkout and trusted target
directory. Preview output can contain nearby local text. Keep it private.
Files must be UTF-8. Use a single line ending style. A successful update
replaces a regular file, so hard links and extended metadata are not preserved.

## Optional Codex review skill

For a project-specific reviewer, copy [SKILL.md](../skills/ew-review/SKILL.md)
to `.agents/skills/ew-review/SKILL.md` in the target repository after checking
that the destination is free. Ask Codex to use `$ew-review` on a diff.
Manage that copy separately from the workflow block. The core requires no
third-party plugins. See [Codex skills](https://developers.openai.com/codex/skills)
and [instruction discovery](https://developers.openai.com/codex/guides/agents-md).
