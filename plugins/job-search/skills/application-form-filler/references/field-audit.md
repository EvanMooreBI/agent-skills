# Field audit

Use this reference when the user keeps application answers in a structured records sheet and you fill application forms from it. It defines the records format, the field inventory you write before handoff, the statuses the audit gives, and the checks for every write to the records.

`scripts/field_audit.py` in this skill does the checking. Code does it because a model can skip a field, misread a decline as a blank, or report a match that is not there. Run it whenever a shell with Python 3.10 or later is available. It needs only the standard library.

## Records format

The records are one spreadsheet with five tabs. Each tab has a fixed header row in this order:

| Tab | Columns |
|---|---|
| `Answers` | Key, Section, Field, Answer, Type, Form labels, Instructions, Status, Updated |
| `Employment` | Key, Employer, Title, Start, End, Reason for leaving, Supervisor, Supervisor title, Employer address, Employer phone, May contact, Notes, Status, Updated |
| `Education` | Key, School, Degree, Field, Start, End, Status, Updated |
| `References` | Key, Name, Relationship, Email, Phone, Years known, Notes, Status, Updated |
| `Change log` | Timestamp, Tab, Key, Column, Old value, New value, Source, Changed by |

- **Keys** are lowercase, dot-separated, and kebab-case, such as `contact.phone` or `employment.example-analyst`. A key is unique across all four keyed tabs.
- **Status** is `current` or `retired`. Rows are retired, never deleted. Only current rows count in the audit.
- **Updated** is a `YYYY-MM-DD` date. Start and End are `YYYY-MM-DD`, `unknown`, or empty. A date cell may add portal formats as later options, such as `2024-06-10 | 06/2024`.
- **Required cells** on a current row: Section, Field, and Type in `Answers`; Employer, Title, and Start in `Employment`; School and Degree in `Education`; Name in `References`. A current non-rule answer needs Answer. A rule needs Instructions and may leave Answer empty.
- **`unknown`** in any cell marks a value the user does not have. The audit treats it as no answer.
- **Accepted options:** any answer cell can list options separated by ` | `, preferred first, such as `No | No, please do not contact this employer`. A form value matches when it equals any option after normalization.
- **Type:**
  - `value` is entered as written.
  - `decline` selects the form's decline-to-answer option. A decline is never left blank.
  - `computed` is derived at fill time. The only computation is `next-business-day`: the next business day in America/Chicago after the submit date, skipping weekends and the eleven U.S. federal holidays on their observed days.
  - `rule` is a standing decision written in Instructions, with its pause conditions.
- **Form labels** are semicolon-separated phrases, such as `phone; phone number`. They are the aliases the audit matches against form labels. The table tabs have built-in labels per column, such as "may we contact" for May contact.
- **Employer columns:** Employer address, Employer phone, and May contact repeat on each position row of one employer, and must agree. May contact is per employer.
- **Change log** is append-only. Every write to another tab appends one row per changed cell. Old value is empty for a new row. Timestamp is `YYYY-MM-DD HH:MM` or `YYYY-MM-DD HH:MM:SS`, in America/Chicago. Source names the user's message and the run.

### Log integrity

`validate` compares every cell of every keyed row, current or retired, with the latest `Change log` entry for that tab, key, and column. Only Key is not logged. The latest entry is the one with the latest Timestamp; on a tie, the later row in the file wins. It fails when:

- a non-empty cell has no log entry,
- a cell differs from its latest logged New value, or
- the log names a key that is no longer in its tab, which means a row was deleted.

So an import logs every non-empty cell as a new value, and an edit made without a log row shows on the next run.

## Field inventory

Before handoff, list every visible field on every step, required and optional, in `fields.json`:

```json
[
  {"step": "Voluntary disclosures", "label": "Disability status", "required": false,
   "control": "radio", "state": "blank", "value": "", "entry": null,
   "key": "eeo.disability"}
]
```

- `control` is `text`, `textarea`, `select`, `radio`, `checkbox`, `date`, or `file`.
- `state` is `blank`, `filled`, or `unverified`. A select placeholder, a radio group with nothing selected, and an unchecked checkbox are `blank`. Use `unverified` for a field you could not check on its step.
- `value` is the entered text or the selected option's label, or `""`. For a checkbox mapped to a value record, `value` is the answer the box's current state gives, in the record's terms, such as `Yes` or `No`. A "Do not contact this employer" box left unchecked gives `Yes`. A required box left unchecked gives `ASK`. For a checkbox mapped to a rule, `value` is the choice you made under the rule, such as `No` for an opt-in you deliberately left unchecked; the audit then gives `REVIEW`. A required box left unchecked still blocks. An `unverified` checkbox may leave `value` empty.
- `entry` is the repeated-section index, such as `2` for the second employer, or `null`. A field mapped to the `Employment`, `Education`, or `References` tab needs an entry, `1` for a section that appears once. Number the entries of one tab across the whole form, so separate Current and Previous employment sections give entries `1` and `2`.
- `key` is the record you mapped by meaning, or `null` when nothing fits. Use `"none"` after you checked an alias match and no record applies, such as a "Spouse's last name" field that matches the applicant's last-name label. The audit then skips alias matching for that field. For a table tab, the key is `<row key>.<column>`, with the column in lowercase kebab-case: `employment.example-analyst.may-contact`. Take the row key from the employer and title shown in that entry, never from the entry's position. All fields of one entry that map to a table tab must name the same row, and one row cannot appear in two entries, or the audit rejects the inventory.
Map each field by meaning first. The alias match is a backstop that catches a field you left unmapped. It never replaces your mapping.

