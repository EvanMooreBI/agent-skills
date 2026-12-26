#!/usr/bin/env python3
"""Keyword bank bookkeeping for the resume-tailor keyword-alignment procedure.

Commands:
  validate BANK
  match BANK --terms FILE [--json]
  coverage BANK --terms FILE (--text FILE | --pdf FILE) [--json]

The bank is one Markdown page with two fixed tables under the headings
"## Confirmed" and "## Never-add", and an optional "## Term notes" section.
See references/keyword-alignment.md.

Only the Python standard library is required. Reading a PDF needs pypdf.
Matching is exact after normalization; there is no fuzzy matching, so an
uncertain term stays Unbanked and gets asked about.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

CONFIRMED = "Confirmed"
NEVER_ADD = "Never-add"
UNBANKED = "Unbanked"

COLUMNS = {
    CONFIRMED: ["Term", "Variants", "Allowed phrasing", "Limits", "Evidence", "Added"],
    NEVER_ADD: ["Term", "Variants", "Reason", "Source date", "Posting"],
}
DATE_COLUMN = {CONFIRMED: "Added", NEVER_ADD: "Source date"}
EMPTY_MARKER = "none"

_ACRONYM = re.compile(r"\(([^()]*)\)")
# Hyphen-like characters. An em dash or horizontal bar separates clauses, so it
# is a hard break in résumé text and punctuation elsewhere, never a hyphen.
_DASHES = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2212"})
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_ACRONYM_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9&+#./-]{1,11}")
_BOUNDARY = r"\w+#."
# Hard breaks in résumé text: bullet glyphs, pipes, semicolons, colons, em
# dashes, and a sentence-ending period. A term never spans one.
_TEXT_BREAK = re.compile(r"[•‣▪●◦·■|;:\u2014\u2015]|\.(?=\s|$)")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
# An in-word hyphen, or a hyphen that ends a line before a word continues.
_WORD_HYPHEN = re.compile(r"(?<=\w)-(?:[ \t]*\r?\n[ \t]*)?(?=\w)")
_SOFT_HYPHEN = re.compile("\u00ad(?:[ \\t]*\\r?\\n[ \\t]*)?")
# Marks an in-word hyphen in résumé text. A spaced form may match across it,
# but no match may start or end next to it, so a compound never splits.
_MARK = "\x02"
NOTES = "Term notes"
NOTE_FIELDS = ("Conditions", "Evidence", "Evidence reviewed")
_NOTE_FIELD = re.compile(r"^[-*] ([^:]+):\s*(.*)$")
_LINK = re.compile(r"(?<!!)\[[^\]]+\]\([^)\s]+\)")  # a link, not an image
# Markdown allows up to three spaces before a heading.
_NOTE_HEADING = re.compile(r"^ {0,3}###[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
_SECTION_HEADING = re.compile(r"^ {0,3}##[ \t]")
_LIST_ITEM = re.compile(r"^\s+(?:[-*+]|\d+[.)])\s")


class BankError(Exception):
    """Raised when the bank cannot be parsed or fails validation."""

    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Entry:
    table: str
    line: int
    cells: dict[str, str]
    names: list[str] = field(default_factory=list)
    groups: list[list[str]] = field(default_factory=list)
    notes: bool = False

    @property
    def term(self) -> str:
        return self.cells["Term"]


def clean(text: str) -> str:
    """Unicode NFKC, so PDF ligatures such as "\ufb02" become plain letters and
    full-width punctuation becomes ASCII; soft hyphens are removed, with any
    line break after them."""
    return _SOFT_HYPHEN.sub("", unicodedata.normalize("NFKC", text))


def normalize(text: str, hyphens: str = "join") -> str:
    """Canonical form used for every comparison.

    Lowercase; "&" becomes "and"; a dot followed by a letter or digit stays
    (".NET", "Node.js"); other punctuation except "+" and "#" becomes a space;
    whitespace collapses. An in-word hyphen, or one that ends a line before a
    word continues, is joined ("T-SQL" -> "tsql") with hyphens="join", becomes
    a space with "space", and becomes a marker with "mark" (résumé text only).
    """
    text = clean(text).translate(_DASHES)
    text = _WORD_HYPHEN.sub({"join": "", "space": " ", "mark": _MARK}[hyphens], text)
    text = text.lower().replace("&", " and ")
    text = re.sub(r"\.(?=[^\W_])", "\x01", text)
    text = re.sub(r"(?:[^\w+#\x01\x02]|_)+", " ", text).replace("\x01", ".")
    return " ".join(text.split())


def _keys(text: str) -> list[str]:
    """The joined and spaced keys of one name: "Data-Quality" ->
    ["dataquality", "data quality"]. Both name the same thing."""
    out = []
    for mode in ("join", "space"):
        key = normalize(text, mode)
        if key and key not in out:
            out.append(key)
    return out


def _is_acronym(text: str) -> bool:
    """A short token with at least two capitals, such as "BI", "UAT", "T-SQL"."""
    text = text.strip()
    return bool(_ACRONYM_TOKEN.fullmatch(text)) and sum(c.isupper() for c in text) >= 2


def _acronym_parts(text: str) -> tuple[str, list[str]] | None:
    """Split "Long Form (ACR)" or "ACR (Long Form)" into (long form, [acronyms]).
    Return None when the text has no parenthetical or a parenthetical is a
    qualifier, such as "Salesforce (Reporting)"."""
    text = clean(text)
    inners = _ACRONYM.findall(text)
    if not inners:
        return None
    outer = _ACRONYM.sub(" ", text).strip()
    if all(_is_acronym(inner) for inner in inners):
        return outer, inners
    if len(inners) == 1 and _is_acronym(outer) and _initials(inners[0]) == normalize(outer).replace(".", ""):
        return inners[0], [outer]
    return None


def _initials(text: str) -> str:
    words = [w for w in normalize(text).split() if w not in {"and", "of", "the", "for"}]
    return "".join(w[0] for w in words)


def name_groups(text: str) -> list[list[str]]:
    """Return the names in a term, each as a group of equivalent keys.

    An acronym in parentheses becomes its own name, and so do the long form
    and the whole text: "Business Intelligence (BI)" -> [["bi"],
    ["business intelligence"], ["business intelligence bi"]]. Any other
    parenthetical is a qualifier, so the whole text stays one name:
    "Salesforce (Reporting)" -> [["salesforce reporting"]]. A hyphenated name
    has a joined and a spaced key: "T-SQL" -> [["tsql", "t sql"]].
    """
    text = clean(text)
    parts = _acronym_parts(text)
    names = [text] if parts is None else parts[1] + [parts[0], text]
    groups: list[list[str]] = []
    seen: set[str] = set()
    for name in names:
        group = [key for key in _keys(name) if key not in seen]
        if group:
            seen.update(group)
            groups.append(group)
    return groups


def split_names(text: str) -> list[str]:
    """Return every normalized key in a term, as a flat list."""
    return [key for group in name_groups(text) for key in group]


def _is_empty_marker(cell: str) -> bool:
    return normalize(cell) == EMPTY_MARKER


def _split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def _outside_fences(lines: list[str]) -> list[bool]:
    """Mark lines outside fenced code blocks and HTML comments. A fence closes
    only on the same character repeated at least as many times, with nothing
    after it."""
    outside, fence, comment = [], None, False
    for line in lines:
        m = _FENCE.match(line)
        if comment:
            comment = "-->" not in line
            outside.append(False)
        elif fence is None and line.lstrip().startswith("<!--"):
            comment = "-->" not in line[line.index("<!--") + 4:]
            outside.append(False)
        elif fence is None:
            if m:
                fence = m.group(1)
                outside.append(False)
            else:
                outside.append(True)
        else:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            outside.append(False)
    return outside


def _read_table(lines: list[str], heading: str, problems: list[str]) -> list[Entry]:
    outside = _outside_fences(lines)
    starts = [i for i, line in enumerate(lines) if outside[i] and line.strip() == f"## {heading}"]
    if len(starts) != 1:
        problems.append(f"Expected exactly one '## {heading}' heading, found {len(starts)}")
        return []
    i = starts[0] + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith("|"):
        rows.append((i + 1, lines[i]))
        i += 1
    if i < len(lines) and lines[i].strip() and "|" in lines[i]:
        problems.append(f"{heading} line {i + 1}: table row must start with '|'")
    for j in range(i, len(lines)):
        if outside[j] and lines[j].startswith("## "):
            break
        if outside[j] and lines[j].lstrip().startswith("|"):
            problems.append(f"{heading} line {j + 1}: table row is separated from the table; remove the blank or text line above it")
            break
    if len(rows) < 2:
        problems.append(f"{heading}: table with a header and separator row is missing")
        return []
    header = _split_row(rows[0][1])
    if header != COLUMNS[heading]:
        problems.append(f"{heading}: columns must be {' | '.join(COLUMNS[heading])}; found {' | '.join(header)}")
        return []
    separator = _split_row(rows[1][1])
    if len(separator) != len(header) or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator):
        problems.append(f"{heading}: line {rows[1][0]} is not a separator row with {len(header)} cells")
    entries = []
    for number, line in rows[2:]:
        cells = _split_row(line)
        if len(cells) != len(header):
            problems.append(f"{heading} line {number}: expected {len(header)} cells, found {len(cells)}")
            continue
        row = dict(zip(header, cells))
        missing = [name for name, value in row.items() if not value]
        if missing:
            problems.append(f"{heading} line {number}: empty cell(s): {', '.join(missing)}")
        date = row[DATE_COLUMN[heading]]
        if not _DATE.fullmatch(date):
            problems.append(f"{heading} line {number}: {DATE_COLUMN[heading]} must be YYYY-MM-DD, found '{date}'")
        else:
            try:
                _dt.date.fromisoformat(date)
            except ValueError:
                problems.append(f"{heading} line {number}: {DATE_COLUMN[heading]} '{date}' is not a real date")
        entry = Entry(heading, number, row)
        sources = [row["Term"]]
        if row["Variants"] and not _is_empty_marker(row["Variants"]):
            sources += [v for v in row["Variants"].split(";") if v.strip()]
        for source in sources:
            for group in name_groups(source):
                group = [name for name in group if name not in entry.names]
                if group:
                    entry.names.extend(group)
                    entry.groups.append(group)
        if not entry.names:
            problems.append(f"{heading} line {number}: term has no usable name")
        entries.append(entry)
    return entries


def _sections(lines: list[str], heading: str) -> list[int]:
    outside = _outside_fences(lines)
    pattern = re.compile(r"^ {0,3}##[ \t]+" + re.escape(heading) + r"(?:[ \t]+#+)?[ \t]*$")
    return [i for i, line in enumerate(lines) if outside[i] and pattern.match(line)]


def _read_notes(lines: list[str], entries: list[Entry], problems: list[str]) -> None:
    """Validate the optional Term notes section and flag entries that have a block."""
    starts = _sections(lines, NOTES)
    if not starts:
        return
    if len(starts) > 1:
        problems.append(f"Expected at most one '## {NOTES}' heading, found {len(starts)}")
        return
    outside = _outside_fences(lines)
    end = next((j for j in range(starts[0] + 1, len(lines)) if outside[j] and _SECTION_HEADING.match(lines[j])), len(lines))
    confirmed = {e.term: e for e in entries if e.table == CONFIRMED}
    near = {normalize(e.term): e for e in entries if e.table == CONFIRMED}
    blocks: list[tuple[int, str, list[int]]] = []
    for i in range(starts[0] + 1, end):
        if not outside[i]:
            continue
        heading = _NOTE_HEADING.match(lines[i])
        if heading:
            blocks.append((i, heading.group(1).strip(), []))
        elif blocks:
            blocks[-1][2].append(i)
    owners: dict[int, int] = {}
    for start, heading, body in blocks:
        where = f"{NOTES} line {start + 1}"
        entry = confirmed.get(heading)
        if entry is None and normalize(heading) in near:
            problems.append(f"{where}: heading '{heading}' must match the Term exactly: '{near[normalize(heading)].term}'")
        elif entry is None:
            problems.append(f"{where}: '{heading}' is not the Term of a Confirmed row")
        elif id(entry) in owners:
            problems.append(f"{where}: second block for '{entry.term}'; the first is at line {owners[id(entry)]}")
        else:
            owners[id(entry)] = start + 1
            entry.notes = True
        seen: dict[str, str] = {}
        items: list[tuple[int, str]] = []
        current = None
        for i in body:
            line = lines[i]
            if not line.strip():
                continue
            m = _NOTE_FIELD.match(line)
            if m and not line[0].isspace():
                name, value = m.group(1).strip(), m.group(2).strip()
                if name not in NOTE_FIELDS:
                    problems.append(f"{NOTES} line {i + 1}: unknown field '{name}'; use {', '.join(NOTE_FIELDS)}")
                elif name in seen:
                    problems.append(f"{NOTES} line {i + 1}: '{name}' appears twice in one block")
                else:
                    seen[name] = value
                current = name
                if name == "Evidence" and value:
                    items.append((i + 1, value))
            elif line[0].isspace():
                # A new list item starts an Evidence item; any other indented
                # line continues the item above it.
                if current == "Evidence":
                    if items and not _LIST_ITEM.match(line):
                        items[-1] = (items[-1][0], items[-1][1] + " " + line.strip())
                    else:
                        items.append((i + 1, line.strip()))
            else:
                problems.append(f"{NOTES} line {i + 1}: expected '- Field: value' or an indented list item")
        if not items:
            problems.append(f"{where}: Evidence needs at least one item with a record link")
        for number, item in items:
            if not _LINK.search(item):
                problems.append(f"{NOTES} line {number}: Evidence item has no Markdown link")
        reviewed = seen.get("Evidence reviewed")
        if reviewed is None:
            problems.append(f"{where}: 'Evidence reviewed: YYYY-MM-DD' is required")
        elif not _DATE.fullmatch(reviewed):
            problems.append(f"{where}: Evidence reviewed must be YYYY-MM-DD, found '{reviewed}'")
        else:
            try:
                date = _dt.date.fromisoformat(reviewed)
            except ValueError:
                problems.append(f"{where}: Evidence reviewed '{reviewed}' is not a real date")
            else:
                if date > latest_today():
                    problems.append(f"{where}: Evidence reviewed '{reviewed}' is in the future")


def latest_today(now: _dt.datetime | None = None) -> _dt.date:
    """The latest calendar date anywhere on Earth (UTC+14). A date after it is
    in the future in every time zone, so validation agrees on any host
    whatever time zone the bank's dates use."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    return (now.astimezone(_dt.timezone.utc) + _dt.timedelta(hours=14)).date()


