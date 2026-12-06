# Sources and credits

Read 2026-12-06.

## Evidence

- Desai, Wu, and Sengamedu, "Don't Over-Engineer It: AI Coding Agents Write Too Much Code, and a Short Prompt Reduces It", [arXiv 2612.04613](https://arxiv.org/abs/2612.04613), AAAI-27 Workshop on Agentic Software Engineering. Defines over-engineering relative to the task. Finds it in most agents, mostly as edits outside the needed files. Finds that a short constraint cuts it without an aggregate loss in resolution, but that tight constraints can produce too-small patches on some models.
- Gandhi, Agarwal, Kotalwar, and Naik, "Evaluating Code Slop in Long-Horizon Coding Agents", [arXiv 2612.01914](https://arxiv.org/abs/2612.01914). Defines slop as volume, complexity, or maintenance debt beyond what the task requires. Size metrics are proxies.
- Anthropic, [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices): "The right amount of complexity is the minimum needed for the current task."
- OpenAI, [Codex review rubric](https://github.com/openai/codex/blob/main/codex-rs/prompts/templates/review/rubric.md): flag what the author would fix, do not speculate, and prefer no findings when nothing qualifies.
- Model-specific sources are listed in [model-patterns.md](model-patterns.md).

## Ideas adapted from other skills

No text was copied from these skills. The ideas are credited here.

- [markoblogo/abvx-agent-skills `overengineering-review`](https://github.com/markoblogo/abvx-agent-skills) (MIT): tagged findings, a one-line finding format, and a list of things never to cut.
- [dzhng/skills `find-overengineering`](https://github.com/dzhng/skills) (MIT): keep checks on input you don't control.
- [JordanCoin/codingskills `yagni`](https://github.com/JordanCoin/codingskills) (MIT): extensibility that costs nothing is fine.
- [SDiamante13/dotfiles `review-plan`](https://github.com/SDiamante13/dotfiles): a skeptic pass that challenges each finding before it is kept. This skill's version argues the case for each flagged element.
