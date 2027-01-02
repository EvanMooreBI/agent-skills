---
name: job-posting-review
description: Reviews or ranks job postings from URLs, PDFs, screenshots or pasted text. Use for "should I apply", "am I qualified", comparing roles, choosing a master resume, deciding whether to tailor, or what salary to request. For a deep report on one posting, use job-description-analyzer.
license: MIT
metadata:
  version: "2.1.1"
---

# Job Posting Review

Read the [workspace and evidence contract](references/workspace-contract.md) when gathering candidate context. Existing repository routing remains supported; no new workspace map is required. For an explicit setup request, use the separate [setup contract](references/setup-contract.md). Whole-career discovery and requested reusable fact updates belong to the `career-context-builder` skill; do not start that interview or save facts during an ordinary review.

Review one or more job postings and produce one decision table. Apply the shared rules consistently and show the basis of material judgments. For a deep report on one posting, use the `job-description-analyzer` skill instead.

The review writes only its routed archive. A separate, explicit selection starts the tailoring handoff below. A review, recommendation or selection never authorizes an application, PDF export, changes to a master or persistence of new career facts.

## Workflow

1. **Collect postings.** Accept any mix of URLs, PDFs, screenshots, documents, and pasted text. Read them with [posting retrieval](references/posting-retrieval.md).
2. **Gather user context.** Use the current message first, then the records, supporting sources, and resume storage that repository instructions name. Find the user's location, relocation limits, experience, preferences, pay floor, likely-offer target, preferred opening request, resume catalog, and prior applications. Use established repository routing or the optional workspace map; do not create either during a review. Load shared evidence once per batch. Open only those sources. Never browse a folder for more, and never open financial, health, or personal administration files.
3. **Check pasted input.** Follow the pasted-input gate in [posting retrieval](references/posting-retrieval.md).
4. **Validate.** Run all applicable [validation checks](references/validation-checks.md). Resolve pay and scoring uncertainties after research.
5. **Audit requirements.** Build and audit a ledger for every role with [requirement audit](references/requirement-audit.md), including low-ranked roles.
6. **Score.** Apply [scoring rules](references/scoring-rules.md). Assess functional performance, Background Match and screening risk. Run the `job-market-pay-research` skill for triggered roles in one batch plus selective follow-ups. Finalize eligibility, preference fit, Decision, master coverage and ranking. Then apply the tailoring assessment and allocate deeper rewrites.
7. **Report.** Use the output format below.
8. **Save.** When repository instructions or the workspace map name a review archive, save the verified output there before you hand it off. Follow the [review archive](references/workspace-contract.md#review-archive) rules. Name the saved location in the reply. With no archive routed, skip this step.
9. **Offer and hand off.** Outside review-only mode, use the selection procedure below after saving or reporting an archive failure.

Ask at most one grouped question before analysis, and only about items that could change a Decision. Do not ask about a degree row that allows equivalent experience; the [requirement audit](references/requirement-audit.md#experience-and-equivalent-experience-degree-rows) grades it. When the user can't answer, continue as the validation checks direct.

## Output

Use these columns in this order:

| # | Role | Pay Range | Estimated Likely Base Salary | Background Match | Decision | Main reason | Main risk | Suggested Master Resume | Suggested Requested Salary | Handoff Notes |
|---|---|---|---|---|---|---|---|---|---|---|

- Write one row per role. Use the [five-point ranking groups](references/scoring-rules.md#ranking) within Decision.
- Write `Role` as the title and company linked to the actual posting URL when a link exists. Otherwise put the source in parentheses: `Title, Company (PDF)`, `(Pasted)`, `(Screenshot)`, or `(Email)`.
- Distinguish applicable posted pay from an estimated hiring range or unknown. Show likely base with confidence, separately from the opening request. Label market estimates.
- In `Main reason`, spell out any failed validation check, such as "Limited to Washington, DC residents; you live in Texas."
- In `Main risk`, give screening risk and the three most serious unmet or unresolved requirements, plus a count of any others. Flag budget concerns separately.
- In `Suggested Master Resume`, give the master title and edit recommendation using the [scoring rules](references/scoring-rules.md#suggested-master-resume). The master is a suggested starting point for the application.
- In `Handoff Notes`, link to the role section when it includes handoff notes. For row 2, use `R2` as the link text and `#r2` as the destination. Otherwise write `—`.

After the table, add:

1. **Check before applying.** Use one `### R<n>` heading per table row in table order, where `n` is its displayed rank. Give each role except `Skip` and `Don't Apply` these lists, omitting any that are empty: unmet requirements, evidence to confirm, items not to claim, and pay conditions. Give `Skip` roles their pay conditions only among application checks. Record blocked tailoring assessments in the audit. Summarize what the employer needs, demonstrated and transferable work, remaining gaps, preference alignment and eligibility. In pay conditions give the [valuation and budget-first guidance](references/scoring-rules.md#suggested-requested-salary), including private thresholds separately from recruiter wording. State a grade or a fact. Do not use words like "thin" or "light" in place of a grade. Write `No application checks.` when a role has no lists.
   - Add optional **Handoff notes** in the role section when the evidence gathered gives the next agent something useful to act on. Explain why the master or edit advice fits, point to the posting requirement and supporting record or section, and identify the resume bullet by role and opening words when relevant. Include draft wording or a suggested move when it helps. Label uncertain claims and preserve attribution and source usage limits. Notes can also explain what to retain when no edits are recommended. These are leads for the next agent to check against current sources. Use the existing evidence and follow the [archive content limits](references/workspace-contract.md#review-archive).
2. **NEW resumes.** Give one line per actionable `Light edits encouraged` or `Tailored copy encouraged` row. Include the rank, master, level, requirement, brief before/after and any tradeoff. Flag conditional offers and name the condition. Use “None” when empty.
3. **Method.** State what you could not verify and list sources for any market data, with the exact figures, Basis, Pay type, location, dates, relevance and exclusions from the research block. Include search counts, confidence and stop reasons. Cite the employer site or registry page for any employer fact taken from one to decide a dealbreaker check.

## Scoring audit

Append one compact supporting section after Method in the same review. Key entries by R number and requisition. Reference shared evidence once. Preserve source, availability, posting confidence, skill version and for each competency its ID, source clause, component, duty and mandatory flags, importance, subshares, grade, exact credit, evidence reference and claim limit. For example, “F2 · duties ¶4,7 · Core 3 · Strongly transferable .75 · project A §2 · reporting, no administration”.

Show applicable component weights and weighted sums, functional score, uncertainty bounds, Background Match, screening reasons, preference share, validation outcomes, matrix result, adjustments, user override and final Decision. Include original input order, likely base and confidence, group anchor, master coverage, effort and allocation reasons. Record the threshold and its source, displayed bounds, assessment and offer status, including blocked and unscored cases. For qualifying rows identify what the opening shows, what another master adds, the evidence owner and the reason for changing or retaining the text. For unavailable text record the retrieval outcome instead. Before saving, recompute totals, reconcile ordering, check role links and apply archive privacy limits. No source dumps.

## Tailoring selection

- Review only ends with the review. Otherwise honor explicit selections already given for these postings. If offers remain and the user has not decided, ask once which roles to tailor, listing the displayed numbers, titles and employers with a **none** option. Include only recommended edits, mark conditional offers and omit blocked roles. A final selection closes the batch.
- Resolve each number or unambiguous name against this delivered table. Bind it to the original posting or requisition and exact master. Deduplicate repeated choices. Clarify only ambiguous targets. Silence, none, a decline, or unresolved identity authorizes no corresponding write. A direct tailoring request can bypass the threshold. For an excluded role require an explicit request despite the recorded blocker.
- Automatically pass each selected role, including a conditional one, to the `resume-tailor` skill with the posting, master, ledger, claim limits, recommendation, evidence and approved scope. The selection authorizes one new copy per role only. Carry forward eligibility conditions. If the skill is unavailable, report the blocked handoff.

## Stop conditions

- No posting text can be found: ask the user to paste the posting or export a PDF, and use the no-readable-posting row in the scoring rules. Do not score from a title.
- A ledger is missing a posting's tool, credential, domain, number, or condition: finish the ledger before you score.