def load_bank(path: Path) -> list[Entry]:
    """Parse and validate the bank. Raise BankError listing every problem."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise BankError([f"Cannot read bank: {exc}"]) from exc
    lines = text.splitlines()
    problems: list[str] = []
    entries = _read_table(lines, CONFIRMED, problems) + _read_table(lines, NEVER_ADD, problems)
    _read_notes(lines, entries, problems)
    owner: dict[str, Entry] = {}
    for entry in entries:
        for name in entry.names:
            if name in owner and owner[name] is not entry:
                first = owner[name]
                problems.append(
                    f"'{name}' appears in {first.table} line {first.line} ({first.term}) "
                    f"and {entry.table} line {entry.line} ({entry.term})"
                )
            else:
                owner[name] = entry
    if problems:
        raise BankError(problems)
    return entries


def _index(entries: list[Entry]) -> dict[str, Entry]:
    return {name: entry for entry in entries for name in entry.names}


def read_terms(path: Path) -> list[str]:
    terms = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and line not in terms:
            terms.append(line)
    return terms


def match_terms(entries: list[Entry], terms: list[str]) -> list[dict]:
    index = _index(entries)
    results = []
    for term in terms:
        groups = name_groups(term)
        whole = normalize(term)
        hits: list[Entry] = []
        unmatched: list[str] = []
        for group in groups:
            found = []
            for name in group:
                entry = index.get(name)
                if entry is not None and entry not in found:
                    found.append(entry)
            hits.extend(e for e in found if e not in hits)
            if not found and (whole not in group or len(groups) == 1):
                unmatched.append(group[0])
        result = {"term": term, "status": UNBANKED, "bank_term": "", "detail": "", "limits": ""}
        if len(hits) == 1 and not unmatched:
            entry = hits[0]
            result["status"] = entry.table
            result["bank_term"] = entry.term
            if entry.table == CONFIRMED:
                result["detail"] = entry.cells["Allowed phrasing"]
                limits = entry.cells["Limits"]
                result["limits"] = "" if _is_empty_marker(limits) else limits
                if entry.notes:
                    result["notes"] = True
            else:
                result["detail"] = entry.cells["Reason"]
        elif len(hits) > 1:
            result["detail"] = "Conflicting bank rows: " + "; ".join(f"{e.table}: {e.term}" for e in hits)
        elif hits:
            result["detail"] = f"Partial match: '{', '.join(unmatched)}' is not a name of {hits[0].table} row {hits[0].term}"
        result["_entry"] = hits[0] if result["status"] != UNBANKED else None
        results.append(result)
    return results


def _spans(normalized_text: str, name: str) -> list[tuple[int, int]]:
    """Whole-token spans of a normalized name. A space in the name also
    matches a hyphen marker; no span starts or ends next to a marker."""
    if not name:
        return []
    # A marker may also sit inside a token, so a joined form such as "tsql"
    # matches "t-sql" in résumé text.
    inside = f"{_MARK}?"
    body = f"[ {_MARK}]".join(inside.join(re.escape(c) for c in token) for token in name.split(" "))
    edge = f"{_BOUNDARY}{_MARK}"
    pattern = rf"(?<![{edge}])" + body + rf"(?![{edge}])"
    return [m.span() for m in re.finditer(pattern, normalized_text)]


def count_forms(segments: list[str], forms: list[str], others: list[str] = ()) -> dict[str, int]:
    """Count whole-token occurrences of each normalized form across text
    segments (such as PDF pages), never across a segment boundary. Longer
    forms claim their text first, so "microsoft excel" is not also counted
    as "excel". A hit inside a longer name of another bank row, such as "bi"
    inside "power bi", does not count, and neither does a hit on exactly the
    text that another row's name also matches."""
    counts = {form: 0 for form in forms}
    for segment in segments:
        blocked = [span for name in others for span in _spans(segment, name)]
        taken: list[tuple[int, int]] = []
        for form in sorted(forms, key=len, reverse=True):
            for start, end in _spans(segment, form):
                # Inside another row's name, or on exactly the same text as
                # one (ambiguous, as in match): not counted.
                if any(a <= start and end <= b for a, b in blocked):
                    continue
                if all(end <= a or start >= b for a, b in taken):
                    taken.append((start, end))
                    counts[form] += 1
    return counts


