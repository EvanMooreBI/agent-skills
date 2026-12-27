#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keep Codex billed the way an administrator chose.

Codex's machine requirements file chooses ChatGPT plan or API billing, and
codex_guard.py applies that choice. This hook blocks, with exit code 2 and a
reason on stderr:
- a shell command that starts Codex directly instead of through codex_guard.py,
  except `codex login status`, `codex --version`, and help output,
- a shell command that sets CODEX_API_KEY, OPENAI_API_KEY, or CODEX_ACCESS_TOKEN,
  or signs Codex in with an API key or access token, because only the user does that,
- a shell command, Write, or Edit that changes the machine requirements file,
  forced_login_method, or ~/.codex/auth.json.

This hook catches mistakes. It reads command text, so it does not see a script
that starts Codex or writes a file itself. The machine requirements file written
by Set-CodexBillingLock.ps1 is what Codex itself enforces.

When it looks for a Codex start, the hook skips only text it can prove is not
run: a quoted commit message after git ... -m, a quoted program after python -c,
a quoted argument to a search command such as rg, and a quoted-delimiter heredoc body that git, python, cat, or tee reads on a
plain line. Once it meets text it cannot parse with certainty, such as an
escape, a comment, $(...), or a here-string, it reads the rest of the command
as it is. The other checks always read the whole command.
"""
from __future__ import annotations

import json
import re
import sys

from command_starts import SHELL_TOOLS, starts_program

WRAPPER = "codex_guard.py"

PROGRAM = r"(?:@openai/)?codex(?:\.exe|\.cmd|\.ps1|\.m?js)?(?:@[\w.-]+)?"
# A quote, ")", or "}" can close the string, the substitution, or the block that holds the command.
_STOP = r"""(?:[ \t\r]*(?=[\n;|&)}]|$)|(?=['"]))"""
ALLOWED = (r"[ \t]+(?:login[ \t]+status\b"
           rf"|(?-i:--version|-V){_STOP}"
           # Help only with nothing else: `codex exec 'text -h'` would run the prompt.
           rf"|(?:[a-z][\w-]*[ \t]+){{0,2}}(?:--help|-h){_STOP})")

SECRET_NAMES = r"(?:CODEX_API_KEY|OPENAI_API_KEY|CODEX_ACCESS_TOKEN)"
SET_SECRET = [
    # Only an assignment: at the start of a command, after a word such as export or then,
    # or as $env:NAME. A search such as rg 'CODEX_API_KEY=' stays allowed.
    re.compile(rf"""(?:(?:^|[;\n&|(`{{!]|\s-\w*c\s+\$?['"]|\b(?:export|env|set|declare|typeset|readonly|local|sudo|then|do|else)(?=\s))"""
               rf"""\s*(?:-\S+\s+)*['"]?(?:\w+=(?:[^\s'"]|'[^']*'|"[^"]*")*\s+)*|\$\{{?env:){SECRET_NAMES}\}}?\s*(?:\+|\?\?)?=(?!=)""",
               re.IGNORECASE),
    re.compile(rf"\bsetx(?:\.exe)?\s+(?:/\w+\s+)*['\"]?{SECRET_NAMES}\b", re.IGNORECASE),
    re.compile(rf"\b(?:set\s+-\w*x\w*|read(?:\s+-\w+)*|launchctl\s+setenv)\s+{SECRET_NAMES}\b", re.IGNORECASE),
    # The Environment key in the registry.
    re.compile(rf"\b(?:(?:Set|New)-ItemProperty|reg(?:\.exe)?\s+add)\b[^\n;|]*\bEnvironment\b[^\n;|]*\b{SECRET_NAMES}\b", re.IGNORECASE),
    re.compile(rf"SetEnvironmentVariable\(\s*['\"]{SECRET_NAMES}['\"]\s*,(?!\s*\$null\b)", re.IGNORECASE),
    re.compile(rf"\b(?:Set-Item|New-Item|Set-Content|si|ni|sc)\b[^\n;|]*\bEnv:(?:[\\/]?|\s+-Name\s+){SECRET_NAMES}\b", re.IGNORECASE),
]
API_LOGIN = re.compile(r"--with-api-key|--with-access-token", re.IGNORECASE)
FORCED_API = re.compile(r"forced_login_method\s*=\s*['\"]?api\b|allowed_login_methods\s*=[^\n]*\bapi\b", re.IGNORECASE)
# In a command, API sign-in counts only as a -c override or a write to a .toml file.
CONFIG_OVERRIDE_API = re.compile(
    r"(?<![\w-])(?:-c|--config)(?:\s+|=)['\"]?(?:forced_login_method\s*=\s*['\"]?api\b|allowed_login_methods\s*=[^\n]*\bapi\b)",
    re.IGNORECASE)
TOML_PATH = re.compile(r"\.toml\b", re.IGNORECASE)

PROTECTED_FILE = re.compile(
    r"program\s?data[^\n]*?openai['\", \t\\/]+codex|[\\/]etc[\\/]codex(?![\w-])"
    # The folder and the file can be apart, as in cd ~/.codex && rm auth.json.
    r"|(?:\.codex(?![\w-])|CODEX_HOME)[\s\S]*?(?<![\w-])auth\.json", re.IGNORECASE)
CONFIG_FILE = re.compile(r"\.toml$|[\\/]\.codex[\\/]", re.IGNORECASE)
WRITE_VERB = re.compile(
    r"\b(?:Set-Content|Add-Content|Out-File|New-Item|Remove-Item|Move-Item|Copy-Item|Rename-Item|Clear-Content"
    r"|Set-Acl|icacls|takeown|cacls|attrib|chmod|chown|del|erase|rm|rmdir|rd|unlink|shred|truncate|mv|move|ren|cp|copy|xcopy"
    r"|robocopy|rsync|install|ln|mklink|dd|tee|sponge|sed\s+(?:-\S+\s+)*(?:-\w*i|--in-place)|perl\s+(?:-\S+\s+)*-\w*i|WriteAllText"
    r"|WriteAllBytes|WriteAllLines|Delete|write_text|write_bytes)\b|\bopen\([^)\n]*['\"][rwax+b]*[wax+]"
    # Short PowerShell aliases, where a command begins.
    r"|(?:^|[;|&{(\n])\s*(?:ri|mi|ci|ni|sc|ac|clc|rni)\s|>",
    re.IGNORECASE)


def check_command(command: str, tool: str = "Bash") -> str | None:
    """Return a reason to block the command, or None."""
    if starts_program(command, tool, PROGRAM, ALLOWED):
        return ("Run Codex through the guard: python <claude-subagent-orchestration skill>/scripts/"
                f"{WRAPPER} exec <arguments>. It applies the billing mode the machine lock sets.")
    if any(pattern.search(command) for pattern in SET_SECRET):
        return ("Do not set CODEX_API_KEY, OPENAI_API_KEY, or CODEX_ACCESS_TOKEN. Only the user supplies an API "
                "key, in their own terminal, after an administrator locks Codex to API billing.")
    if API_LOGIN.search(command):
        return "Do not sign Codex in. Ask the user to run codex login in their own terminal."
    if CONFIG_OVERRIDE_API.search(command) or (
            FORCED_API.search(command) and WRITE_VERB.search(command) and TOML_PATH.search(command)):
        return "Only an administrator chooses API billing, with the machine lock."
    if PROTECTED_FILE.search(command) and WRITE_VERB.search(command):
        return ("This command would change the Codex sign-in requirements or credentials. "
                "Ask the user to make that change.")
    return None


def check_file_edit(tool_input: dict) -> str | None:
    if tool_input.get("mode") in ("read", "list", "search", "info"):
        return None
    path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path") or "")
    if PROTECTED_FILE.search(path) or PROTECTED_FILE.search(str(tool_input.get("destination") or "")):
        return "This file controls how Codex is billed or signed in. Ask the user to change it."
    # Only Codex configuration files can allow API sign-in. Tests and docs
    # that mention forced_login_method=api as an example stay editable.
    if not CONFIG_FILE.search(path):
        return None
    edits = tool_input.get("edits") or []
    text = " ".join([str(tool_input.get(key) or "") for key in ("content", "new_string", "new_source")]
                    + [str(edit.get("new_string") or "") for edit in edits if isinstance(edit, dict)])
    if FORCED_API.search(text):
        return "Only an administrator chooses API billing, with the machine lock."
    return None


def main() -> int:
    try:
        event = json.loads(sys.stdin.buffer.read())  # UTF-8, whatever the console uses.
        tool = event.get("tool_name", "")
        tool_input = event.get("tool_input") or {}
        reason = None
        if tool in SHELL_TOOLS:
            reason = check_command(str(tool_input.get("command") or ""), SHELL_TOOLS[tool])
        elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit", "mcp__Windows-MCP__FileSystem"):
            reason = check_file_edit(tool_input)
    except Exception:  # An unexpected failure must not let the call through.
        print("Codex billing guard: could not read the tool call, so it is blocked.", file=sys.stderr)
        return 2
    if reason:
        print(f"Codex billing guard: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
