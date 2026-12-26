---
name: overengineering-triage
description: Checks agent-written plans, specs, designs, task lists, and batches of review findings for complexity the goal does not need, and says what to cut, merge, defer, or keep. Use before adopting reviewer findings, when a plan or review round may have grown beyond the request, or when asked whether a plan is overengineered, gold-plated, or scope-creeping. Not for reviewing or refactoring code diffs.
license: MIT
metadata:
  version: 1.0.0
---
# Overengineering Triage

Agents add complexity that the goal does not need, and review loops add more: each finding looks reasonable alone, and adopting all of them grows the plan. This skill judges each element against the goal, keeps what the goal needs, and gives the smallest alternative for the rest. Over-engineering is relative to the task, so a long plan can be lean and a short one can be bloated.

## Inputs

- The goal: the user's request in their words, and any acceptance criteria.
- The deployment context: who uses the result, at what scale, how long it lives, and whether it can be undone.
- The artifact: a plan, spec, design, or task list, or a batch of review findings with the plan they review.

When the context is missing, infer it from the request and state it in one line. Ask only when the verdict depends on the answer.

## The test

An element stays when it has a present justification of one of these kinds:

1. The request or an acceptance criterion needs it.
2. It prevents a failure that is realistic in the stated context.
3. A governing contract, repository rule, or safeguard requires it.
4. It saves material maintenance now, not in a hypothetical future.

Everything else is a candidate to cut, merge, defer, or simplify.

## Procedure

1. Anchor: restate the goal and context in at most three lines.
2. List each element beyond the minimum: steps, rules, files, components, dependencies, options, checks, fallbacks, tests, docs, delegations, and review rounds.
3. Test each element against the four justifications.
4. For each element that fails, argue the strongest case that it is needed here. Drop the flag if that case holds. This step stops the triage from cutting needed work.
5. Give the smallest alternative for each remaining flag: delete it, merge it into another step, reuse something that exists, or defer it as a non-goal. Prefer alternatives that remove rules over ones that add them.
6. Check the other direction: list any requested item that the artifact dropped. Pressure to be minimal makes some models narrow the request.
7. Give the verdict.

## Tags

| Tag | Typical form |
|---|---|
| `scope-creep` | Work outside the request, including fixing an adjacent issue only because it was discovered |
| `speculative` | Support for platforms, users, or futures the context does not include |
| `defensive` | Checks for unreachable cases, compatibility layers, and fallbacks that make incomplete work look successful |
| `abstraction` | An interface, layer, or framework with one implementation or one caller |
| `dependency` | A new package or service where a built-in or existing one does the job |
| `flexibility` | Configuration, options, or plugins for values that never vary |
| `unrequested-tests-docs` | Tests, docs, changelogs, or ADRs beyond what the request or repository requires |
| `process` | Extra review rounds, verifier agents, confirmations, approval gates, warnings, or checklists added for hypothetical risk |
| `rewrite` | Restructuring existing code or documents the task did not need to touch |
| `hardening` | Edge-case handling for inputs or environments the context does not have |

## Keep

Do not flag these, even when they add steps:

- Validation of input the system does not control, and checks at trust boundaries.
- Security controls and protection against data loss, such as a backup before an irreversible change or a refusal to overwrite existing files.
- Approvals and checks that the repository or user requires.
- Tests that the repository requires or that cover a known regression.
- Accessibility basics.
- Anything the user explicitly asked for.
- Extensibility that costs nothing now.

A fallback that hides a failure is not a safeguard. Flag it as `defensive`, because it turns an error the user should see into a false success.

## Review findings

For a batch of findings, apply the test to each proposed fix rather than to the plan:

- **Adopt**: the finding describes a realistic failure in this context, and its fix is the smallest one.
- **Simplify**: the finding is real, but a smaller fix covers it. Give that fix.
- **Reject**: speculation, hardening outside the context, or a preference. Give a one-line reason.

A finding counts only when its author can name the trigger and the consequence. Speculation that a change might break something is not enough. When nothing in a round qualifies, adopting nothing is the right result.

After each round, count the rules that the adopted fixes add and remove. When a round adds more than it removes, or the plan has grown beyond the request, stop the loop and re-scope with the user. Apply this check even when asked to loop until clean. If reviewers keep finding faults in free-text heuristics introduced by the preceding round, stop and reassess whether explicit data or human judgment can handle the variation. Say whether the fixes applied after the most recent review were reviewed. When a capped loop applies fixes after its last review, those fixes are unreviewed.

To get fewer inflated findings, give reviewers this clause:

> Context: <users, scale, lifetime>. Simplicity is a requirement. Report only realistic failures in this context, not hypothetical edge cases or added hardening, and give the smallest fix for each.

## Known model patterns

When the caller names the model that wrote the artifact or the findings, read [references/model-patterns.md](references/model-patterns.md) and check that model's known patterns first. For any other model, use the procedure as written.

## Output

```text
Verdict: Lean | Trim | Re-scope
Context: <one line, stated or assumed>
<location> - <tag> - <what> - <cut | merge | defer | simplify: the alternative> - <why the goal is still met>
...
Missing: <requested item the artifact dropped>   (only if any)
Checked and kept: <notable elements that passed, with the reason in a few words>
Net: -<n> steps or rules, -<n> files, -<n> dependencies
```

For findings, use one line per finding: `<n> - Adopt | Simplify | Reject - <reason or smaller fix>`. End with the `Net:` line and whether the last round's fixes were reviewed.

When a plan or other artifact needs no change, write `Lean. No cuts.` and stop. A findings batch still gets one line per finding. Do not invent a finding to fill the format. `Re-scope` means the artifact is built around a different or larger goal than the request, so trimming items will not fix it.

Size and line counts are supporting evidence only. A plan is not overengineered because it is long.

Sources and credits are in [references/sources.md](references/sources.md).
