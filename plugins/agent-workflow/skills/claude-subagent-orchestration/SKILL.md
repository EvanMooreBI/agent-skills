---
name: claude-subagent-orchestration
description: Use when Claude Code work is uncertain or consequential enough to benefit from delegation, such as broad searches, multi-file or unfamiliar implementation, review of a finished multi-file diff, or spec critique. Claude Code only. Routes bounded work to a light Codex model and review, analysis, and judgment-heavy work to a strong Codex model, sets reasoning effort per task, lets either write code in a git worktree when the orchestrator enables it, and falls back to Claude subagents when Codex is unavailable.
license: MIT
compatibility: Claude Code with the Codex CLI and Python 3, in a git repository. Codex is billed to a ChatGPT plan, or to an OpenAI API key when an administrator locks the computer to API billing. Commands are given for PowerShell and bash. Tested only on Windows 11 with Codex CLI 0.163.0.
metadata:
  author: EvanMooreBI
  version: "1.8.0"
---
# Subagent Orchestration

The main thread keeps the model the user chose at prompt start and owns planning, decisions, enabling writes, reading every diff, final verification, commits, and merges. Send work to a subagent only when it improves quality or costs fewer Claude tokens than doing it in the main thread. Codex is billed to the user's ChatGPT plan unless an administrator locked the computer to API billing, so a Codex call costs Claude only the summary it reads back. See [Billing](#billing).

