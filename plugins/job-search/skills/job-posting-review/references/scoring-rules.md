# Scoring rules

Apply these sections in order. Salary comes before Decision because a Decision move can depend on it.

## Background Match

This score measures background only. Preferences affect the Decision, not this number.

1. Average the credits in the required rows, the preferred rows, and the duty rows. Skip Unverified rows. A list with no scored rows counts as empty.
2. Score 55% required, 15% preferred, and 30% duties. If a list is empty, spread its weight across the others in proportion.
3. A core gap is a required row with 0 credit that names a specific tool, credential, or industry, or a topic in the job title or job summary. Traits are never core gaps. One core gap caps the score at 74%. Two or more cap it at 64%.
4. Round down to a whole percent. Do not credit learning intent or unsupported claims.
5. If the posting text is incomplete, add `(partial posting)` after the score.

## Market pay triggers

Call the `job-market-pay-research` skill once per batch, with every role that needs it, when any of these applies:

- The posting gives no pay range.
- The range spread is over 40%. Spread is (high - low) / low.
- The posted range doesn't cover the user's location.
- The user asks for it.

A posted range sets the salary, even when market data differs or the range doesn't name the user's location. An aggregator's range counts as posted if it quotes the posting. Note any large difference in the method section. Check each cited figure before you use it.

## Suggested Requested Salary

Start with the range for the user's location, then choose a position in it. If the posting states a separate hiring range for the user's location, such as a starting range inside a wider grade, use the hiring range for every pay rule in this file except the floor gap, and for the pay-floor check in [validation checks](validation-checks.md). The floor gap keeps the full posted range.

| Background Match | Position in range |
|---|---|
| 85% or more | 60% |
| 75-84% | 50% |
| 65-74% | 35% |
| Under 65% | 25% |

Apply these adjustments in order:

1. Core gap: subtract 25 points, with a minimum of 20%.
2. The posting ties the top of the range to something the user lacks: cap at 35%. State the condition in the pay conditions list for every Decision.
3. Range spread over 40%, or stated room for growth: cap at 50%.
4. Round to the nearest $1K, or the nearest $1 for hourly pay. Never exceed the top of the range or fall below its bottom.
5. If the result is below the user's floor but the range reaches it, use the floor. In the pay conditions list, give the fit-based figure and say the ask was raised to the floor.

Use base salary only. With a single posted figure, use that figure. To compare hourly pay with a floor, a target, or other roles, multiply by 2,080.

With no posted range, use the position table on the Low and High from the research helper, skip adjustments 2 and 3, and add `(market est.)`. With `low` confidence, add `(market est., low confidence)`. When the helper's Basis is not `P25–P75` or its Pay type is `unstated`, add them inside the label, such as `(market est., P10–P90, pay type unstated)`, and name them in the method section. With no Low or High, write `Not set: no market data`. When the helper's Pay type is `wages incl. commissions/bonuses`, write `Not set: market data is not base pay` and give the figures in the method section.

For `Skip` roles, write `$XK if you apply`. For `Don't Apply`, write `N/A`. For a role with no readable posting, write `Not set`.

### Typical new-hire zone

New hires usually start between the range minimum and the midpoint. Starting pay in the upper half usually needs extensive direct experience. Add this line to the pay conditions list for every role except `Don't Apply` and roles with no readable posting:

- With a posted range, write `Typical new-hire zone: $Min–$Mid (range minimum to midpoint)`. If the posted range doesn't cover the user's location, add `(posted for <location>)`.
- With a stated hiring range for the user's location, write the whole hiring range: `Typical new-hire zone: $Min–$Max (stated hiring range)`.
- With no posted range, use the research helper's Low and High only when its Basis is `posted min–max`, and add `(peer posting)`. With any other Basis, omit the line.
- Without a stated hiring range for the user's location, if the range spread is over 40% or the posting says it hires at more than one level, write `Typical new-hire zone: unclear; ask the recruiter for the band at your level` instead.
- With a single posted figure, omit the line.

### If asked for expectations

Add this line to the pay conditions list for each role that has an ask: `If asked: ask for their budget first; if pressed, $Ask–$Top`.

- `$Ask` is the Suggested Requested Salary. `$Top` is the top of the range used for the ask, or the market High for a market estimate. Write both in that range's unit.
- The low end is the ask because an employer tends to pick the low end of a stated range, and the low end must be a figure the user would accept.
- With a single posted figure, or when the ask equals the top, write `If asked: ask for their budget first; if pressed, $Ask`.
- For a market estimate, add `(market est.; confirm the employer's range first)`.
- If the posted range doesn't cover the user's location, write `If asked: ask for their budget for your location first; if pressed, $Ask–$Top (posted for <location>)`.
- For `Skip` roles, start the line with `If you apply,`.
- If the user's floor is above the top, write `If asked: your floor $F is above this range; get their budget first` instead.
- Omit the line when the ask is `Not set` or `N/A`.

### Floor gap

