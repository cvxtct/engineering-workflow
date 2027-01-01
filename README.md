# Engineering Workflow

Keep one set of engineering practices across repositories while each project
owns its build commands, domain rules and release decisions.

`ew` is a small Python CLI that adds a versioned section to `AGENTS.md`.
Preview changes, commit the result and upgrade projects independently.
A teammate or coding agent can read the committed file without installing
the CLI. The installer uses only the Python standard library. The optional
`ew session` command starts interactive Codex across projects you choose.

## Try it in a temporary directory

Use Python 3.10+ and Git on macOS or Linux. Run these commands in a shell.

```sh
git clone https://github.com/cvxtct/engineering-workflow.git
cd engineering-workflow
demo=$(mktemp -d)
./ew init --path "$demo" --profile rust --profile research --dry-run
./ew init --path "$demo" --profile rust --profile research
./ew doctor --path "$demo"
cat "$demo/AGENTS.md"
```

Expected output from the health check:

```text
Installed 0.6.0 | local CLI 0.6.0 | profiles: research, rust
Workflow matches this checkout.
```

## Install once

From this checkout, create an optional user-level symlink. Keep the checkout
in place and ensure the destination is free. Add the export to your shell
configuration if needed.

```sh
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/ew" "$HOME/.local/bin/ew"
export PATH="$HOME/.local/bin:$PATH"
ew --version
```

## Protect the default branch

Inspect GitHub protection with `ew protect OWNER/REPO`. To preview a new
ruleset, pass `--require` for each GitHub Actions job that runs on every PR.
Only `--apply` creates a rule. Add `--solo` to require PRs and strict CI
without requiring a second account to approve. The default requires one
approval. Neither mode weakens existing rules. See the
[branch protection guide](docs/protection.md).

## Coordinate projects from one terminal

With the symlink above, run this from any directory. Replace the example
names with Git checkouts beside `engineering-workflow`.

```sh
ew session --solo storefront api --minutes 180 --dry-run
ew session --solo storefront api --check
ew session --solo storefront api --minutes 180
ew session --solo          # pick projects by number instead
```

A live session authorizes issue work, commits, pushes, PRs and tracker
updates, plus one remote Git tag per merged session PR. The developer chooses
a SemVer bump and updates the project version and `CHANGELOG.md` in every PR.
You can override the bump in chat, for example “Use PATCH for #42” or
“Skip the version bump for #42.” After verifying the merge, the lead tags the resulting
commit using the project version and the first 12 characters of its SHA
(for example, `0.1.0-a8a5d919cc38`). If you merge after the session ends,
resume it to complete tagging.

**With `--solo` you merge manually.** Agents share your account's
permissions, including any admin rights. Without the flag, use a separate
Write account and require fresh GitHub approvals. Both modes require
protected branches and strict CI. Use `/subagents` inside Codex to
inspect a worker. See the [orchestrator guide](docs/orchestration.md) for
setup, review policies, limits, handoffs and printable posters.

By default, the lead works in batches of up to two PRs per repository.
Keep the session open while you merge on GitHub. If more work is queued,
the lead verifies the batch's merges and starts the next batch automatically.

## Install instructions in a project

Run from the target project's root. Preview first, especially if your project
already has agent instructions.

```sh
ew init --profile python --dry-run
ew init --profile python
ew doctor
```

Review and commit `AGENTS.md`. Place project-specific rules outside the
managed section. See the [adoption and recovery guide](docs/adoption.md)
for integrating existing instructions, version pinning and rollback.

| Command | Behavior |
| --- | --- |
| `ew init` | Create AGENTS.md or append one marked section |
| `ew doctor` | Compare the installed section with this local checkout |
| `ew upgrade --dry-run` | Show the proposed update without writing |
| `ew upgrade` | Refresh an intact block and preserve the profile selection |
| `ew upgrade --profile rust --profile research` | Replace the selection with these two profiles |

These installation commands accept `--path DIRECTORY`. The default is
the working directory, even inside a Git subdirectory. Exit status 0 means
success, 1 means doctor found an available change and 2 means invalid
input, a conflict or an I/O failure.

## What goes into a project?

The [core](templates/core.md) covers scope, agent selection, testing, recovery,
review and handoffs. Combine any of the following optional profiles.

| Profile | Focus |
| --- | --- |
| [rust](profiles/rust.md) | Cargo checks, async failure cases and ignored tests |
| [python](profiles/python.md) | Environments, testing, cleanup and cancellation |
| [terraform](profiles/terraform.md) | Plan review, sensitive state and approval boundaries |
| [research](profiles/research.md) | Holdouts, leakage, uncertainty and reproducibility |

### Skill requirements

Standard is the default and needs no plugins. Select the [enhanced
profile](profiles/enhanced.md) separately from language profiles to require
Matt Pocock skills and Ponytail Full. Enable both plugins in the agent host
first. EW never installs plugins or changes global settings.

```sh
# New project
./ew init --path ../app --profile python --skills enhanced

# Existing installation
./ew upgrade --path ../app --skills enhanced --dry-run
./ew upgrade --path ../app --skills enhanced
./ew doctor --path ../app --skills enhanced
```

Review and commit the managed block. Reconcile any duplicate local skill
instructions outside it yourself. Upgrades preserve the skill selection
even when replacing language profiles. Use `--skills standard` to opt out.
Doctor checks installed text against the expected profile. The session lead
checks live availability and supplies [verification evidence](docs/verification.md#enhanced-skills)
once the selection is on the default branch.

For GitHub issue work, provide the repository's `in-progress` label. The
[issue lifecycle](docs/orchestration.md#github-issue-lifecycle) uses that label
and GitHub closing links so a manual merge can close the issue after a session ends.

Only the core and selected profile text are installed. Installation leaves
global settings alone and runs no agents, project commands or GitHub actions.
These instructions guide behavior. They do not enforce permissions or replace CI.

## Guides and templates

- [Running a task](docs/workflow.md) walks through duplicate imports after a timeout.
- [Session orchestration](docs/orchestration.md) covers the interactive launcher and [session skill](skills/ew-session/SKILL.md).
- [Issue](templates/issue.md), [handoff](templates/handoff.md) and [PR](templates/pull-request.md) templates capture scope and evidence.
- [Glossary](templates/GLOSSARY.md), [decision record](templates/adr.md) and [experiment](templates/experiment.md) templates preserve project knowledge.
- [Optional review skill](skills/ew-review/SKILL.md) provides a read-only review checklist.

## Development

Run `python3 -m unittest discover -s tests -v` from the checkout. Tests use
temporary directories and require no network, credentials or external packages.
See [development notes](CONTRIBUTING.md) and [change history](CHANGELOG.md).

## License

No license has been selected for this repository.

## Local evidence

See [lifecycle events](docs/events.md) for private session reporting, opt-out
and synthetic replay examples.

[Staged verification](docs/verification.md) explains the six read-only
delivery gates, evidence files, policy and JSON results.
