---
title: Setup and recovery for delegated runs
description: How to fix a failed preflight, a missing model, a stopped or failed Codex run, partial work, and work that needs a remote source.
---
# Setup and recovery for delegated runs

Read the section that `SKILL.md` sends you to. `<skill-dir>`, `<scratchpad>`, and `<worktree>` mean the same as there.

- [Setup](#setup)
- [Model availability](#model-availability)
- [Stopped and failed runs](#stopped-and-failed-runs)
- [Partial work](#partial-work)
- [Remote sources](#remote-sources)

## Setup

When a preflight check fails, tell the user which one failed and what it costs them: without Codex, every delegation runs on Claude subagents and uses the Claude plan. Then offer to fix it:

| Check fails | Fix |
|---|---|
| `codex` is not found | Offer to install the Codex CLI with `npm install -g @openai/codex`. Install only after the user agrees. If `npm` is missing, point the user to the Node.js installer or the Codex install instructions at https://github.com/openai/codex. |
| ChatGPT mode, and Codex is not signed in with ChatGPT | Ask the user to run `codex login` in their own terminal and choose ChatGPT sign-in. The login opens a browser, so the agent cannot complete it. |
| API mode, and Codex has no API key | Tell the user to sign in in their own terminal with the commands in [references/billing.md](billing.md#use-the-openai-api), which pipe the key to `codex login --with-api-key`. That page recommends keeping the key in the system keyring. Never ask for the key, and never set it. |
| The user wants the other billing mode | Point the user to [references/billing.md](billing.md). Changing the mode needs an elevated or `sudo` command, which the user runs. |
| A default model slug is missing | Follow [Model availability](#model-availability) before selecting a fallback. |
| The working folder is not a git repository | `codex exec` refuses to start outside a repository, even read-only (verified on Codex CLI 0.163.0, 2026-11-01). Point `-C` at a repository, or ask the user to initialize one. Worktrees and review also need a repository. |

Rerun the preflight after any fix. If the user declines setup, use the fallbacks for the rest of the session and say so once.

## Model availability

Use this check when preflight lacks a model slug or a run reports an unsupported model or `model_not_found`. Compare `codex --version`, the installation channel's current official release, and the cache's `client_version` and advertised slugs if the cache is readable. Check the account and access method through the normal status command and the current model availability guidance. Search the exact error if the cause remains unclear.

Apply an authorized fix or give the user the exact command for their installation channel and explain why it is needed. Rerun preflight after the fix. If the requested model remains unavailable, show the supported slugs and ask which to use for the affected roles. Follow the existing billing and sign-in rules.

## Stopped and failed runs

- Stopping a background task stops its shell, but `codex.exe` can keep running and keep editing the worktree. After you stop a run, find any leftover `codex exec` process and stop it before you start another run in the same worktree. In PowerShell: `Get-CimInstance Win32_Process -Filter "Name like 'codex%'" | Where-Object CommandLine -like '*exec*' | Select-Object ProcessId, CreationDate, CommandLine`. Match the start time and command line to your run, then `Stop-Process -Id <id>`. Never stop Codex processes you did not start, such as the Codex app's `app-server`.
- On a non-zero exit, read the last 5 lines of the log.
  - For an unsupported model or `model_not_found`, follow [Model availability](#model-availability).
  - A usage-limit error can still happen after an `ok` [usage check](../SKILL.md#usage-check), because the estimate is rough. Codex is unavailable until the reset time the error states. Switch to the fallbacks until then.
  - A sandbox startup error, such as `CreateProcessAsUserW failed: 5 (Access is denied.)` on Windows, means the Codex sandbox cannot run on this machine. Use the fallbacks for the rest of the session and tell the user once. Never retry without the sandbox.
- A run that starts but reports that its sandbox blocked a command, such as a test runner, PowerShell, or `git`, is not a startup error. Keep using Codex, and run the blocked checks in the main thread. Seen on Windows 11 with Codex CLI 0.163.0 (2026-11-01).

## Partial work

A write run is partial when any of these happens:

- Codex exits non-zero, hits a usage limit, or times out.
- The result reports `STATUS: partial` or `STATUS: blocked`.
- The main thread's checks fail, or an acceptance criterion is unmet.

The worktree holds all partial work, so the root checkout never changes.

1. Read `git -C <worktree> status` and the diff. Run the checks and mark each acceptance criterion met or unmet.
2. Classify the result:
   - Sound but incomplete: commit the current state in the worktree as `wip(<slug>): codex checkpoint <n>`, then resume.
   - Wrong direction, such as edits outside scope, a broken design, or an unclear cause: read the diff, then discard back to the last checkpoint with `git -C <worktree> reset --hard` and `git -C <worktree> clean -fd`. Re-scope or reassign the work.
   - Blocked on a question: answer it from the spec, or ask the user, before any rerun.
   - Only checks unmet, because Codex reports that its sandbox blocked the process that runs them: the main thread runs the checks. This is not a stop, so do not resume or reassign unless those checks fail.
3. Resume with a fresh `codex exec` in the same worktree, not `codex exec resume`. The handoff prompt lists the met criteria, the unmet criteria, the failing check output, and the checkpoint commit. Choose the next agent by the cause of the stop:
   - Usage limit or timeout: the same model and effort, or a Claude `Agent` in the same worktree while Codex is unavailable.
   - An answered question: the same model and effort.
   - Any other Luna stop, such as a tricky bug, unclear requirements, or checks Luna could not fix: Sol, at the effort the Sol table gives.
   - A Sol stop: Sol one level higher, up to `xhigh`, or the main thread.
   - A small remaining gap: the main thread finishes it.
4. Allow at most 2 resumes per work unit. After that the main thread finishes the work, or reports to the user what is done and what is left.
5. Never merge a branch with unmet criteria or failing checks. Checkpoint commits merge with the branch under the repository's merge rules.

## Remote sources

A delegated agent may not be able to read remote sources such as Google Docs, Google Drive, Notion, or pages behind a login. Codex runs with `--disable apps`, and Claude subagents may lack the session's connectors. When the delegated work needs a remote source:

1. In the main thread, create the scratchpad directory as shown under [Commands](../SKILL.md#commands). Export the source to Markdown there, for example `<scratchpad>/<slug>-source.md`. Use the connector's text export where one exists. Put the source title, ID, and export time at the top of the file.
2. List that path in the prompt's paths in scope, and state that the file is a read-only snapshot of the remote source.
3. Check the agent's output against the snapshot. Make any changes to the remote source from the main thread. Never give the agent connector access instead.
4. Delete the snapshot when the task ends unless the user asks to keep it.
