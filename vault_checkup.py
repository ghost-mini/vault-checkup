#!/usr/bin/env python3
"""Vault checkup: read an Obsidian vault and list what needs tidying.

Only ever reads. Never changes, moves, creates or deletes anything.
"""
import json
import os
import re
import sys
import unicodedata
from datetime import date

SKIP_TOP = {"Templates", "Logs"}  # checked-as-targets, never checked as notes

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1")  # one line only: a stray backtick on another line can't hide a link
LINK_RE = re.compile(r"\[\[([^\[\]]*?)\]\]")
KEY_RE = re.compile(r"^(\w[\w -]*):\s*(.*)$")
LIST_ITEM_RE = re.compile(r"^\s*-\s*(.*)$")
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
REQUIRED = ["type", "status", "tags"]
OLD_INBOX_DAYS = 7


def text_without_code(text):
    """Return the text with fenced code blocks and inline code spans removed."""
    out = []
    fence = None
    for line in text.splitlines():
        m = FENCE_RE.match(line)
        if fence is None:
            if m:
                fence = (m.group(2)[0], len(m.group(2)))
                out.append("")
            else:
                out.append(line)
        elif m and m.group(2)[0] == fence[0] and len(m.group(2)) >= fence[1] and not m.group(3).strip():
            fence = None
            out.append("")
    text = "\n".join(out)
    return INLINE_CODE_RE.sub("", text)


def link_targets(text):
    """Yield link targets in order, without | and # parts, deduplicated."""
    seen = set()
    for m in LINK_RE.finditer(text_without_code(text)):
        target = m.group(1).replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
        if target and target not in seen:
            seen.add(target)
            yield target


def collect(vault):
    """Return (notes, targets). notes: [(rel, text)]. targets: set of known path keys."""
    notes = []
    target_keys = set()
    excluded = set()  # prefixes of folders never checked as notes
    for base, dirs, files in os.walk(vault):
        rel_base = os.path.relpath(base, vault).replace(os.sep, "/")
        top = rel_base == "."
        prefix = "" if top else rel_base + "/"
        checked = not any(rel_base == e.rstrip("/") or rel_base.startswith(e) for e in excluded)
        for d in dirs:
            if d.startswith(".") or (top and d in SKIP_TOP):
                excluded.add(prefix + d + "/")
        for name in files:
            full = os.path.join(base, name)
            rel = (rel_base + "/" if rel_base != "." else "") + name
            # keys compare after NFC normalization, on both link and file name
            nfc = unicodedata.normalize("NFC", rel)
            low = nfc.lower()
            target_keys.add(low)
            parts = nfc.split("/")
            for i in range(len(parts)):
                suf = "/".join(parts[i:]).lower()
                target_keys.add(suf)
                if suf.endswith(".md"):
                    target_keys.add(suf[:-3])
            # never follow symbolic links: a symlink counts as a link target, not a note
            if os.path.islink(full):
                continue
            if rel.lower().endswith(".md") and checked:
                try:
                    with open(full, "r", encoding="utf-8-sig", errors="replace") as f:
                        notes.append((rel, f.read()))
                except OSError:
                    pass
    return notes, target_keys


def broken_links(notes, target_keys):
    found = []
    for rel, text in notes:
        for target in link_targets(text):
            key = unicodedata.normalize("NFC", target).lower()
            if key.startswith("/"):
                key = key[1:]  # a leading / counts from the top of the vault
            if key not in target_keys and key + ".md" not in target_keys:
                found.append({"note": rel, "link": target})
    found.sort(key=lambda d: (d["note"], d["link"]))
    return found


