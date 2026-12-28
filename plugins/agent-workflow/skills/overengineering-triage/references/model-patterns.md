# Known model patterns

Checked 2026-12-06, and the Opus 5.6 and Sonnet 5.6 entries on 2026-12-28. Model behavior changes between releases, so re-check these sources when a new model version ships. Treat each entry as a place to look first, not as a verdict. The general procedure in `SKILL.md` still applies to every element.

## Claude

Sources: Anthropic's [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) and [Opus 5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5), [Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6), and [Sonnet 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6) prompting guides; Desai, Wu, and Sengamedu, [arXiv 2612.04613](https://arxiv.org/abs/2612.04613).

- **Opus 4.5 and 4.6:** extra files, unneeded abstractions, and flexibility nobody asked for. Check `abstraction`, `flexibility`, and new files first.
- **Opus 4.6 and Opus 5:** delegation to subagents where direct work would do. Check `process`: verifier agents and parallel reviewers on small tasks.
- **Opus 5:** can widen a task's scope, and over-verifies when a prompt asks for verification steps. Check `scope-creep` and repeated verification.
- **Sonnet 4 and 4.5:** the largest patches relative to the human fix in one benchmark, mostly in files the fix did not touch, often unrequested tests. Check `scope-creep` and `unrequested-tests-docs`.
- **Opus 5.6:** can read more than the task needs in search and document work. It can also stop over a minor side effect, or treat another agent's warning as a rule and leave work unfinished. Check `process`, and run the missing-item check.
- **Sonnet 5.6:** sometimes makes changes or sends messages nobody asked for, asks more questions than needed, and leaves important details out of its reports. Check `scope-creep`, and compare its report with the diff.

## GPT-6 Astra and Sol

Sources: OpenAI's [Using GPT-6.2](https://developers.openai.com/api/docs/guides/latest-model) and GPT-6 family guides, [rethinking skills and prompts for GPT-6 Astra](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra), and [maintaining software with the GPT-6 family](https://developers.openai.com/blog/maintaining-software-with-the-gpt-6-family). Community reports, given lower weight: the [OpenAI forum thread on repeated scope failures in Codex](https://community.openai.com/t/repeated-scope-failures-in-real-codex-projects/1399757).

- **Testing:** broader tests than small tasks need. Check `unrequested-tests-docs`, including tests of tests.
- **Ceremony:** OpenAI's own sample prompt rules out unsolicited warnings, approval flows, and compliance checklists for hypothetical risk. Check `process`.
- **Review volume (Sol as reviewer):** many findings per round, and some proposals add more complexity than their benefit justifies. Use the findings triage, and watch the net rule count across rounds.
- **Scope (community reports, GPT-6 in Codex):** treating a discovered issue as permission to fix it, and fallbacks that make an incomplete system look like it works. Check `scope-creep` and `defensive`.
- **Under-engineering:** early stops, proposing a next step and waiting, and narrowing the request. Run the missing-item check. In one benchmark an earlier OpenAI model (GPT-5.4) also lost the most accuracy and returned more empty patches under a minimal-change constraint, so do not cut safeguards or requested work.
- **Instruction sensitivity:** these models follow skill and AGENTS.md text closely, and emphatic "ask first" language can make them stop early. Phrase reviewer clauses plainly.

## GPT-6 Luna and GPT-6.1 Terra

OpenAI publishes no behavior or prompting guide for these models. OpenAI positions Luna for small, clear edits and extraction, and Terra for focused fixes you can verify. Do not assume the Astra and Sol patterns apply. Use the general procedure.

## Observed in this skill's evaluations

On 2026-12-06 this skill's six scenarios ran once per model, with and without the skill. One run is a spot check, not a rate.

- Without the skill, every model flagged the obvious bloat in a padded plan. The misses were elsewhere:
  - **Haiku 5.5:** suggested dropping signup input validation "if it already validates", and added required changes to a plan that was already lean.
  - **Luna 6:** questioned the pre-migration backup and suggested dropping input validation under a condition.
  - **Sonnet 5.5:** added required changes to the lean plan. It grouped unrelated review findings under one reason and did not mention that fixes from the final review round go unreviewed.
  - **Terra 6.1 and Sol 6.2:** trimmed two needed steps along with the speculative ones, and dismissed groups of review findings with one shared reason.
- With the skill, these misses did not recur, apart from one: Luna 6 did not say that fixes from the final round would go unreviewed. When Luna triages findings, check for that note.
