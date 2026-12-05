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
- The user's keyword bank, if the workspace routes to one. Without a bank, start one: save the two empty tables from the format below as a Markdown page. The script accepts empty tables, so every valuable term comes back Unbanked and the user's answers fill the bank. If the user does not want a bank saved, keep the empty page as a scratch file for the session and discard it afterward.
- The user's routed factual records. A record's restriction outranks a bank entry. When they disagree, follow the record and ask the user.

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
- Evidence is a link to the owning record, or the user's direct answer with its date and posting.
- Only the user moves a term between tables.

## Keyword script

`scripts/keyword_bank.py` in this skill does the bookkeeping: bank format checks, lookup, de-duplication, presence counts, and PDF page counts. Code does these steps because a model can silently miscount or report a match that is not there. Run it whenever a shell with Python 3.10 or later is available. Reading a PDF also needs `pypdf`.

```text
python scripts/keyword_bank.py validate BANK
python scripts/keyword_bank.py match BANK --terms TERMS.txt
python scripts/keyword_bank.py coverage BANK --terms TERMS.txt --text RESUME.txt
python scripts/keyword_bank.py coverage BANK --terms TERMS.txt --pdf RESUME.pdf
```

- `TERMS.txt` holds one candidate term per line. Lines starting with `#` are ignored.
- `match` validates the bank first, then labels each term Confirmed (with allowed phrasing and limits), Never-add (with the reason), or Unbanked.
- Matching is exact after normalization: case, `&` and "and", punctuation, spacing, and a parenthesized acronym such as "Business Intelligence (BI)". There is no fuzzy matching. "NoSQL" does not match "SQL". A term whose equivalence is uncertain stays Unbanked and gets asked about, because a wrong match could put an unsupported claim on a résumé.
- `validate` exits with code 2 and lists every problem when the bank is malformed. Never save a bank that fails validation.
- Add `--json` to `match` or `coverage` for machine-readable output.

When no shell is available, or the script is not installed with this skill, follow the same steps by hand. Label the result "unvalidated" and do not write to the bank.

These steps stay with you, not the script: extracting terms, judging value, recruiter definitions, wording and placement, the question to the user, and document edits.

## Procedure

### 1. Extract

List the posting's terms with their source: job title, required qualifications, preferred qualifications, or responsibilities. Count how often each term appears in the responsibilities. Split bundled terms: "SQL/Python" becomes "SQL" and "Python".

### 2. Normalize

Write each term in its canonical form. Pair each acronym with its long form, such as "User Acceptance Testing (UAT)". If the acronym already belongs to a different bank row, such as "BI" for Business Intelligence when the posting means Bodily Injury, write the long form alone. The script treats a term whose long form and acronym point to different rows, or only partly match, as Unbanked.

### 3. Grade

Run `match` on the term list. For each Unbanked term, decide whether it is **valuable**. A term is valuable when both conditions hold:

- It appears in the job title, in the required or preferred qualifications, or two or more times in the responsibilities.
- It is a hard skill, tool, method or framework, deliverable type, domain term, or certification.

Generic soft skills and filler phrases, such as "team player" or "fast-paced environment", are not valuable. Show soft skills through bullets instead of listing them.

Then run the bank update below for the valuable Unbanked terms.

### 4. Prioritize

- **P1:** the title, and every valuable term in the required qualifications, including certifications, domain terms, and deliverable types.
- **P2:** preferred or repeated terms.
- **P3:** soft skills, shown through bullets rather than listed.

### 5. Place

Only Confirmed terms can be placed. Never-add and unanswered terms appear only as gaps.

- **Title.** When the user's records allow it, the summary may open with the posting's job title for a role the user is a fit for. Held job titles never change.
- **Skills.** Use the posting's exact phrasing within the term's allowed phrasing and limits.
- **Bullets.** Put each P1 term in at least one bullet that shows the evidence behind it, where a supported bullet exists. Do not invent a new achievement to carry a keyword.
- **Acronyms.** Write the long form with the acronym once, such as "User Acceptance Testing (UAT)". Later mentions can use either.
- **Repetition.** Use a term about three times at most. More reads as stuffing.
- **Visibility.** Every term is visible body text. No hidden, white, or tiny text, and no keyword lists in headers, footers, or metadata.

### 6. Verify

- Run `coverage` on the résumé text and build the **Keyword coverage** table below.
- After export, run `coverage` with `--pdf` on the real PDF. Confirm that every term marked Present, and every Proposed term in an applied edit, is in the extracted text, and that the page count is unchanged.
- Every supported P1 term must be Present or Proposed. Explain each P1 gap.

### 7. Record

Keep the coverage table and the bank changes with the tailoring notes for interview preparation.

## Bank update

During tailoring, ask the user about every valuable Unbanked term in **one grouped question**, ordered by priority. Combine it with any other open questions for the same posting. For each term, give:

- what the term means to a recruiter, in one plain sentence;
- the closest existing evidence in the user's records, or "none found";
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
- Never ask again about a term already in Never-add.
- When the user's answer adds a fact about their experience, also record it in the owning factual record if the workspace says to.
- Record a term without an acronym that another row already owns, so the bank stays valid and the same posting term matches next time.
- Run `validate` on the updated bank. Save the bank only if validation passes, and save only the bank file in that change.

## Keyword coverage table

Include this table in the tailoring output.

```markdown
| Term | Priority | Posting source | Status | Evidence |
|---|---|---|---|---|
| User Acceptance Testing (UAT) | P1 | Required | Present | Delivery record |
| Requirements Traceability | P1 | Required | Proposed in row 3 | User, 2026-01-15 |
| Example Tool | P2 | Preferred | Gap: Never-add | Bank |
```

- **Status:** Present, Proposed in row N (the row of the proposed résumé changes), or Gap with its reason: Never-add, Unanswered, or No supported placement. Present means the posting's wording or the term's allowed phrasing appears. `coverage` counts the term, its bank variants, and its allowed phrasing, so check its Forms found column: a hit on a variant alone, such as "BI" for "Business Intelligence", is a Gap for a P1 term until the posting's wording is placed. `coverage` does not count a match that spans a bullet, sentence end, colon, or semicolon, or a form inside another bank row's longer name, such as "BI" in "Power BI".
- **Evidence:** the record or bank entry that supports the term.
