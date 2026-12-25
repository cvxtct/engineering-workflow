# Engineering Workflow

Keep one set of engineering practices across repositories while each project
owns its build commands, domain rules and release decisions.

`ew` is a small Python CLI that adds a versioned section to `AGENTS.md`.
Preview changes, commit the result and upgrade projects independently.
A teammate or coding agent can read the committed file without installing
the CLI. Everything runs locally with the Python standard library.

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

Expected output from the first release's health check:

```text
Installed 0.1.0 | local CLI 0.1.0 | profiles: research, rust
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

## Use in a project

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

All commands accept `--path DIRECTORY` after the command. The default is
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

Only the core and selected profile text are installed. The CLI does not change
global settings, run project commands, launch agents or post to GitHub.
These instructions guide behavior. They do not enforce permissions or replace CI.

## Guides and templates

- [Running a task](docs/workflow.md) walks through duplicate imports after a timeout.
- [Issue](templates/issue.md), [handoff](templates/handoff.md) and [PR](templates/pull-request.md) templates capture scope and evidence.
- [Glossary](templates/GLOSSARY.md), [decision record](templates/adr.md) and [experiment](templates/experiment.md) templates preserve project knowledge.
- [Optional review skill](skills/ew-review/SKILL.md) provides a read-only review checklist.

## Development

Run `python3 -m unittest discover -s tests -v` from the checkout. Tests use
temporary directories and require no network, credentials or external packages.
See [development notes](CONTRIBUTING.md) and [change history](CHANGELOG.md).

## License

No license has been selected for this repository.
