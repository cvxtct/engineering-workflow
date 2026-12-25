# Development

Start with the behavior you want to change and an example that demonstrates
it. Keep the CLI dependency-free. Preserve user-owned text and refuse
ambiguous edits. Run these checks from the repository root:

```sh
python3 -m unittest discover -s tests -v
./ew --help
git diff --check
```

## Adding a profile

1. Add a short Markdown file to profiles/ with a lowercase ASCII letter
   name, such as go.md. Start it with a level-three heading.
2. Keep project-specific commands out of generic advice. Avoid requiring
   third-party services. Never include real credentials or private examples.
3. Preview a combined install and verify it with doctor. Include a relevant
   test and update the README table.

## Version changes

Update VERSION in ew and the changelog for releases. Keep the old format
readable or describe a manual migration. Test installing an earlier version
and upgrading in a temporary directory. Review the diff for unrelated edits.
Record the actual release commit when a reproducible snapshot is needed.
