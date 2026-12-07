#!/usr/bin/env python3
"""Checks application detail records and audits a filled form's field inventory.

Commands:
  validate RECORDS_DIR
  audit RECORDS_DIR FIELDS_JSON [--submit-date YYYY-MM-DD] [--no-values]

RECORDS_DIR holds one CSV file per tab: Answers, Employment, Education,
References, and Change log. A file is named after its tab ("Answers.csv") or
ends with " - <tab>.csv", the name a spreadsheet download gives it.
FIELDS_JSON is the list of form fields the agent read before handoff.
See references/field-audit.md.

Only the Python standard library is required. Exit codes: 0 when the records
are valid (validate) or no blocking status remains (audit), 1 when a blocking
status remains, 2 when the records or the inventory are malformed.
Problems name tabs, rows, keys, and columns, never cell values.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TABLE_TABS = {
    "Answers": ["Key", "Section", "Field", "Answer", "Type", "Form labels", "Instructions", "Status", "Updated"],
    "Employment": [
        "Key", "Employer", "Title", "Start", "End", "Reason for leaving", "Supervisor", "Supervisor title",
        "Employer address", "Employer phone", "May contact", "Notes", "Status", "Updated",
    ],
    "Education": ["Key", "School", "Degree", "Field", "Start", "End", "Status", "Updated"],
    "References": ["Key", "Name", "Relationship", "Email", "Phone", "Years known", "Notes", "Status", "Updated"],
}
LOG_TAB = "Change log"
LOG_COLUMNS = ["Timestamp", "Tab", "Key", "Column", "Old value", "New value", "Source", "Changed by"]
REQUIRED = {
    "Answers": ["Section", "Field", "Type"],
    "Employment": ["Employer", "Title", "Start"],
    "Education": ["School", "Degree"],
    "References": ["Name"],
}
LOG_REQUIRED = ["Timestamp", "Tab", "Key", "Column", "Source", "Changed by"]
DATE_COLUMNS = {"Employment": ["Start", "End"], "Education": ["Start", "End"]}
EMPLOYER_COLUMNS = ["Employer address", "Employer phone", "May contact"]
UNLOGGED = {"Key"}
TYPES = {"value", "decline", "computed", "rule"}
COMPUTATIONS = {"next-business-day"}
STATUSES = {"current", "retired"}
UNKNOWN = "unknown"
NO_RECORD = "none"  # inventory key: the agent checked the field and no record applies
OPTION_SEP = " | "

# Built-in form labels for table columns. Notes columns are never form fields.
BUILTIN_LABELS = {
    "Employment": {
        "Employer": ["employer", "employer name", "company name"],
        "Title": ["job title", "position title"],
        "Start": ["start date", "date started", "from date"],
        "End": ["end date", "date ended", "to date"],
        "Reason for leaving": ["reason for leaving"],
        "Supervisor": ["supervisor", "supervisor name", "manager name"],
        "Supervisor title": ["supervisor title", "supervisors title", "manager title"],
        "Employer address": ["employer address", "company address"],
        "Employer phone": ["employer phone", "company phone"],
        "May contact": ["may we contact", "can we contact", "ok to contact", "okay to contact", "contact this employer"],
    },
    "Education": {
        "School": ["school", "university", "college", "institution"],
        "Degree": ["degree"],
        "Field": ["field of study", "major", "discipline"],
        "Start": ["start date"],
        "End": ["end date", "graduation date"],
    },
    "References": {
        "Name": ["reference name"],
        "Relationship": ["relationship"],
        "Email": ["reference email"],
        "Phone": ["reference phone"],
        "Years known": ["years known", "how long have you known"],
    },
}

CONTROLS = {"text", "textarea", "select", "radio", "checkbox", "date", "file"}
STATES = {"blank", "filled", "unverified"}
VALUE_CONTROLS = {"text", "textarea", "select", "radio", "date"}  # a filled one has a value
FIELD_KEYS = {"step", "label", "required", "control", "state", "value", "entry", "key"}
BLOCKING = ["FILL", "ASK", "MISMATCH", "UNMAPPED-MATCH", "UNVERIFIED"]
ORDER = BLOCKING + ["REVIEW", "OK"]
DECLINE_PHRASES = [
    "don't wish", "do not wish", "decline", "prefer not", "choose not",
    "not to answer", "not to disclose", "not to say", "don't want", "do not want",
]

_KEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[a-z0-9]+(?:-[a-z0-9]+)*)*$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?$")
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
_DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%b %d %Y"]


class RecordsError(Exception):
    """Raised when the records or the inventory cannot be used."""

    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Row:
    tab: str
    line: int
    cells: dict[str, str]

    @property
    def key(self) -> str:
        return self.cells["Key"]

    @property
    def current(self) -> bool:
        return self.cells.get("Status") == "current"


@dataclass
class Record:
    """One answerable item: an Answers row or one column of a table row."""

    key: str
    tab: str
    type: str
    options: list[str]
    labels: list[str]
    current: bool

    @property
    def has_answer(self) -> bool:
        return self.type in {"rule", "computed"} or bool(self.options)


@dataclass
class Records:
    rows: dict[str, list[Row]]
    log: list[Row]
    items: dict[str, Record] = field(default_factory=dict)


# ---------------------------------------------------------------- dates

def parse_iso(text: str) -> _dt.date | None:
    if not _DATE.match(text):
        return None
    try:
        return _dt.date.fromisoformat(text)
    except ValueError:
        return None


def parse_any_date(text: str) -> _dt.date | None:
    cleaned = re.sub(r"\s+", " ", text.strip())
    for fmt in _DATE_FORMATS:
        try:
            return _dt.datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> _dt.date:
    first = _dt.date(year, month, 1)
    return first + _dt.timedelta(days=(weekday - first.weekday()) % 7, weeks=n - 1)


def _last_weekday(year: int, month: int, weekday: int) -> _dt.date:
    last = _dt.date(year + (month == 12), month % 12 + 1, 1) - _dt.timedelta(days=1)
    return last - _dt.timedelta(days=(last.weekday() - weekday) % 7)


def _observed(day: _dt.date) -> _dt.date:
    if day.weekday() == 5:
        return day - _dt.timedelta(days=1)
    if day.weekday() == 6:
        return day + _dt.timedelta(days=1)
    return day


def federal_holidays(year: int) -> set[_dt.date]:
    """The eleven U.S. federal holidays of a year, on their observed days."""
    fixed = [(1, 1), (6, 19), (7, 4), (11, 11), (12, 25)]
    days = {_observed(_dt.date(year, m, d)) for m, d in fixed}
    days |= {
        _nth_weekday(year, 1, 0, 3),   # Birthday of Martin Luther King, Jr.
        _nth_weekday(year, 2, 0, 3),   # Washington's Birthday
        _last_weekday(year, 5, 0),     # Memorial Day
        _nth_weekday(year, 9, 0, 1),   # Labor Day
        _nth_weekday(year, 10, 0, 2),  # Columbus Day
        _nth_weekday(year, 11, 3, 4),  # Thanksgiving Day
    }
    return days


def next_business_day(day: _dt.date) -> _dt.date:
    holidays = federal_holidays(day.year - 1) | federal_holidays(day.year) | federal_holidays(day.year + 1)
    nxt = day + _dt.timedelta(days=1)
    while nxt.weekday() >= 5 or nxt in holidays:
        nxt += _dt.timedelta(days=1)
    return nxt


def central_today(now: _dt.datetime | None = None) -> _dt.date:
    """Today in America/Chicago. Falls back to the U.S. DST rule without tz data."""
    if now is None:
        try:
            from zoneinfo import ZoneInfo

            return _dt.datetime.now(ZoneInfo("America/Chicago")).date()
        except Exception:
            now = _dt.datetime.now(_dt.timezone.utc)
    utc = now.astimezone(_dt.timezone.utc).replace(tzinfo=None)
    start = _dt.datetime.combine(_nth_weekday(utc.year, 3, 6, 2), _dt.time(8))  # 02:00 CST
    end = _dt.datetime.combine(_nth_weekday(utc.year, 11, 6, 1), _dt.time(7))   # 02:00 CDT
    offset = -5 if start <= utc < end else -6
    return (utc + _dt.timedelta(hours=offset)).date()


# ---------------------------------------------------------------- loading

def _find_tab_file(folder: Path, tab: str) -> Path | None:
    lowered = tab.lower()
    hits = [
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() == ".csv"
        and (p.stem.lower() == lowered or p.stem.lower().endswith(f" - {lowered}"))
    ]
    if len(hits) > 1:
        raise RecordsError([f"{tab}: more than one CSV file matches ({', '.join(sorted(p.name for p in hits))})"])
    return hits[0] if hits else None


def _read_tab(folder: Path, tab: str, columns: list[str], problems: list[str]) -> list[Row]:
    path = _find_tab_file(folder, tab)
    if path is None:
        problems.append(f"{tab}: no CSV file named '{tab}.csv' or ending with ' - {tab}.csv'")
        return []
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            lines = list(csv.reader(handle, strict=True))
    except csv.Error as exc:
        problems.append(f"{tab}: the CSV file is damaged ({exc})")
        return []
    if not lines or [c.strip() for c in lines[0]] != columns:
        problems.append(f"{tab}: header row must be: {', '.join(columns)}")
        return []
    rows = []
    for number, raw in enumerate(lines[1:], start=2):
        cells = [c.strip() for c in raw]
        if not any(cells):
            continue
        if len(cells) > len(columns) and any(cells[len(columns):]):
            problems.append(f"{tab} row {number}: more cells than header columns")
            continue
        cells += [""] * (len(columns) - len(cells))
        rows.append(Row(tab, number, dict(zip(columns, cells))))
    return rows


def split_options(cell: str) -> list[str]:
    if not cell or cell.lower() == UNKNOWN:
        return []
    return [part.strip() for part in cell.split(OPTION_SEP) if part.strip()]


def column_slug(column: str) -> str:
    return column.lower().replace(" ", "-")


def load_records(folder: Path) -> Records:
    folder = Path(folder)
    if not folder.is_dir():
        raise RecordsError([f"records folder not found: {folder}"])
    problems: list[str] = []
    rows = {tab: _read_tab(folder, tab, cols, problems) for tab, cols in TABLE_TABS.items()}
    log = _read_tab(folder, LOG_TAB, LOG_COLUMNS, problems)
    if problems:
        raise RecordsError(problems)

    seen: dict[str, str] = {}
    for tab, tab_rows in rows.items():
        for row in tab_rows:
            where = f"{tab} row {row.line}"
            key = row.key
            if not key:
                problems.append(f"{where}: Key is empty")
                continue
            where += f" ({key})"
            if key == NO_RECORD:
                problems.append(f"{where}: Key '{NO_RECORD}' is reserved for the field inventory")
            elif not _KEY.match(key):
                problems.append(f"{where}: Key must be lowercase, dot-separated kebab-case")
            if key in seen:
                problems.append(f"{where}: duplicate Key, also in {seen[key]}")
            else:
                seen[key] = f"{tab} row {row.line}"
            status = row.cells["Status"]
            if status not in STATUSES:
                problems.append(f"{where}: Status must be 'current' or 'retired'")
            if parse_iso(row.cells["Updated"]) is None:
                problems.append(f"{where}: Updated must be a YYYY-MM-DD date")
            for column in DATE_COLUMNS.get(tab, []):
                value = row.cells[column].split(OPTION_SEP)[0].strip()  # later options hold portal formats
                if value and value.lower() != UNKNOWN and parse_iso(value) is None:
                    problems.append(f"{where}: {column} must start with a YYYY-MM-DD date, or be 'unknown' or empty")
            if tab == "Answers" and row.cells["Type"] not in TYPES:
                problems.append(f"{where}: Type must be one of {', '.join(sorted(TYPES))}")
            if status != "current":
                continue
            for column in REQUIRED[tab]:
                if not row.cells[column]:
                    problems.append(f"{where}: {column} is empty")
            if tab == "Answers":
                kind = row.cells["Type"]
                if kind == "rule" and not row.cells["Instructions"]:
                    problems.append(f"{where}: a rule needs Instructions")
                if kind in TYPES - {"rule"} and not row.cells["Answer"]:
                    problems.append(f"{where}: a current {kind} answer needs Answer")
                if kind == "computed" and row.cells["Answer"] and row.cells["Answer"] not in COMPUTATIONS:
                    problems.append(f"{where}: a computed Answer must be one of {', '.join(sorted(COMPUTATIONS))}")

    employers: dict[str, Row] = {}
    for row in rows["Employment"]:
        if not row.current or not row.cells["Employer"]:
            continue
        name = re.sub(r"\s+", " ", row.cells["Employer"].lower())
        first = employers.setdefault(name, row)
        for column in EMPLOYER_COLUMNS:
            if row.cells[column] != first.cells[column]:
                problems.append(
                    f"Employment row {row.line} ({row.key}): {column} differs from row {first.line} "
                    f"({first.key}) for the same employer"
                )

    problems += _check_log(rows, log)
    if problems:
        raise RecordsError(problems)

    records = Records(rows, log)
    _build_items(records)
    return records


def _check_log(rows: dict[str, list[Row]], log: list[Row]) -> list[str]:
    problems = []
    latest: dict[tuple[str, str, str], tuple[_dt.datetime, int, str]] = {}
    for row in log:
        where = f"{LOG_TAB} row {row.line}"
        missing = [c for c in LOG_REQUIRED if not row.cells[c]]
        if missing:
            problems.append(f"{where}: {', '.join(missing)} empty")
            continue
        stamp = row.cells["Timestamp"]
        if not _TIMESTAMP.match(stamp):
            problems.append(f"{where}: Timestamp must be 'YYYY-MM-DD HH:MM' or 'YYYY-MM-DD HH:MM:SS'")
            continue
        try:
            when = _dt.datetime.fromisoformat(stamp.replace(" ", "T"))
        except ValueError:
            problems.append(f"{where}: Timestamp is not a real date and time")
            continue
        tab, column = row.cells["Tab"], row.cells["Column"]
        if tab not in TABLE_TABS:
            problems.append(f"{where}: Tab must be one of {', '.join(TABLE_TABS)}")
            continue
        if column not in TABLE_TABS[tab] or column in UNLOGGED:
            problems.append(f"{where}: Column '{column}' is not a logged column of {tab}")
            continue
        ident = (tab, row.cells["Key"], column)
        entry = (when, row.line, row.cells["New value"])
        if ident not in latest or entry[:2] > latest[ident][:2]:
            latest[ident] = entry

    keys = {(tab, row.key) for tab, tab_rows in rows.items() for row in tab_rows}
    for tab, key in sorted({(t, k) for t, k, _ in latest}):
        if (tab, key) not in keys:
            problems.append(f"{LOG_TAB}: names {tab} key {key}, which is not in the tab (rows are retired, never deleted)")
    for tab, tab_rows in rows.items():
        for row in tab_rows:
            for column in TABLE_TABS[tab]:
                if column in UNLOGGED:
                    continue
                value = row.cells[column]
                logged = latest.get((tab, row.key, column))
                where = f"{tab} row {row.line} ({row.key}) {column}"
                if logged is None:
                    if value:
                        problems.append(f"{where}: no {LOG_TAB} entry for this value")
                elif logged[2] != value:
                    problems.append(f"{where}: differs from its latest {LOG_TAB} entry")
    return problems


def _build_items(records: Records) -> None:
    def add(item: Record) -> None:
        if item.key in records.items:
            raise RecordsError([f"field key {item.key} is defined twice"])
        records.items[item.key] = item

    for row in records.rows["Answers"]:
        labels = [normalize_label(p) for p in row.cells["Form labels"].split(";")]
        add(Record(row.key, "Answers", row.cells["Type"], split_options(row.cells["Answer"]),
                   [p for p in labels if p], row.current))
    for tab, columns in BUILTIN_LABELS.items():
        for row in records.rows[tab]:
            for column, labels in columns.items():
                add(Record(f"{row.key}.{column_slug(column)}", tab, "value", split_options(row.cells[column]),
                           labels, row.current))


# ---------------------------------------------------------------- audit

def normalize_label(text: str) -> str:
    text = text.translate(_QUOTES).lower().replace("'", "")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def normalize_value(text: str) -> str:
    return " ".join(text.translate(_QUOTES).lower().split())


def is_decline(value: str) -> bool:
    text = normalize_value(value)
    return any(phrase in text for phrase in DECLINE_PHRASES)


def alias_matches(records: Records, label: str) -> list[Record]:
    """Current answered records whose form labels match the label, longest phrase first."""
    padded = f" {normalize_label(label)} "
    best: dict[str, int] = {}
    for item in records.items.values():
        if not item.current or not item.has_answer:
            continue
        lengths = [len(p) for p in item.labels if f" {p} " in padded]
        if lengths:
            best[item.key] = max(lengths)
    if not best:
        return []
    top = max(best.values())
    return [records.items[k] for k in sorted(best) if best[k] == top]


def value_matches(value: str, item: Record, control: str, submit: _dt.date) -> bool:
    if item.type == "computed":
        return parse_any_date(value) == next_business_day(submit)
    norm = normalize_value(value)
    options = [normalize_value(o) for o in item.options]
    if item.type == "decline" and is_decline(value):
        return True
    if norm in options:
        return True
    entered = parse_any_date(value)
    return entered is not None and any(parse_any_date(o) == entered for o in item.options)


def expected_text(item: Record, submit: _dt.date, show_values: bool) -> str:
    if item.type == "decline":
        return "the decline-to-answer option"
    if item.type == "computed":
        return next_business_day(submit).isoformat()
    if item.type == "rule":
        return f"follow rule {item.key}"
    return OPTION_SEP.join(item.options) if show_values else "the recorded answer"


def load_inventory(path: Path, records: Records) -> list[dict]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecordsError([f"inventory: {exc}"]) from exc
    if not isinstance(data, list) or not data:
        raise RecordsError(["inventory: must be a non-empty JSON list of field objects"])
    problems = []
    for index, item in enumerate(data, start=1):
        where = f"inventory field {index}"
        if not isinstance(item, dict) or set(item) != FIELD_KEYS:
            problems.append(f"{where}: needs exactly the keys {', '.join(sorted(FIELD_KEYS))}")
            continue
        for name in ("step", "label", "value"):
            if not isinstance(item[name], str):
                problems.append(f"{where}: {name} must be a string")
        if not isinstance(item["required"], bool):
            problems.append(f"{where}: required must be true or false")
        if not isinstance(item["control"], str) or item["control"] not in CONTROLS:
            problems.append(f"{where}: control must be one of {', '.join(sorted(CONTROLS))}")
        if not isinstance(item["state"], str) or item["state"] not in STATES:
            problems.append(f"{where}: state must be one of {', '.join(sorted(STATES))}")
        elif (item["state"] == "filled" and isinstance(item["control"], str) and item["control"] in VALUE_CONTROLS
              and isinstance(item["value"], str) and not item["value"].strip()):
            problems.append(f"{where}: a filled {item['control']} field needs its value")
        if item["entry"] is not None and (not isinstance(item["entry"], int) or isinstance(item["entry"], bool)):
            problems.append(f"{where}: entry must be a whole number or null")
        key = item["key"]
        if key is not None and key != NO_RECORD and (not isinstance(key, str) or key not in records.items):
            problems.append(f"{where}: key {key!r} names no Answers row or table column")
            continue
        target = records.items.get(key) if key not in (None, NO_RECORD) else None
        if target is not None and target.tab != "Answers" and item["entry"] is None:
            problems.append(f"{where}: a {target.tab} field needs its entry number, 1 for a single entry")
        if (target is not None and target.current and target.type == "value" and target.has_answer
                and item["control"] == "checkbox" and item["state"] != "unverified"
                and isinstance(item["value"], str) and not item["value"].strip()):
            problems.append(f"{where}: a checkbox mapped to a value needs the answer its state gives, such as Yes or No")
    if not problems:
        problems += _check_entries(records, data)
    if problems:
        raise RecordsError(problems)
    return data


def _check_entries(records: Records, data: list[dict]) -> list[str]:
    """Fields of one repeated entry that map to a table tab must name one row of it."""
    rows: dict[tuple[str, int], set[str]] = {}
    for item in data:
        target = records.items.get(item["key"]) if item["key"] not in (None, NO_RECORD) else None
        if target is None or target.tab == "Answers" or item["entry"] is None:
            continue
        rows.setdefault((target.tab, item["entry"]), set()).add(target.key.rsplit(".", 1)[0])
    problems = [
        f"inventory entry {entry}: {tab} fields map to more than one row ({', '.join(sorted(keys))}); "
        "map every field of an entry to the row shown in that entry"
        for (tab, entry), keys in sorted(rows.items()) if len(keys) > 1
    ]
    entries_by_row: dict[tuple[str, str], set[int]] = {}
    for (tab, entry), keys in rows.items():
        for key in keys:
            entries_by_row.setdefault((tab, key), set()).add(entry)
    problems += [
        f"inventory: {tab} row {key} is mapped in entries {', '.join(map(str, sorted(entries)))}; "
        "each entry shows its own row"
        for (tab, key), entries in sorted(entries_by_row.items()) if len(entries) > 1
    ]
    return problems


def audit_field(records: Records, item: dict, submit: _dt.date, show_values: bool) -> tuple[str, str]:
    no_record = item["key"] == NO_RECORD
    mapped = records.items.get(item["key"]) if item["key"] and not no_record else None
    retired = mapped is not None and not mapped.current
    current = mapped if mapped is not None and mapped.current else None
    aliases = alias_matches(records, item["label"]) if (mapped is None and not no_record) or retired else []
    if current is not None:
        answer = current if current.has_answer else None
    else:
        answer = aliases[0] if aliases else None
    alias_note = f"label matches {', '.join(a.key for a in aliases)}" if aliases else ""
    blank = item["state"] == "blank"

    if item["state"] == "unverified":
        return "UNVERIFIED", "check the field on its original step"
    if (item["control"] == "checkbox" and current is not None and current.type == "value"
            and current.has_answer and item["value"].strip()):
        # The value is the answer the box's state gives, so an inverted box is compared correctly.
        if blank and item["required"]:
            return "ASK", "a required box is unchecked"
        if value_matches(item["value"], current, item["control"], submit):
            return "OK", ""
        return "MISMATCH", f"expected {expected_text(current, submit, show_values)}"
    if (item["control"] == "checkbox" and current is not None and current.type == "rule" and item["value"].strip()
            and not (blank and item["required"])):
        # The agent recorded the choice it made under the rule, checked or deliberately unchecked.
        return "REVIEW", f"check the choice against rule {current.key}"
    if blank and answer is not None:
        if answer is not current:
            # An alias is only a backstop, so it never suggests a value.
            return "FILL", f"{alias_note}; map it to the record by meaning, or to none, then rerun"
        expected = expected_text(answer, submit, show_values)
        if answer.type == "rule":
            return "FILL", f"{expected}; if it says to pause, leave the field blank and ask the user"
        return "FILL", f"enter {expected}"
    if blank and item["required"]:
        return "ASK", "required, and no recorded answer"
    if retired:
        return "UNMAPPED-MATCH", f"key {mapped.key} is retired" + (f"; {alias_note}" if alias_note else "")
    if not blank and mapped is None and aliases:
        return "UNMAPPED-MATCH", f"{alias_note}; set the key"
    if not blank and current is not None and current.has_answer and current.type != "rule":
        if not value_matches(item["value"], current, item["control"], submit):
            return "MISMATCH", f"expected {expected_text(current, submit, show_values)}"
    if not blank and current is not None and current.type == "rule":
        return "REVIEW", f"check the choice against rule {current.key}"
    return "OK", ""


def run_audit(records: Records, fields: list[dict], submit: _dt.date, show_values: bool = True) -> list[dict]:
    results = []
    for item in fields:
        status, detail = audit_field(records, item, submit, show_values)
        results.append({**item, "status": status, "detail": detail})
    return results


def _cell(text) -> str:
    # Form labels come from employer pages, so no line break may forge a report row.
    return "" if text is None else " ".join(str(text).replace("|", "\\|").splitlines())


def format_report(results: list[dict], submit: _dt.date) -> str:
    lines = [
        f"Submit date assumed: {submit.isoformat()} (next business day: {next_business_day(submit).isoformat()})",
        "",
        "| # | Step | Entry | Label | Required | Key | Status | Detail |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for number, r in enumerate(results, start=1):
        lines.append(
            f"| {number} | {_cell(r['step'])} | {_cell(r['entry'])} | {_cell(r['label'])} | "
            f"{'yes' if r['required'] else 'no'} | {_cell(r['key'])} | {r['status']} | {_cell(r['detail'])} |"
        )
    counts = {s: sum(1 for r in results if r["status"] == s) for s in ORDER}
    blocking = sum(counts[s] for s in BLOCKING)
    lines += ["", "Counts: " + ", ".join(f"{s} {counts[s]}" for s in ORDER)]
    lines.append(f"Result: {'BLOCKED' if blocking else 'CLEAR'} ({blocking} blocking)")
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI

def _date_arg(text: str) -> _dt.date:
    day = parse_iso(text)
    if day is None:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD")
    return day


def _print_problems(title: str, problems: list[str]) -> None:
    print(title, file=sys.stderr)
    for problem in problems:
        print(f"- {problem}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_validate = sub.add_parser("validate", help="check the record CSVs against the schema and the change log")
    p_validate.add_argument("records", type=Path)
    p_audit = sub.add_parser("audit", help="give each inventoried form field one status")
    p_audit.add_argument("records", type=Path)
    p_audit.add_argument("fields", type=Path)
    p_audit.add_argument("--submit-date", type=_date_arg, help="YYYY-MM-DD; default is today in America/Chicago")
    p_audit.add_argument("--no-values", action="store_true", help="omit recorded values from the Detail column")
    args = parser.parse_args(argv)

    try:
        records = load_records(args.records)
    except RecordsError as exc:
        _print_problems("Records validation failed:", exc.problems)
        return 2

    if args.command == "validate":
        answers = records.rows["Answers"]
        current = sum(1 for r in answers if r.current)
        print(
            f"Records valid: {current} current answers ({len(answers) - current} retired), "
            f"{len(records.rows['Employment'])} employment, {len(records.rows['Education'])} education, "
            f"{len(records.rows['References'])} references, {len(records.log)} change log entries"
        )
        return 0

    try:
        fields = load_inventory(args.fields, records)
    except RecordsError as exc:
        _print_problems("Inventory check failed:", exc.problems)
        return 2
    submit = args.submit_date or central_today()
    results = run_audit(records, fields, submit, show_values=not args.no_values)
    print(format_report(results, submit))
    return 1 if any(r["status"] in BLOCKING for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
