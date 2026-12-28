---
title: Billing for Codex
description: How Codex runs started by the claude-subagent-orchestration skill are billed, how to lock the billing mode, and what was tested.
---
# Billing for Codex

> **Tested only on Windows 11.** The whole claude-subagent-orchestration skill, including this billing setup, has been run only on Windows 11 with Codex CLI 0.163.0. On Linux and macOS only its unit tests run, in CI. See [What was tested](#what-was-tested).

The claude-subagent-orchestration skill lets Claude hand tasks to Codex. Every Codex run that Claude starts goes through the skill's wrapper, `scripts/codex_guard.py`, and is paid for in one of two ways:

| Mode | Who pays | When it applies |
|---|---|---|
| ChatGPT plan (default) | Your ChatGPT plan, within its usage limits. No per-token charges. | Always, unless the computer is locked to API billing |
| OpenAI API | Your OpenAI API account, per token | Only when an administrator locks the computer to API billing |

## Who decides

One file decides, and only an administrator can change it: Codex's machine requirements file, `%ProgramData%\OpenAI\Codex\requirements.toml` on Windows or `/etc/codex/requirements.toml` on Linux and macOS. When it contains `allowed_login_methods = ["api"]`, Claude's Codex runs bill the API. With any other content, or no file, they bill the ChatGPT plan.

The lock decides who pays. Your sign-in, a ChatGPT login or an API key, only has to match it: the wrapper refuses to start Codex when it does not. The skill never reads the mode from your home folder, a project, or an environment variable. Anything running as you can write those, including an agent following instructions hidden in a web page or a file. Codex itself also enforces this file, for every Codex app and command on the computer.

Before every run, the skill's wrapper prints who pays, for example `Billing: ChatGPT plan` or `Billing: OpenAI API, per token, key ending abcd`. To check at any time, ask Claude to run `scripts/codex_guard.py --status` from the skill folder.

On the ChatGPT plan, `scripts/codex_guard.py --usage` shows how much of your 5-hour and weekly usage is left and when each resets. Claude runs it before it gives Codex work, and asks you first when the work could take weekly use over 75% and the reset is more than 24 hours away. It asks Codex's app server for the numbers, starts no Codex session, and does not apply to API billing.

In the commands below, `<skill folder>` is where the skill is installed, for example `~/.claude/skills/claude-subagent-orchestration` if you copied it there. Ask Claude for the exact path if you are not sure.

## Use the ChatGPT plan

Nothing to set up. Sign in once with `codex login` in your own terminal and choose ChatGPT.

To make sure no Codex run on the computer can ever bill an API key, also lock it to ChatGPT:

- Windows, in PowerShell opened with Run as Administrator: `powershell -NoProfile -ExecutionPolicy Bypass -File "<skill folder>\scripts\Set-CodexBillingLock.ps1" -Mode chatgpt`
- Linux or macOS: run the commands under [Lock commands for Linux and macOS](#lock-commands-for-linux-and-macos) with `chatgpt`.

## Use the OpenAI API

1. **Cap your spending first.** In the OpenAI dashboard, create a project for Codex. Under Project settings, Limits, Spend, turn on "Enforce a hard limit" and set a monthly amount. Requests are then refused once the project reaches the limit, though a small amount can get through before the limit takes effect ([OpenAI spend limits](https://developers.openai.com/api/docs/guides/spend-limits)). This limit is the only thing that bounds spending if the key ever leaks: any program running as you can read a key stored on your computer.
2. **Create an API key in that project.**
3. **Lock the computer to API billing.** Windows, as administrator: `powershell -NoProfile -ExecutionPolicy Bypass -File "<skill folder>\scripts\Set-CodexBillingLock.ps1" -Mode api`. Linux or macOS: the commands below with `api`. Codex then ignores your ChatGPT sign-in everywhere on the computer, including the Codex app. Until you finish step 5, `codex login status` shows `Not logged in`. That is expected: your ChatGPT sign-in stays on the computer, unused.
4. **Choose where the key is kept.** See [Where to keep the API key](#where-to-keep-the-api-key). For the recommended system keyring, add this line to `~/.codex/config.toml`, above any line in square brackets: `cli_auth_credentials_store = "keyring"`
5. **Sign in with the key, in your own terminal.** `codex login --with-api-key` reads the key from standard input, not from a prompt. These commands ask for the key without showing it or saving it in your shell history:
   - PowerShell 7: `Read-Host -MaskInput 'OpenAI API key' | codex login --with-api-key`
   - bash or zsh: `read -rs KEY && printf '%s' "$KEY" | codex login --with-api-key; unset KEY`

   Never paste the key into a chat with Claude.
6. **Check:** ask Claude to run `codex_guard.py --status`. It should end with `Billing: OpenAI API, per token, key ending` and the last four characters of your key.

## Where to keep the API key

You choose. The skill never asks for the key, reads it, or stores it.

| Where | How | Who can read the key |
|---|---|---|
| The system keyring (recommended) | Add `cli_auth_credentials_store = "keyring"` to `~/.codex/config.toml`, then sign in as in step 5 | Programs running as you that ask the keyring for it. Programs that only read files, such as an agent's file tools, a backup, or a synced home folder, cannot. |
| Codex's sign-in file | Sign in as in step 5 with no other setting. Codex writes the key in plain text to `~/.codex/auth.json`. | Any program that can read your files |
| The `CODEX_API_KEY` environment variable | Set it in the shell you start Claude Code from | Every command Claude runs, because each one inherits the variable. The wrapper prints a warning on every run. |

- Use `keyring`, not `auto`. `auto` falls back to the plain-text file without telling you when the keyring is unavailable, and `keyring` stops with an error instead.
- The keyring is Credential Manager on Windows, where Codex keeps an encrypted file and stores its key in Credential Manager. On macOS it is the Keychain. On Linux it is the Secret Service, which needs an unlocked keyring, as in a desktop session.
- The setting applies to every Codex sign-in, including ChatGPT. Codex does not move an existing sign-in into the keyring, so sign in again after you add the line. When Codex saves a sign-in to the keyring, it deletes `~/.codex/auth.json`.
- If you use `CODEX_API_KEY`, load it from your password manager into that one shell. Never put it in your shell profile or a saved user environment variable, because every program you start would get it.
- Whichever you choose, use a key that only Codex uses, in the project with the hard limit, and revoke it in the OpenAI dashboard when you stop using API mode. No storage choice stops a program that runs as you and goes looking for the key. The hard limit is what bounds the cost.

## Switch back to the ChatGPT plan

- If you signed in with the key in step 5, run `codex logout` in your own terminal first. It deletes the key from the keyring or `~/.codex/auth.json`. On Windows, a Credential Manager entry named `secrets|<id>.codex` stays behind. It holds the encryption key for Codex's secrets file, not your API key. Then lock the computer to `chatgpt` as above, run `codex login`, and choose ChatGPT. Codex keeps one sign-in at a time, so the key had replaced your ChatGPT sign-in.
- If you used only `CODEX_API_KEY`, lock the computer to `chatgpt` as above. Your ChatGPT sign-in is still there, and `codex login status` shows `Logged in using ChatGPT`. Codex ignores the variable under the ChatGPT lock, but remove it so the key does not stay in your environment.

Revoke the key in the OpenAI dashboard if you no longer need it.

## If you want both

Leave out the lock file, or allow both methods in it with `allowed_login_methods = ["chatgpt", "api"]`. Claude's runs then use the ChatGPT plan, and you can still use your API key yourself in your own terminal.

## Lock commands for Linux and macOS

Replace `MODE` with `chatgpt` or `api`:

```bash
sudo mkdir -p /etc/codex
printf 'allowed_login_methods = ["MODE"]\n' | sudo tee /etc/codex/requirements.toml > /dev/null
sudo chown root /etc/codex /etc/codex/requirements.toml
sudo chmod 755 /etc/codex
sudo chmod 644 /etc/codex/requirements.toml
```

If `/etc/codex/requirements.toml` already holds other settings, add or change the `allowed_login_methods` line by hand instead.

## What protects you, and what does not

| Guard | What it does | What it does not cover |
|---|---|---|
| The lock file | Codex refuses the other sign-in method, for every Codex app and command on the computer | Without a lock, your own Codex use in a terminal is not restricted |
| The wrapper | Removes stray API keys, pins the sign-in, refuses risky options, checks that an `api` lock is owned by an administrator, and prints who pays | Codex started some other way |
| The optional Claude Code hook | Blocks Claude from starting Codex without the wrapper, setting an API key, running `codex login`, or changing the lock or Codex's sign-in file | It reads command text only, so it does not see a script that starts Codex or writes those files itself, an alias, or a name that is encoded or built from pieces. It checks only the tools in its `matcher`. If another tool can run commands on your computer, such as one from an MCP server, add it to `SHELL_TOOLS` in `scripts/command_starts.py` and to the `matcher`. It skips only commit messages, `python -c` programs, quoted search patterns, and quoted-delimiter heredocs that `git`, `python`, `cat`, or `tee` reads, so it misses a script written that way and run later. Other text that mentions Codex after a separator is still blocked; pass it in a file |
| OpenAI's hard spend limit | Stops API requests at your monthly cap | ChatGPT plan usage, which your plan's own limits cover |

To turn on the hook, add this to `~/.claude/settings.json`, with the full path to the hook file in your copy of the skill. On Linux and macOS, use `python3` as the command if your system has no `python`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell|Monitor|mcp__Windows-MCP__PowerShell|mcp__terminal__run_in_terminal|Write|Edit|MultiEdit|NotebookEdit|mcp__Windows-MCP__FileSystem",
        "hooks": [
          { "type": "command", "command": "python", "args": ["<skill folder>/scripts/codex_billing_guard_hook.py"], "timeout": 30, "onFailure": "block" }
        ]
      }
    ]
  }
}
```

`"onFailure": "block"` needs Claude Code 2.1.295 or later. It blocks the action when the hook cannot start or times out. Without it, Claude Code carries on as if the hook had passed. If Python stops working, or the hook file moves or is deleted, Claude Code blocks every matched action until you fix it.

## What the wrapper does

Before each run, `scripts/codex_guard.py`:

1. Reads the lock. On Windows it runs `scripts/Set-CodexBillingLock.ps1 -Check -Mode api` to confirm that only Administrators or SYSTEM can change an `["api"]` lock. On Linux and macOS it confirms that root owns the file and its folders and nobody else can write them. A lock that fails counts as no lock.
2. Removes API credentials from the environment Codex gets: `CODEX_ACCESS_TOKEN` and every `OPENAI_*` and `AZURE_OPENAI_*` variable, plus `CODEX_API_KEY` in ChatGPT mode. In API mode it keeps `CODEX_API_KEY` if the user set it.
3. Pins the sign-in and provider: `-c forced_login_method=chatgpt` or `=api`, and `-c model_provider=openai`.
4. Refuses `--oss`, `--local-provider`, `--profile`, `--dangerously-bypass-approvals-and-sandbox` and its alias `--yolo`, and `-c` overrides of the provider, sign-in method, or base URLs.
5. Checks that Codex will use the sign-in that the mode needs.
6. Prints who pays, for example "Billing: ChatGPT plan" or "Billing: OpenAI API, per token, key ending abcd". When the key comes from `CODEX_API_KEY`, it also warns that every command Claude runs can read the key. Pass that warning on to the user.

It exits with code 3 when it refuses, and Codex does not start.

Two Codex behaviors are the reason for steps 2, 3, and 5:

- `codex exec` prefers `CODEX_API_KEY` over the ChatGPT sign-in, but `codex login status` does not show that variable. A status check alone does not stop API billing.
- When Codex sees `forced_login_method` together with the other kind of credential, it deletes every stored sign-in and exits. The wrapper removes keys first in ChatGPT mode, and in API mode it pins `api` only when the API key is the credential Codex loads first.

## How the hook reads commands

The optional Claude Code hook in `scripts/codex_billing_guard_hook.py` reads command text. It finds a Codex start after assignments, redirections, and launchers such as `env` or `cmd /c`, in a string passed to another shell, and through a variable set in the same command. `scripts/tests/command_grid.py` lists every form it must find. When it looks for a Codex start, it skips only text it can prove is not run: a quoted `-m` message to plain `git commit`, `git tag`, or `git notes add`, a quoted `python -c` program, a quoted argument to a search command such as `rg`, `grep`, or `Select-String`, and the body of a heredoc with a quoted delimiter, such as `<<'MSG'`, that one of those git commands, `python -`, `cat`, or `tee` reads on a line with no pipe, list, or substitution. A Python program that can start a process or run code it builds, such as one that imports `os` or `subprocess`, is still read, and so is a heredoc inside a group, subshell, or loop. So `git commit -F - <<'MSG'` and `python - <<'EOF'` pass when the text mentions Codex. Once it meets an escape, a comment, `$(...)`, or a here-string, it reads the rest of the command, so other text that mentions Codex after a separator is still blocked; pass that text in a file. It also blocks `codex --help` followed by a redirect. A plain `codex --version` passes.

## What was tested

Unless a line says otherwise, everything below ran on one Windows 11 computer with Codex CLI 0.163.0, Python 3.14, and PowerShell 7.6, in October and November 2026. On Linux and macOS, only the unit tests run, in the agent-skills repository's CI.

Tested:

- The wrapper and hook unit tests, on this computer and in CI on Ubuntu, macOS, and Windows. They use a stand-in for Codex. The test of the Linux and macOS ownership check runs only in CI, against a lock file owned by a normal user.
- Both lock modes, switched with `Set-CodexBillingLock.ps1`, using fake API keys. The API rejected every fake key with a 401, so nothing was billed.
- A fake key from `CODEX_API_KEY`, and a fake key stored in the Windows keyring with `cli_auth_credentials_store = "keyring"` and the PowerShell 7 sign-in command above.
- Switching back to the ChatGPT plan, with the ChatGPT sign-in unchanged.
- `--usage` on a ChatGPT Plus plan with Codex CLI 0.171.0, in December 2026. It created no session file. Codex marks the app server as experimental, so a later version may change it; the check then reports `unknown`.

Not tested:

- Anything on Linux or macOS beyond the unit tests: Codex itself, the lock commands, the ownership check against a real root-owned lock, the bash sign-in command, and the hook run with `python3`.
- The macOS Keychain and the Linux Secret Service.
- Codex deleting an existing `~/.codex/auth.json` when it saves a sign-in to the keyring. This statement comes from the Codex source code.
- A key stored with `codex login --with-api-key` replacing a real ChatGPT sign-in. This statement also comes from the Codex source code.
- A real API key, real per-token billing, and OpenAI's hard spend limit.
- Codex CLI versions other than 0.163.0, except for the `--usage` check above.
- `--usage` when a plan has really reached a limit. The unit tests cover that case with a stand-in.
