# Contributing

Thanks for helping. To ask for a change, open an issue first. Planned work lives in
`kphutt.github.io-backlog.md`.

## Before you push
Run the checks the site runs, from `AGENTS.md` ("Commands" and "Local checks"):

```bash
python scripts/local_verify.py
python -m unittest discover -s scripts -p "test_*.py"
```

## Pull requests
- Title: `type(scope): summary`, for example `docs: explain the build`.
- Body: fill in What, Why and How I tested it from the template.
- Do not edit `kphutt.github.io-backlog.md`, `kphutt.github.io-archive.md` or
  `kphutt.github.io-notes.md`. Only the maintainer's backlog PRs change them.

## The `Closes:` paragraph
End the body with one last paragraph, in one of two forms:

```
Closes: KP-12
Closes: none, <reason>
```

`KP-12` is the ID of the backlog row your PR finishes, written alone. If your PR finishes no
row, or you do not know its ID, write `none` and a short reason. The maintainer fills in the ID
when merging. The squash commit's body must end with this paragraph.

## The backlog step
After PRs merge, the maintainer opens one small PR titled `chore(backlog):` from `main`. It
moves each closed row to the archive, using the `Closes:` paragraph, and credits outside
contributors by @handle. It is the only kind of PR that edits the three backlog files.