def read_pdf(path: Path) -> tuple[list[str], int]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SystemExit("Reading a PDF needs pypdf. Install it with: python -m pip install pypdf") from exc
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return pages, len(reader.pages)


def coverage(entries: list[Entry], terms: list[str], text: str | list[str]) -> list[dict]:
    """Report each term's presence. `text` is one string or a list of
    segments, such as PDF pages, that a match may not span."""
    pieces = [text] if isinstance(text, str) else text
    segments = [normalize(part, "mark") for piece in pieces for part in _TEXT_BREAK.split(clean(piece))]
    results = []
    for matched in match_terms(entries, terms):
        term = matched["term"]
        entry = matched["_entry"]
        if entry is not None:
            # A banked term counts every name of its row. For a Never-add row
            # this finds a claim to remove under any of its names.
            forms = split_names(term)
            forms += [n for n in entry.names if n not in forms]
        if entry is not None and entry.table == CONFIRMED:
            # Allowed phrasing counts too. For an acronym phrasing, count its
            # long form and its whole text, never the bare acronym. Longer
            # forms claim their text first, so "Long Form (ACR)" counts once,
            # as its whole text, and Forms found shows whether the exact
            # allowed wording was placed.
            for phrasing in entry.cells["Allowed phrasing"].split(";"):
                parts = _acronym_parts(phrasing)
                sources = [phrasing] if parts is None else [parts[0], phrasing]
                forms += [k for source in sources for k in _keys(source) if k not in forms]
        elif entry is None:
            # Unbanked: count only the full wording, never a bare acronym
            # that may belong to another term.
            parts = _acronym_parts(term)
            forms = split_names(term) if parts is None else [
                k for source in (parts[0], term) for k in _keys(source)]
        others = [n for e in entries if e is not entry for n in e.names if n not in forms]
        counts = count_forms(segments, forms, others)
        total = sum(counts.values())
        results.append({
            "term": term,
            "bank_status": matched["status"],
            "present": total > 0,
            "count": total,
            "forms": {form: n for form, n in counts.items() if n},
        })
    return results