This skill has been tested only on Windows 11 with Codex CLI 0.163.0. On Linux or macOS, tell the user once that it is untested there, and point them to "What was tested" in [references/billing.md](references/billing.md#what-was-tested).

After compaction, only the start of this skill may still be in context. Read this file again before the next delegation.

## Skip

Do not use this skill for clear localized work that the main thread can finish and check directly: wording, comment, or configuration edits, small repairs whose cause and check are known, merges, status checks, or plain questions. Start using it when a concrete finding shows wider impact, such as an unclear cause, an affected contract or data, or more components than expected.

## Models

This skill uses two Codex model roles:

| Role | Default slug | Used for |
|---|---|---|
| Light | `gpt-6-luna` | Bounded, well-specified work |
| Strong | `gpt-6.2-sol` | Judgment, review, and analysis |

The rest of this skill calls them Luna and Sol. If the user's account lists other models, or the user names different ones, substitute those slugs everywhere `<model>` appears.

## Preflight

Run once per session, before the first delegation.

PowerShell:

```powershell
python '<skill-dir>/scripts/codex_guard.py' --status
(Get-Content (Join-Path $HOME '.codex/models_cache.json') -Raw | ConvertFrom-Json).models.slug
```

bash:

```bash
python3 '<skill-dir>/scripts/codex_guard.py' --status
python3 -c "import json,pathlib; print('\n'.join(m['slug'] for m in json.loads((pathlib.Path.home()/'.codex/models_cache.json').read_text(encoding='utf-8'))['models']))"
```

`<skill-dir>` is this skill's base directory. Codex is available when `--status` exits 0 and both model slugs appear in the list. `--status` prints the billing mode, the reason for it, and a billing line such as "Billing: ChatGPT plan". Show that billing line to the user once per session, before the first delegation. Exit code 3 means the [billing guard](#billing) refused, and the output says why.

When a check fails, follow [Setup](references/troubleshooting.md#setup). It says what to tell the user and how to fix each failure. If the user declines setup, use the fallbacks for the rest of the session and say so once.

## Usage check

Run this before the first delegation of each task, so the plan fits what is left. `<n>` is the number of Codex runs you plan for the task, counting reviews and their reruns. Run it again before you exceed `<n>`. Use `python3` in bash.

```powershell
python '<skill-dir>/scripts/codex_guard.py' --usage --runs <n>
```

It prints percent used, percent left, and the reset time for the 5-hour and weekly windows, then one decision line. It starts no Codex session. Size the work to what is left in the 5-hour window: when little is left, prefer small runs, or wait if the reset is near.

| Decision | Do this |
|---|---|
| `ok` | Delegate. |
| `confirm` | Ask the user before using Codex. Give the weekly percent used, the estimate, the reset time, and the fallback you would use instead. A yes covers this task only. If the user declines, or nobody can answer, as in an unattended run, use the fallbacks for this task. |
| `exhausted` | Codex is unavailable until the reset time. Use the fallbacks, and tell the user the reset time. |
| `unknown` | Usage could not be read. Tell the user once per session and delegate as usual. |
| `not applicable` | API billing has no plan windows. Delegate. |

`confirm` means that estimated weekly use is over 75% and the weekly reset is more than 24 hours away, or its time is unknown. The estimate adds 3 points per planned run to the current use. That allowance is rough, because Codex does not report what a run will cost. The three values are constants at the top of `codex_guard.py`.

## Routing

| Role | Agent | Use for | Fallback |
|---|---|---|---|
| Main thread | The user's model | Plan, decide, enable writes, read every diff, run checks, commit, merge | None |
| Light | Luna, read-only | Searches that need more than about three Grep or Glob rounds, facts from large or many files, log triage, doc-drift candidate lists, formatting and extraction, tickets from an approved spec | `Explore` agent, or `general-purpose` agent with `model: haiku` |
| Implement, bounded | Luna, workspace-write in a worktree | The coding rows of the Luna table | Claude `Agent` with `model` omitted, so it inherits |
| Implement, judgment | Sol, workspace-write in a worktree | Features spanning files, unfamiliar code, tricky bugs, root-cause work, and work sent on from Luna | Main thread |
| Review | Sol, read-only with the review prompt | A finished multi-file or consequential diff, before the task is reported done | `fallback-code-reviewer` when installed, otherwise a code-review subagent such as `feature-dev:code-reviewer` from the `feature-dev` plugin, otherwise a `general-purpose` agent told to review the diff |
| Analysis | Sol, read-only | Requirements, design, and task-list critique, and tickets that must decide scope, dependencies, priorities, or missing acceptance criteria | `fallback-adversarial-reviewer` when installed, otherwise a `general-purpose` agent |

A `fallback-*` agent is installed when the Agent tool lists it. These agents run Sonnet at `high` effort, skip CLAUDE.md files, and add a severity to each finding. Their prompt follows the Prompt contract without its first line and must state any repository rules the review depends on. An output that ends with `PARTIAL` did not finish; rerun it on the parts it lists.

## Partial work

A write run is partial when Codex exits non-zero, hits a usage limit, or times out, when the result reports `STATUS: partial` or `STATUS: blocked`, or when a check fails or an acceptance criterion is unmet. Follow [Partial work](references/troubleshooting.md#partial-work) before you resume, discard, or reassign it. Never merge a branch with unmet criteria or failing checks.

## When delegation pays

- Delegate when the summary will be much shorter than the input the main thread would otherwise read.
- If the main thread must read or edit a file anyway, read it directly.
- Put related questions into one Luna call instead of several.
- Run independent delegations at the same time.

## Billing

An administrator-owned lock file decides whether Codex runs bill the ChatGPT plan, the default, or the OpenAI API. Start every Codex run through `scripts/codex_guard.py`, never through `codex` directly. The wrapper reads the lock, removes stray API credentials, pins the sign-in, and prints who pays. If it warns that commands can read the API key, pass that warning on to the user.

The wrapper exits with code 3 when it refuses, and Codex does not start. Treat that as Codex being unavailable and use the fallbacks.

Never do any of these:

- Write or edit the machine lock or `~/.codex/auth.json`, or run the lock script without `-Check`.
- Ask the user for an API key, or set `CODEX_API_KEY` or `OPENAI_API_KEY`.
- Read, print, or copy an API key from the environment, `~/.codex/auth.json`, or the system keyring.
- Run `codex login`, or start Codex without the wrapper.

The optional hook that enforces these rules reads command text. If it blocks a command that only mentions Codex, pass that text in a file.

The setup steps for each mode, how the wrapper and hook work, and their limits are in [references/billing.md](references/billing.md).

## Commands

Write the final message to a file in Claude Code's scratchpad directory with `-o`, and send the event stream to a log. Read the result file. Read the log only when the exit code is not 0. Set `<model>` and `<effort>` from Models, Routing, and Effort.

Every command runs through the [billing](#billing) wrapper and carries two more guards:

- `--disable apps` removes the ChatGPT app connectors, such as Gmail, GitHub, Google Drive, and Notion. The sandbox does not limit those tools, and a delegated run must not act outside the repository. The flag lasts for that one run and does not change `~/.codex/config.toml`, so Codex runs started without it, including the Codex app, keep their apps.
- `-c agents.max_depth=0` makes Codex subagent spawns fail. This is the guard that stops a delegated run from starting its own subagents. `--disable multi_agent` does not block spawning in Codex CLI 0.163, so do not rely on it.

Read-only run, PowerShell:

```powershell
[void][System.IO.Directory]::CreateDirectory('<scratchpad>')
$out = Join-Path '<scratchpad>' '<model>-<slug>.md'
$null | python '<skill-dir>/scripts/codex_guard.py' exec -m <model> -c model_reasoning_effort=<effort> -c agents.max_depth=0 --disable apps -s read-only --ephemeral --color never -C '<repo>' -o $out '<prompt>' *> "$out.log"
```

Read-only run, bash:

```bash
mkdir -p -- '<scratchpad>' || exit 1
out='<scratchpad>/<model>-<slug>.md'
python3 '<skill-dir>/scripts/codex_guard.py' exec -m <model> -c model_reasoning_effort=<effort> -c agents.max_depth=0 --disable apps -s read-only --ephemeral --color never -C '<repo>' -o "$out" '<prompt>' < /dev/null > "$out.log" 2>&1
```

For a write run, use the same command with `-s workspace-write` and `-C '<worktree>'`.

Built-in review, when the installed CLI supports the review prompt contract. Run from the repository or worktree root. Use `--uncommitted` for working-tree changes, `--base <base>` for a branch, or `--commit <sha>` for one commit.

```powershell
[void][System.IO.Directory]::CreateDirectory('<scratchpad>')
$out = Join-Path '<scratchpad>' 'sol-review-<slug>.md'
$null | python '<skill-dir>/scripts/codex_guard.py' exec -s read-only -c agents.max_depth=0 --disable apps review -m <strong-model> -c model_reasoning_effort=<effort> --base <base> --ephemeral -o $out *> "$out.log"
```

In Bash, create the directory with `mkdir -p -- '<scratchpad>' || exit 1` and set `out='<scratchpad>/sol-review-<slug>.md'`. Use `python3` without the PowerShell input pipe and use `< /dev/null > "$out.log" 2>&1` for redirection.

If the installed CLI offers custom review instructions, use the review prompt by itself and state the files and comparison in that prompt. Use the documented diff flags for built-in target selection.

`-s read-only`, `-c agents.max_depth=0`, and `--disable apps` go before `review` because they are `exec` options. Without `-s read-only`, review inherits any write-enabled sandbox from the user or repository config.

Every command closes stdin, with `$null |` in PowerShell or `< /dev/null` in bash. When stdin is open but not a terminal, as in a background run, `codex exec` prints `Reading additional input from stdin...` and waits for input that never comes.

A prompt must not begin with `-`. Codex parses a leading `-nosubagents` as an unknown flag and exits with code 2.

- Use `run_in_background` for runs expected to take more than 2 minutes, and wait for the completion notice instead of polling. Write runs and Sol runs usually take several minutes, so run them in the background.
- After you stop a run, or when one exits non-zero or reports a blocked command, follow [Stopped and failed runs](references/troubleshooting.md#stopped-and-failed-runs). A stopped run can leave `codex.exe` editing the worktree. Never retry without the sandbox.

## Prompt contract

Every Codex prompt starts with `Mode: -nosubagents. Do not spawn subagents.` The `-c agents.max_depth=0` flag enforces this. The line tells the model not to try, and it matches any Codex `AGENTS.md` rule that treats `-nosubagents` as a switch.

Every read-only prompt also states:

1. The goal in one sentence.
2. The paths in scope.
3. "Read-only. Do not edit files."
4. The output format: at most 40 lines, one finding per line as `path:line - claim`, and `UNKNOWN` where the answer is not in the files.

A code review or a requirements, design, plan, or task-list critique also states: "Report only material issues: issues that would change an outcome on a realistic input, or that contradict another rule." It also states the deployment context and that simplicity is a requirement, using the reviewer clause in the `overengineering-triage` skill. Without these, any precise rule set yields findings, and fixing them grows the plan.

For either critique runner, name the corpus, fixtures, callers, or configuration that define realistic inputs. List decisions already made and facts already verified. A finding cites an observed input or explains a reachable hypothetical. A challenge to a settled item cites the contradictory evidence.

Every prompt for a second or third review or critique round also states:

1. The earlier findings, each with its disposition: fixed, deferred, won't fix, or rejected. Give a one-line reason for each one not fixed.
2. The repair diff, as a commit range, or as a file in the scratchpad when the fixes are not committed or the reviewer cannot run git.
3. "Treat each fix as a claim. Check that it resolves its finding and breaks nothing else. Report any material issue missed earlier, including outside the repairs. Do not raise an unfixed finding again without new evidence."

Every write prompt also states:

1. The goal in one sentence.
2. The files in scope.
3. Numbered acceptance criteria.
4. The checks to run.
5. "Do not commit. Do not edit files outside the listed scope."
6. The output format: at most 40 lines. The first line is `STATUS: complete`, `STATUS: partial`, or `STATUS: blocked`. Then each criterion as met or unmet, the changed files, the check results, and any open questions. A check that Codex could not run is reported as not run, with the error.

## Remote sources

A delegated agent may not be able to read Google Docs, Google Drive, Notion, or pages behind a login. Give it a read-only snapshot, as [Remote sources](references/troubleshooting.md#remote-sources) says. Never give it connector access.

## Trust

Codex output is a lead, not a fact. Before acting on a claim, read only the cited lines to confirm it. For a write run, the diff and the main thread's own check results are the record, not the `STATUS` line.

## Review loop

1. Before the first review of code that limits what something can do, such as a gate, sandbox, or permission, run it against hostile input yourself and fix what you find. After implementation, pick the review effort from the Sol table. Use the Prompt contract, including the reviewer clause and settled decisions. If built-in review cannot accept those instructions, use read-only `codex exec` with a prompt that names the diff, such as `git diff <base>...HEAD`. Return `NO FINDINGS` when nothing qualifies.
2. Fix actionable findings inside the task's scope. Before adopting a finding that adds a mechanism, such as a rule, fallback, option, check, or file, triage it with the `overengineering-triage` skill. Ignore style preferences the repository does not enforce. For each adopted finding, search for other cases of the same problem before fixing any. Collect every open finding, including those from automatic scans, into one commit before the next review.
3. Rerun the review with the follow-up items from the [Prompt contract](#prompt-contract). Stop when no actionable finding remains or after three rounds by default. Apply the non-convergence check in the `overengineering-triage` skill after each round, including when asked to loop until clean.
4. In the main thread, record each finding from any round that was not fixed, except style preferences ignored in step 2, in the plan or spec that owns the task. Give each one a disposition and a one-line reason: deferred (later work), won't fix (accepted as is), or rejected (the finding is wrong). Record the claim and its disposition, not the raw review output. Commit that edit with the task's other changes. If the task has no plan or spec, list these findings under the one-line result in step 5 instead.
5. Report the result in one line: rounds run, findings fixed, findings left, and whether the last round's fixes were reviewed.

## Write access

Codex runs read-only unless the orchestrator enables writes for one delegation. Enable writes only when all of these hold:

- The task has written acceptance criteria.
- The prompt can list the files in scope.
- A test, build, or validator can check the result.

Never enable writes for credentials, `.env` files, deploys, live data migrations, or work outside the worktree.

1. Make sure `.worktrees/` is in the repository's `.gitignore`. If it is not, add it and commit that change before creating the worktree.
2. From the repository root, create a worktree: `git worktree add .worktrees/codex-<slug> -b codex/<slug>`.
3. Install dependencies in the main thread first. The workspace-write sandbox blocks network access by default.
4. Run Codex with the write command in [Commands](#commands).
5. Codex does not commit. The main thread reads the full diff, runs the checks, and commits in the worktree.
6. Run Sol review on the branch by the [Review loop](#review-loop), even when Sol wrote the code. Each review is a fresh session.
7. Merge by the repository's rules and state the merge status. Remove the worktree after the merge.
8. Give parallel writers one worktree each, with disjoint files.

## Effort

Name the effort level in every delegation. Work that fits both a Luna row and a Sol row goes to Sol.

### Luna

Luna always runs at `high`. Never raise or lower it. Work that would need Luna at `xhigh` or `max` goes to Sol instead. This skill assumes a strong model at low effort outperforms a light model at maximum effort and answers sooner. Before changing these defaults, compare current scores and latency on [Artificial Analysis](https://artificialanalysis.ai/models).

| Work suited to Luna | Effort | Send to Sol when |
|---|---|---|
| Small coding changes with clear acceptance criteria | `high` | The change needs design decisions, or the acceptance criteria are missing |
| Implementing a defined task from a spec | `high` | The task is bounded but technically tricky, or it needs wider integration |
| Writing tests for specified behavior | `high` | The expected behavior is not specified and the tests would have to decide it |
| Mechanical refactors and migrations with explicit rules | `high` | The rules are incomplete, or the change needs judgment beyond them |
| Turning an approved spec section into task tickets | `high` | It must decide scope, dependencies, priorities, or missing acceptance criteria |
| Formatting, categorizing, or extracting supplied material, including recon and log triage | `high` | The source is ambiguous and the answer needs interpretation rather than extraction |

When a task looks too hard for Luna at `high`, send it to Sol. When a Luna run stops for any reason other than a usage limit, a timeout, or a question the main thread can answer, send it to Sol.

### Sol

Start at the level in the Start column and raise it when a condition in the last column holds.

| Work | Start with | Raise effort when |
|---|---|---|
| Coding | `medium` for a clear, bounded change | `high` for a feature spanning files, an unfamiliar codebase, or a tricky bug. `xhigh` for a stubborn root-cause investigation. |
| Code review | `high` | `xhigh` for concurrency, security, migrations, or a large change with subtle interactions. Ask for specific findings tied to code, then verify them. |
| Requirements analysis | `high` to reconcile sources, find contradictions, and identify missing decisions | `xhigh` if the rules interact heavily or an omission would be costly. `medium` is enough to organize requirements already agreed upon. |
| Product or technical design | `high` to compare approaches, dependencies, and failure cases | `xhigh` for major architecture decisions or a complex design critique. For visual design, inspect the rendered result, because extra reasoning cannot establish that it works. |
| User stories, acceptance criteria, and tasks that need decisions | `medium` once the spec is settled | `high` when turning a rough brief into testable criteria, splitting dependent work, or checking whether tasks cover the spec. |

If a Sol result misses constraints, rerun once one level higher, up to `xhigh`. Use `max` or `ultra` only when the user asks.

## Analysis loop

1. Before the first round, review the plan or spec yourself against the user's original request, and cut anything the request did not ask for.
2. Run the Analysis row with the materiality line from the Prompt contract.
3. Triage the round's findings with the `overengineering-triage` skill in the main thread. Fix the material findings it adopts or simplifies inside the request's scope, using the smaller fix for a simplified one, then rerun with the follow-up items from the Prompt contract. Stop when no material finding remains, or after 3 rounds.
4. Stop early and re-scope with the user when a round's fixes add more rules than they remove, or when the plan has grown beyond the request.
5. When a finding was rejected because the prompt omitted known context, correct the prompt before the next round. Record reusable omissions in the project's lesson records.
6. Record unfixed findings and report the result as in steps 4 and 5 of the Review loop.

## Report

End the task with one line that names the billing mode, the weekly usage from the last usage check, the delegations that ran, the effort level of each, which ones wrote code, any partial runs and how each ended, any fallback used, and the merge status of each Codex branch.
