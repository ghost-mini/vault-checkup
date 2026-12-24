# Vault checkup

A small script that reads an Obsidian vault (a folder of Markdown notes) and lists what needs tidying. The Librarian agent will run it for Parker. **It only reads. It never changes, moves, creates or deletes anything.**

## What to build
One file, `vault_checkup.py`, in the top folder. Python 3.9 or later, standard library only.

```
python3 vault_checkup.py VAULT [--json] [--today YYYY-MM-DD]
```

- `VAULT` is the folder to check. If it isn't a folder, print a clear message to stderr and exit with code 2.
- `--today` is the date to count from. Without it, use the real date.
- Without `--json`, print a short, friendly report: a heading with a count for each of the four checks, then one line per finding. Say so when a check finds nothing.
- With `--json`, print only this, with every list sorted:

```json
{
  "broken_links": [{"note": "Research/Desk lamps.md", "link": "Lamp shops"}],
  "missing_properties": [{"note": "Inbox/Idea.md", "missing": ["type", "tags"]}],
  "possible_duplicates": [["Inbox/Trip plan.md", "Projects/Trip plan.md"]],
  "old_inbox": [{"note": "Inbox/Idea.md", "days": 12}]
}
```

- Paths are relative to the vault, with forward slashes. Exit with code 0 when the check ran, even if it found problems.

## Which notes to check
Every `.md` file, in any letter case of the extension, except in folders whose name starts with a dot and in the top-level folders `Templates` and `Logs`. Don't follow symbolic links. Read files as UTF-8 and never crash on a badly encoded one.

## The four checks

### 1. Broken links
A link like `[[Name]]` or an embed like `![[Name]]` whose target isn't in the vault.
- Ignore anything after `|` (the shown text) and after `#` (a heading or block). `[[#Heading]]` points inside the same note, so it's never broken. In tables the `|` is written `\|`.
- A target can be just a name (`Desk lamps`), a path (`Research/Desk lamps`), or include `.md`. Ignore letter case. A path can leave out its first folders, as in `lamps/Desk lamps` for `Research/lamps/Desk lamps.md`.
- A target can also be any other file, such as `photo.png` or `Goals.base`, with its extension.
- Links to notes in `Templates` and `Logs` work, so they aren't broken.
- Ignore links inside code: fenced blocks (``` or ~~~) and `inline code`.
- Links in a note's properties count too.
- Report `link` as the target, without the `|` and `#` parts. List each target once per note.

### 2. Missing properties
Properties are the lines between `---` at the very top of a note. Every note needs `type`, `status` and `tags`.
- A property counts as missing if it isn't there or has no value. `tags: []`, `type:` and `type: ""` have no value.
- Tags can be on one line (`tags: [a, b]`) or as a list on the lines below (`  - a`, or `- a` without spaces).
- A note without properties, or without the closing `---`, is missing all three. List them in the order `type`, `status`, `tags`.

### 3. Possible duplicates
Groups of two or more notes that have either:
- the same file name, ignoring letter case, punctuation, extra spaces and a number at the end that a copy gets (`Trip plan`, `trip-plan` and `Trip plan 2`). A name that's only a number or a date, such as `2026-12-23`, must keep its number.
- or the same text below the properties, ignoring letter case and spacing, if that text is 40 characters or longer.

If A matches B and B matches C, that's one group of three.

### 4. Old Inbox notes
Notes in the top-level folder `Inbox`, or in folders inside it, that have waited **more than 7 days**. Count from the `created` property (`2026-12-01`, with or without quotes or a time after it). If there isn't a readable one, count from when the file was last changed.

## Done when
- `python3 -m unittest discover -s acceptance` passes. Parker's side wrote those tests and the made-up notes in `acceptance/vault`. Don't change them.
- `tests/` has your own tests, and they pass too.
- `README.md` says what the script does and how to run it, in plain words.