def _cell(value: str) -> str:
    return value.replace("|", "\\|")


def _print_match(results: list[dict]) -> None:
    print("| Term | Status | Bank term | Allowed phrasing or reason | Limits |")
    print("|---|---|---|---|---|")
    for r in results:
        print(f"| {_cell(r['term'])} | {r['status']} | {_cell(r['bank_term'])} | {_cell(r['detail'])} | {_cell(r['limits'])} |")
    unbanked = [r["term"] for r in results if r["status"] == UNBANKED]
    print(f"\nUnbanked: {len(unbanked)}")
    for term in unbanked:
        print(f"- {term}")


def _print_coverage(results: list[dict], pages: int | None) -> None:
    print("| Term | Bank status | Present | Count | Forms found |")
    print("|---|---|---|---|---|")
    for r in results:
        forms = ", ".join(f"{k} ({v})" for k, v in r["forms"].items())
        print(f"| {_cell(r['term'])} | {r['bank_status']} | {'Yes' if r['present'] else 'No'} | {r['count']} | {_cell(forms)} |")
    if pages is not None:
        print(f"\nPages: {pages}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_validate = sub.add_parser("validate", help="check the bank format")
    p_validate.add_argument("bank", type=Path)
    p_match = sub.add_parser("match", help="label candidate terms Confirmed, Never-add, or Unbanked")
    p_match.add_argument("bank", type=Path)
    p_match.add_argument("--terms", type=Path, required=True)
    p_match.add_argument("--json", action="store_true")
    p_cov = sub.add_parser("coverage", help="count terms in resume text or a PDF")
    p_cov.add_argument("bank", type=Path)
    p_cov.add_argument("--terms", type=Path, required=True)
    source = p_cov.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", type=Path)
    source.add_argument("--pdf", type=Path)
    p_cov.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        entries = load_bank(args.bank)
    except BankError as exc:
        print("Bank validation failed:", file=sys.stderr)
        for problem in exc.problems:
            print(f"- {problem}", file=sys.stderr)
        return 2

    if args.command == "validate":
        confirmed = sum(1 for e in entries if e.table == CONFIRMED)
        notes = sum(1 for e in entries if e.notes)
        extra = f", {notes} Term notes" if notes else ""
        print(f"Bank valid: {confirmed} Confirmed, {len(entries) - confirmed} Never-add{extra}")
        return 0

    terms = read_terms(args.terms)
    if args.command == "match":
        results = match_terms(entries, terms)
        for r in results:
            r.pop("_entry", None)
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            _print_match(results)
        return 0

    pages = None
    if args.pdf:
        text, pages = read_pdf(args.pdf)
    else:
        text = args.text.read_text(encoding="utf-8-sig")
    results = coverage(entries, terms, text)
    if args.json:
        print(json.dumps({"pages": pages, "terms": results}, indent=2))
    else:
        _print_coverage(results, pages)
    return 0


if __name__ == "__main__":
    sys.exit(main())