def split_frontmatter(text):
    """Return (frontmatter lines or None, body). None means no or unclosed properties."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], "\n".join(lines[i + 1:])
    return None, text


def properties(front_lines):
    """Map property name to a value string; list items are joined in."""
    props = {}
    current = None
    for line in front_lines:
        m = KEY_RE.match(line)
        if m:
            current = m.group(1).strip()
            props[current] = m.group(2).strip()
        elif current is not None:
            item = LIST_ITEM_RE.match(line)
            if item:
                props[current] = (props[current] + " " + item.group(1).strip()).strip()
    return props


def missing_properties(notes):
    found = []
    for rel, text in notes:
        front, _ = split_frontmatter(text)
        if front is None:
            found.append({"note": rel, "missing": list(REQUIRED)})
            continue
        props = properties(front)
        missing = []
        for key in REQUIRED:
            value = props.get(key, "").strip()
            if value == "" or value == "[]" or value in ('""', "''"):
                missing.append(key)
        if missing:
            found.append({"note": rel, "missing": missing})
    found.sort(key=lambda d: d["note"])
    return found


def possible_duplicates(notes):
    """Union-find over notes that share a normalised name or long body text."""
    parent = {rel: rel for rel, _ in notes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    by_name = {}
    by_body = {}
    for rel, text in notes:
        front, body = split_frontmatter(text)
        stem = rel.rsplit("/", 1)[-1][:-3]
        name = name_key(stem)
        if name:
            by_name.setdefault(name, []).append(rel)
        norm = re.sub(r"\s+", " ", body.strip().casefold())
        if len(norm) >= 40:
            by_body.setdefault(norm, []).append(rel)
    for group in list(by_name.values()) + list(by_body.values()):
        for other in group[1:]:
            union(group[0], other)
    groups = {}
    for rel in parent:
        groups.setdefault(find(rel), []).append(rel)
    out = [sorted(members) for members in groups.values() if len(members) >= 2]
    out.sort()
    return out


def name_key(stem):
    """File name without case, punctuation, extra spaces and a trailing copy number.

    A trailing number is only dropped when it is a copy number from 1 to 99
    and not part of a date, so "Meeting 2026-12-23" and "Goals 2025" keep it.
    """
    s = re.sub(r"[^\w\s]", " ", stem.casefold())
    s = re.sub(r"\s+", " ", s).strip()
    if re.fullmatch(r"[\d\s]+", s):
        return s  # a number or a date must keep its number
    tokens = s.split(" ")
    if len(tokens) >= 2 and tokens[-1].isdigit():
        is_date = (len(tokens) >= 3 and all(t.isdigit() for t in tokens[-3:])
                   and len(tokens[-3]) == 4)
        if not is_date and 1 <= int(tokens[-1]) <= 99:
            return " ".join(tokens[:-1])
    return s


def created_date(front_lines):
    """Date from a created property, or None if absent or unreadable."""
    for line in front_lines:
        m = KEY_RE.match(line)
        if m and m.group(1).strip().casefold() == "created":
            m2 = DATE_RE.match(m.group(2).strip().strip('"').strip("'"))
            if m2:
                try:
                    return date(int(m2.group(1)), int(m2.group(2)), int(m2.group(3)))
                except ValueError:
                    return None
    return None


def old_inbox(notes, vault, today):
    found = []
    for rel, text in notes:
        parts = rel.split("/")
        if len(parts) < 2 or parts[0] != "Inbox":
            continue
        front, _ = split_frontmatter(text)
        when = created_date(front) if front is not None else None
        if when is None:
            when = date.fromtimestamp(os.path.getmtime(os.path.join(vault, rel)))
        days = (today - when).days
        if days > OLD_INBOX_DAYS:
            found.append({"note": rel, "days": days})
    found.sort(key=lambda d: (d["note"], d["days"]))
    return found


def report(result, vault, today):
    lines = ["Vault checkup: %s (%s)" % (vault, today), ""]

    def section(title, entries, describe, empty_text):
        lines.append("%s (%d)" % (title, len(entries)))
        if entries:
            lines.extend("- " + describe(e) for e in entries)
        else:
            lines.append("  " + empty_text)
        lines.append("")

    section("Broken links", result["broken_links"],
            lambda e: "%s: %s" % (e["note"], e["link"]),
            "Every link points somewhere real. Found nothing.")
    section("Missing properties", result["missing_properties"],
            lambda e: "%s: missing %s" % (e["note"], ", ".join(e["missing"])),
            "Every note has type, status and tags. Found nothing.")
    section("Possible duplicates", result["possible_duplicates"],
            lambda e: ", ".join(e),
            "No notes look like copies of each other. Found nothing.")
    section("Old Inbox notes", result["old_inbox"],
            lambda e: "%s: waiting %d days" % (e["note"], e["days"]),
            "Nothing has waited more than 7 days. Found nothing.")
    return "\n".join(lines).rstrip() + "\n"


def main(argv):
    args = argv[1:]
    json_mode = "--json" in args
    args = [a for a in args if a != "--json"]
    today = date.today()
    if "--today" in args:
        i = args.index("--today")
        if i + 1 >= len(args):
            print("vault_checkup: --today needs a date like 2026-12-24", file=sys.stderr)
            return 2
        try:
            today = date.fromisoformat(args[i + 1])
        except ValueError:
            print("vault_checkup: can't read the --today date %r, please use the form YYYY-MM-DD"
                  % args[i + 1], file=sys.stderr)
            return 2
        del args[i:i + 2]
    vault = args[0] if args else None
    if vault is None or not os.path.isdir(vault):
        print("vault_checkup: please give a folder that exists", file=sys.stderr)
        return 2
    notes, targets = collect(vault)
    result = {"broken_links": broken_links(notes, targets),
              "missing_properties": missing_properties(notes),
              "possible_duplicates": possible_duplicates(notes),
              "old_inbox": old_inbox(notes, vault, today)}
    if json_mode:
        print(json.dumps(result))
    else:
        print(report(result, vault, today), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
