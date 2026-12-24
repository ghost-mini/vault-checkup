# Vault checkup

A small script that reads a folder of Obsidian notes (a "vault") and tells you what needs tidying.
It **only reads**. It never changes, moves, creates or deletes anything in your notes.

The plan is in [BRIEF.md](BRIEF.md). Every note in this repo is made up.

## How to run it

```
python3 vault_checkup.py VAULT [--json] [--today YYYY-MM-DD]
```

- `VAULT` is the folder to check. You need Python 3.9 or later; nothing else to install.
- `--today` sets the date to count from. Without it, today's real date is used.
- `--json` prints the results as JSON (handy for other programs). Without it, you get a
  short, friendly report.

It needs no arguments beyond the folder. If the folder isn't there, it says so and stops.

## The four checks

1. **Broken links** — links like `[[Some note]]` that don't point at anything in the vault.
   Links inside code samples are ignored, and a link counts even if it's written as a
   short name, a path, or with the `.md` on the end.
2. **Missing properties** — notes without `type`, `status` or `tags` at the top, or with
   those left empty.
3. **Possible duplicates** — notes that look like copies: the same name (even with a
   trailing copy number, like "Trip plan 2") or the same body text.
4. **Old Inbox notes** — notes that have waited in the `Inbox` folder for more than
   7 days, counted from their `created` property or, if there isn't one, from when the
   file was last changed.

Notes in folders that start with a dot, and in `Templates` and `Logs`, are not checked,
but links to them still count as working.

## Tests

```
python3 -m unittest discover -s acceptance   # the agreed checks (don't edit)
python3 -m unittest discover -s tests        # extra tests
```
