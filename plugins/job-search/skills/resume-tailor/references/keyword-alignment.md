# Keyword alignment

Use this procedure whenever you tailor a résumé to a posting. It makes sure the résumé carries the searchable terms that the posting values and that the user's evidence supports, and nothing else. A keyword bank remembers each term decision, so the user is asked about a term only once.

## Why exact terms matter

- In a February–March 2025 survey of 384 recruiters ([Jobscan](https://www.jobscan.co/state-of-the-job-search)), 99.7% said they filter applicants in their applicant tracking system, 76.4% filter on skills, and 55.3% on job title. Recruiters search for the posting's own words.
- In a November 2025 study of 25 recruiters ([Enhancv, via IT Brief](https://itbrief.co.uk/story/study-reveals-ats-rarely-auto-rejects-cvs-debunks-75-myth)), 92% said their system does not auto-reject on résumé content. Knockout questions, such as work authorization or location, cause most automatic rejections. The often-quoted claim that three quarters of résumés are auto-rejected traces to an unsourced 2012 sales pitch; do not repeat it.
- A November 2026 count of 2,000 Business Analyst postings ([Scoutify](https://scoutify.com/jobs/business-analyst/skills/)) found that even the most common skill appeared in only 27% of postings. No static keyword list covers every posting.
- Hidden text and injected instructions can move AI screening rankings, and screening vendors now detect them ([ACL Findings 2026](https://aclanthology.org/2026.findings-acl.142/); [Duke Pratt on USENIX Security 2026](https://pratt.duke.edu/news/thwarting-prompt-injection/)). Never use hidden, white, or tiny text.

The recruiter studies were run by vendors that sell résumé tools. Treat their percentages as rough signals. There is no reliable match-percentage target, so do not compute or promise one.

## Inputs

- The posting text.
- The selected résumé's current text.
- The user's keyword bank, if the workspace routes to one. Without a bank, start one: save the two empty tables from the format below as a Markdown page. The script accepts empty tables, so every valuable term comes back Unbanked and the user's answers fill the bank. Without separate bank-write authority, keep the bank and answers in session scratch space. A copy selection alone does not authorize persistent bank or factual record changes.
- The user's routed factual records. The user's explicit corrections come first, then the owning records. A record's restriction outranks a bank entry. When they disagree, follow the record and ask the user.
- The fit decision for the posting, from a saved posting review or your own fit assessment. It governs the summary title (step 5).

## Keyword bank format

The bank is one Markdown page with two tables under fixed headings. Keep the headings and column order exactly as shown.

```markdown
## Confirmed

| Term | Variants | Allowed phrasing | Limits | Evidence | Added |
|---|---|---|---|---|---|
| User Acceptance Testing | UAT | User Acceptance Testing (UAT) | None | Link to the owning record | 2026-01-15 |

## Never-add

| Term | Variants | Reason | Source date | Posting |
|---|---|---|---|---|
| Example Tool | None | User has not used it | 2026-01-15 | Example posting |
```

- Separate variants with semicolons. Write `None` when there are no variants, no limits, or no posting.
- A term or variant appears in only one row across both tables.
- Dates use `YYYY-MM-DD`.
- Evidence is a link to the owning record, or the user's direct answer with its date and posting. List the most recent and most comprehensive record first.
- Only the user moves a term between tables.

### Term notes (optional)

A Confirmed term that needs more than one cell can have a block in an optional `## Term notes` section after the two tables. The block holds links, not restated facts, so every fact stays in its owning record and one record edit keeps the link current.

```markdown
## Term notes

### User Acceptance Testing

- Conditions: Stakeholder UAT on delivered tools; no formal test-management tool.
- Evidence:
  1. [Delivery record](records/delivery.md): main bullet example.
  2. [Project record](records/project.md): interview example.
- Evidence reviewed: 2026-01-15
```

- The heading is the exact Term of one Confirmed row, with at most one block per row.
- `Conditions` (optional) says when the term is defensible and what the evidence does not support. It only narrows. The user's explicit corrections and the row's Limits come first, then the owning records, then Conditions.
- `Evidence` lists owning-record links, most recent and most comprehensive first, each with a short note on what it is used for.
- `Evidence reviewed` is required. It is the date on which whoever wrote or last updated the block scanned every routed owning record and listed every relevant one. Usable evidence must already be in a record or a direct user answer, so the scan makes the list complete as of that date.

To use a block, read every linked record before using its claim. Look for additional evidence only in records added or changed on or after the reviewed date. If you cannot read the records' history, scan all routed records. After a rescan, update the list and the date.

## Keyword script

`scripts/keyword_bank.py` in this skill does the bookkeeping: bank format checks, lookup, de-duplication, presence counts, and PDF page counts. Code does these steps because a model can silently miscount or report a match that is not there. Run it whenever a shell with Python 3.10 or later is available. Reading a PDF also needs `pypdf`.

```text
python scripts/keyword_bank.py validate BANK
python scripts/keyword_bank.py match BANK --terms TERMS.txt --json
python scripts/keyword_bank.py coverage BANK --terms TERMS.txt --text RESUME.txt
python scripts/keyword_bank.py coverage BANK --terms TERMS.txt --pdf RESUME.pdf
```

- `TERMS.txt` holds one candidate term per line. Lines starting with `#` are ignored.
- `match` validates the bank first, then labels each term Confirmed (with allowed phrasing and limits), Never-add (with the reason), or Unbanked. It adds `"notes": true` to a term that has a Term notes block. Use `--json`, because the table output does not show that flag.
- Matching is exact after normalization: Unicode compatibility forms (PDF ligatures such as "ﬂ" become "fl"), case, `&` and "and", punctuation, spacing, soft hyphens, and a parenthesized acronym such as "Business Intelligence (BI)". An in-word hyphen matches both forms: "Data-Quality" matches "Data Quality" and "T-SQL" matches "TSQL". In résumé text, a hyphen never splits a compound, so "non-Agile" does not count as "Agile". There is no fuzzy matching. "NoSQL" does not match "SQL". A term whose equivalence is uncertain stays Unbanked and gets asked about, because a wrong match could put an unsupported claim on a résumé.
- `validate` exits with code 2 and lists every problem when the bank is malformed, including the Term notes section. Never save a bank that fails validation.
- `coverage` counts a Never-add term under every name of its row, so a claim to remove is found under any of its names.
- `coverage` counts an acronym-bearing allowed phrasing, such as "User Acceptance Testing (UAT)", once as its whole text, so Forms found shows whether the exact wording was placed. It never counts the bare acronym for that phrasing.
- Add `--json` to `coverage` for machine-readable output.

When no shell is available, or the script is not installed with this skill, follow the same steps by hand. Label the result "unvalidated" and do not write to the bank.

These steps stay with you, not the script: extracting terms, judging value, recruiter definitions, wording and placement, the question to the user, and document edits.

## Procedure

### 1. Extract

List the posting's terms with their source: job title, required qualifications, preferred qualifications, or responsibilities. Count how often each term appears in the responsibilities. Split bundled terms: "SQL/Python" becomes "SQL" and "Python".

Job titles are role-experience requirements, not keywords. This covers the posting's own title and alternate titles in its qualifications, such as "experience as a Business Analyst or Systems Analyst". They belong to the fit decision, and step 5 governs the summary title. Keep them in the term list so `coverage` reports them, but do not grade, ask about, or place them as keywords.

### 2. Normalize

Write each term in its canonical form. Pair each acronym with its long form, such as "User Acceptance Testing (UAT)". If the acronym already belongs to a different bank row, such as "BI" for Business Intelligence when the posting means Bodily Injury, write the long form alone. The script treats a term whose long form and acronym point to different rows, or only partly match, as Unbanked.

### 3. Grade

Run `match` on the term list. For each Unbanked term, decide whether it is **valuable**. A term is valuable when both conditions hold:

- It appears in the job title, in the required or preferred qualifications, or two or more times in the responsibilities.
- It is a hard skill, tool, method or framework, deliverable type, domain term, or certification.

Generic soft skills and filler phrases, such as "team player" or "fast-paced environment", are not valuable. Show soft skills through bullets instead of listing them.

Then run the bank update below for the valuable Unbanked terms.

### 4. Prioritize

- **P1:** every valuable term in the job title or the required qualifications, including certifications, domain terms, and deliverable types.
- **P2:** every other valuable term: in the preferred qualifications or repeated in the responsibilities.
- **P3:** soft skills, shown through bullets rather than listed.
- **Title:** a job title from step 1. It is never graded. A hard skill inside a title, such as "Salesforce" in "Salesforce Business Analyst", is a separate term, graded like any other.
- **Other:** every remaining term, such as a hard skill named once in the responsibilities or repeated filler. It is listed for `coverage` but is not valuable, so it is never asked about.

### 5. Place

Only Confirmed terms can be placed. Never place a Never-add or unanswered term. When `coverage` finds one on the résumé under any of its names, the Removal rule below applies. Before placing a term that `match` flags with `"notes": true`, read its Term notes block and its linked records, and keep within its Conditions.

- **Title.** When the posting's fit decision is to apply, the summary may open with the posting's exact job title. Look the title up in the bank, but never ask about it. If the title matches, partly matches, or conflicts with a Never-add row, it is barred. Held job titles never change. A target-role list or job-search strategy is never evidence of a title or skill.
- **Skills.** Use the posting's exact phrasing within the term's allowed phrasing and limits.
- **Bullets.** Put each P1 term in at least one bullet that shows the evidence behind it, where a supported bullet exists. Do not invent a new achievement to carry a keyword.
- **Voice.** Write After text in the résumé's existing voice, tense, and person. If the résumé uses no personal pronouns, such as "I" or "my", add none. Put a term into wording that shows the work behind it. Do not add a sentence that only names terms or restates their limits.
- **Acronyms.** Write the long form with the acronym once, such as "User Acceptance Testing (UAT)". Later mentions can use either.
- **Repetition.** Use a term about three times at most. More reads as stuffing.
- **Visibility.** Every term is visible body text. No hidden, white, or tiny text, and no keyword lists in headers, footers, or metadata.

- **Removal.** A Never-add term that is already on the résumé gets a Before / After row that removes it, unless its Never-add reason allows that use. Check `coverage` Forms found for every Never-add term: any hit, including a variant alone such as "K8s", triggers this check, whatever the term's status.

### 6. Verify

- Run `coverage` on the résumé text and build the **Keyword coverage** table below from its output. A status that contradicts `coverage` is an error.
- Apply the proposed edits to a scratch copy of the résumé text and run `coverage` on it. No proposed term may appear more than three times, and no removed term may remain. Also run `coverage` on each After row's own text: it must show the term that row proposes.
- Check each After row against the owning record it cites. Do not rename an artifact or imply a prior state that the record contradicts. Also check it against the Voice rule.
- For a saved copy rerun `coverage` on the actual readback. Reconcile all intended placements, removals, variants and permitted exceptions against the approved edits. Report the final results and any remaining gaps.
- At the separately authorized export stage, run `coverage` with `--pdf` on the real PDF. Until then report PDF checks pending. Every Present term that the approved edits keep, and every Proposed term in an applied edit, must be in the extracted text. A removed term must be absent, and the page count must be unchanged.
- Every supported P1 term must be Present or Proposed. Explain each P1 gap.

### 7. Record

Keep the coverage table and the bank changes with the tailoring notes for interview preparation.

## Bank update

During tailoring, ask the user about every valuable Unbanked term in **one grouped question**, ordered by priority. Combine it with any other open questions for the same posting. For each term, give:

- what the term means to a recruiter, in one plain sentence;
- the closest existing evidence, or "none found". Take evidence only from owning records of the user's actual work and from the user's direct answers, most recent and most comprehensive first. A target-role list, job-search strategy, or other planning page is never evidence;
- the options **Applies**, **Applies with limits** (the user states the limits), and **Doesn't apply**.

Example:

```markdown
This posting values 2 terms that your keyword bank does not cover yet:

1. **Requirements Traceability (P1, required).** Recruiters expect you to link each requirement to its design, test, and sign-off so nothing is dropped. Closest evidence: a project record mentions a requirements checklist.
   Applies / Applies with limits (state them) / Doesn't apply
2. **Visio (P2, preferred).** Microsoft's diagramming tool for process maps and flowcharts. Closest evidence: none found.
   Applies / Applies with limits (state them) / Doesn't apply
```

Record each answer:

| Answer | Table | Fill in |
|---|---|---|
| Applies | Confirmed | Allowed phrasing; Limits `None`; Evidence: the user, the date, and the posting; Added: today |
| Applies with limits | Confirmed | The same, with the user's limits in their own words |
| Doesn't apply | Never-add | Reason: the user's answer; Source date: today; Posting |

- A term the user does not answer stays unbanked and unused. Never infer an answer.
- Each numbered item needs one of the three options. A reply in any other form gets one follow-up question, and nothing is written for that item until it is resolved. Examples are "keep" and notes that name no item.
- Record limits only in the user's own words. Never write a limit yourself.
- A stated limit that contradicts its term gets a follow-up. An example is "no formal method was used" for a methodology term. Ask whether the answer is really "Doesn't apply".
- When the closest evidence is "none found", or only an adjacent tool or practice, an Applies or Applies with limits answer gets a follow-up. Ask where and how the user used the term.
- Every follow-up above holds the write: record nothing for that item until the user's reply resolves it.
- Never ask again about a term already in Never-add.
- When the user's answer adds a fact about their experience, also record it in the owning factual record if the workspace says to. If you cannot write that record, list the fact under **Record updates** in your output so someone who can write it does so.
- Record a term without an acronym that another row already owns, so the bank stays valid and the same posting term matches next time.
- Run `validate` on the updated bank. Save the bank only with separate authority and successful validation. Save only the bank file in that change.

## Keyword coverage table

Include this table in the tailoring output.

```markdown
| Term | Priority | Posting source | Status | Evidence |
|---|---|---|---|---|
| User Acceptance Testing (UAT) | P1 | Required | Present | Delivery record |
| Requirements Traceability | P1 | Required | Proposed in row 3 | User, 2026-01-15 |
| Example Tool | P2 | Preferred | Gap: Never-add | Bank |
| Test Plans | Other | Responsibilities (1x) | Gap: Not graded | Named once; not asked |
```

- **Priority:** P1, P2, P3, Title, or Other, from step 4.
- **Status:** Present, Proposed in row N (the row of the proposed résumé changes), or Gap with one of these reasons:
  - **Never-add:** the bank's Never-add table holds the term, or the Title rule bars the title because it partly matches or conflicts with a Never-add row. This reason takes precedence over the others.
  - **Unanswered:** a valuable Unbanked term the user has not answered yet.
  - **Not graded:** an Unbanked P3, Title, or Other term, which is never asked about. For a P3 soft skill, name in Evidence the bullets that show it, if any.
  - **No supported placement:** a Confirmed term that no permitted place on the résumé (a bullet, the summary, or the skills section, within the term's limits) can carry without inventing an achievement.
  - **Not placed:** a Confirmed term other than P1 that a permitted place could carry, but that is left out by choice, such as to stay within the page. Give the reason in Evidence. A P1 term is never Not placed.

  Present means the posting's wording or the term's allowed phrasing appears, whatever the term's bank status; take it from `coverage`. Present never authorizes new placement. A variant alone is a Gap for a P1, Title, or Other term and Present for a P2 or P3 term. `coverage` counts the term, its bank variants, and its allowed phrasing, so check its Forms found column: a hit on a variant alone, such as "BI" for "Business Intelligence", is a Gap for a P1 term until the posting's wording is placed. `coverage` does not count a match that spans a bullet, sentence end, colon, semicolon, or em dash, or a form inside another bank row's longer name, such as "BI" in "Power BI".
- **Evidence:** the record or bank entry that supports the term.