A range midpoint is usually the employer's market rate for a fully proficient employee, and new hires usually start at or below it. A floor above the midpoint means the user needs above-market placement. That suggests the employer may not pay the floor, but it does not prove it. A range that spans several levels can have a midpoint that doesn't match the user's level.

- Use the posted range midpoint as the reference. With no posted range, use the market Median from the research helper. With neither, skip this check.
- If the floor is above the midpoint, write in `Main risk`: `Floor $ZK is above the range midpoint $MK; new hires usually start at or below it`. If the research helper also returned a Median for this role and the floor is above it, add `and the market median $NK`.
- If the floor is above the market Median for a role with no posted range, write `Floor $ZK is above the market median $NK`.
- If the floor is at or below the reference, add no floor gap, even when the ask was raised to the floor.
- A floor gap does not change the Decision.

## Decision

Start from the score. This is the score-based Decision:

| Background Match | Score-based Decision |
|---|---|
| 75% or more | `Apply Now` |
| 60-74% | `Apply, Low Effort` |
| 50-59% | `Long Shot` |
| Under 50% | `Skip` |

Then count how many of the scored duties match the user's stated target work. If the target work is unknown, skip the duty count.

- Move up one level when both of these hold: at least half of the duties match, and the Suggested Requested Salary, or the fit-based figure when adjustment 5 raised the ask to the floor, is above the user's target or the highest among roles without a failed check.
- Move down one level when one or none of the duties match, or when a department or label suggests the work may not be funded.
- If both apply, make no move. The ladder stops at `Apply Now` and `Skip`.

Read any confirmed list of mandatory summary skills from the routed user preferences. Set the underlying recommendation to `Skip` when the summary explicitly requires a listed skill individually and its required ledger row grades None. A requirement that allows an alternative uses the ordinary scoring rules. Use the ordinary recommendation when the list is absent or unverified.

Then apply validation. Any failed check makes the final Decision `Don't Apply`. Otherwise, any `Confirm First` check makes it `Confirm First`, and `Main reason` gives the underlying recommendation, such as `If cleared: Skip`.

Sort order: `Apply Now`, `Confirm First`, `Apply, Low Effort`, `Long Shot`, `Skip`, `Don't Apply`.

## Suggested Master Resume

1. Use the existing catalog. Start with resumes identified as masters. If the catalog has no master labels, consider verified reusable general and role-family versions. If no catalog is available, ask for it and finish the rest of the review. Keep an employer- or requisition-specific draft out of the master selection and mention it in handoff notes when useful.
2. Read the full text of the two most likely eligible masters when available. Score coverage using the five required rows whose exact terms the posting repeats most, skipping degree rows and breaking ties in posting order. Fill any gap with duties. Count an item if it appears in the resume's summary, skills, or first role. Choose the highest coverage. Among equal choices, prefer the general resume, then the closest title, then the most recent.
3. Find the fixable count. A missing item is fixable when the records hold Direct evidence that the resume doesn't show. The gap is fixable if coverage plus fixable items reaches 4.
4. Estimate effort. Low means summary and skills only, up to 30 minutes. Medium also reorders or rewrites up to five bullets, up to 60 minutes. High is anything over 60 minutes.
5. Apply the matrix, using the score-based Decision for `Confirm First` roles. Treat the recommendation as conditional on resolving the check. If a master recommended as is contains a material claim the records don't support, recommend light edits and name the claim to correct before use.

| Decision | Coverage 4-5 | Coverage 3 | Coverage 0-2, fixable | Coverage 0-2, not fixable |
|---|---|---|---|---|
| `Apply Now` | No edits | Light edits | Tailored copy | Light edits (note the gap) |
| `Apply, Low Effort` | No edits | No edits | Light edits | No edits |
| `Long Shot` | No edits | No edits | No edits | No edits |
| `Skip` | None (name the conditional best fit) | Same | Same | Same |
| `Don't Apply` | None | None | None | None |

Three limits apply to tailored copies:

- If a `Confirm First` role would get a tailored copy, recommend light edits and say to reassess the copy once confirmed.
- High effort changes a tailored copy to light edits unless the role has the highest Suggested Requested Salary in the batch.
- Recommend at most three tailored copies per batch, choosing the highest Suggested Requested Salary. The others get light edits.

Use the exact catalog title of the suggested master and state the edit recommendation in the same cell. Edit advice applies to the application version.

- `` `Resume_X` · No edits recommended ``
- `` `Resume_X` · Light edits encouraged ``
- `` `Resume_X` · Tailored copy encouraged ``
- `None · Edits not assessed` for `Don't Apply`, or for `Skip` without a verified fallback. With a verified fallback for `Skip`, use `` `Resume_X` (if you apply anyway) · Edits not assessed ``.
- `Unknown · Edits not assessed` when the catalog or a usable master cannot be verified. Explain what is missing in Method.

## Rows with no readable posting

If no posting text can be found, write `Unknown` for `Pay Range`, `Not scored` for `Background Match`, `Confirm First` for `Decision`, and `Not set` for salary. Write `None · Edits not assessed` for `Suggested Master Resume`. Job-board fragments that lack the requirements don't count as posting text.