## Commands

```text
python scripts/field_audit.py validate RECORDS_DIR
python scripts/field_audit.py audit RECORDS_DIR fields.json [--submit-date YYYY-MM-DD] [--no-values]
```

- `RECORDS_DIR` holds one CSV file per tab, named `<Tab>.csv` or ending with ` - <Tab>.csv`, the name a spreadsheet download gives it. Export the tabs into a temporary folder for each run and delete it afterwards.
- `validate` exits 0 and prints the row counts, or exits 2 and lists every problem, including a damaged CSV file. Problems name tabs, rows, keys, and columns, never cell values.
- `audit` validates the records first, then prints a Markdown table with one status per field, the submit date it assumed, and the counts. `--submit-date` defaults to today in America/Chicago. `--no-values` replaces recorded values with "the recorded answer", for evidence you save. It exits 1 while a blocking status remains, 0 when none remains, and 2 for malformed records or inventory, including an empty one.

When no shell is available, or the script is not installed, read the records and complete the same table by hand. Label it "unvalidated" and make no writes to the records.

## Statuses

The audit gives each field the first status that applies:

| Order | Status | When | Blocks handoff |
|---|---|---|---|
| 1 | `UNVERIFIED` | The field's state is `unverified`. | Yes |
| 2 | `FILL` | A blank field has an answer, mapped or alias-matched, including a rule. | Yes |
| 3 | `ASK` | A required blank field has no answer. | Yes |
| 4 | `UNMAPPED-MATCH` | The key points to a retired row, or an unmapped filled field matches an alias. | Yes |
| 5 | `MISMATCH` | A filled field's value matches none of its record's accepted options. | Yes |
| 6 | `REVIEW` | A filled field is mapped to a rule. Check the choice against the rule's Instructions. | No |
| 7 | `OK` | Anything else, such as a matching value or an optional blank field with no answer. | No |

- Matching lowercases the value, trims and collapses spaces, and compares dates by calendar day. Dates may be written `2026-01-05`, `01/05/2026`, or `January 5, 2026`.
- A decline answer accepts an option that contains a decline phrase, such as "don't wish", "do not wish", "decline", "prefer not", or "choose not". The phrase check is a backstop: confirm on the form that the option declines the question itself.
- When a portal words an answer differently, add the wording to the record's accepted options under the write checks.
- A checkbox mapped to a value record is compared by its `value`, whether checked or not, so an inverted box is checked correctly.
- An answer of `unknown` counts as no answer for every type, including `decline`. A `computed` row is the exception: its Answer must name a computation.
- A filled `text`, `textarea`, `select`, `radio`, or `date` field must carry its value. The audit rejects the inventory otherwise.
- When several records match a label, the longest matching phrase wins, and the detail lists every tie. An alias match never suggests a value: map the field to its record by meaning, or to `none`, and rerun.
- A filled field mapped to a record with no answer gives `OK`. Proofread it on the live form.

Fix every `FILL`, `MISMATCH`, and `UNMAPPED-MATCH`, then run the audit again. A remaining `ASK` or `UNVERIFIED` makes the application wait for the user, with each field listed. It is never a ready draft. A `FILL` on a rule whose Instructions say to pause stays blank: report it as Asked the user, and the application waits for the user.

### Handoff wording

The handoff's **Field audit** section gives each field one of these statuses:

| Handoff status | Audit status and record |
|---|---|
| Matched | `OK` on a record with a recorded answer, or `REVIEW` on a rule |
| Declined per records | `OK` on a `decline` record whose decline option is selected |
| Computed | `OK` on a `computed` record; state the submit date it assumes |
| Asked the user | `ASK` |
| Left blank (no answer) | `OK` on an optional blank field with no answer |
| Proofread (no record) | `OK` on a filled field with no record or with a record that has no answer, such as a job-specific answer or an attachment; proofread it on the live form |
| Unverified | `UNVERIFIED` |

## Write checks

Write to the records only when the workspace gives you write access to them. Without it, list each proposed change under **Proposed record updates** in the final report and write nothing.

When the user gives a new answer during a run, record it in their words as a reusable row. Every write to the records follows four checks:

1. **Confirm first.** Show each proposed change as one line: `key · field · old → new · form labels`. Write only after the user says yes. Several changes can share one question.
2. **Log integrity.** Append a `Change log` row for every changed cell. `validate` fails on an unlogged or mismatched value.
3. **Readback.** After writing, export the tabs again, run `validate`, and check that each written row matches the confirmed line exactly. Write only the confirmed rows and their log rows. Never delete a row.
4. **Report.** The run's final report has a **Record updates made** section that lists each change with its log timestamp, or says `None`.

On your own initiative, you may only propose a new `Answers` row or an added form label. A change to an existing answer, a rule, or the `Employment`, `Education`, or `References` tabs needs the user's explicit instruction, and it still goes through the four checks.

These steps stay with you, not the script: mapping fields by meaning, reading each step of the form, judging a notice against a rule, the question to the user, and the writes to the records.
