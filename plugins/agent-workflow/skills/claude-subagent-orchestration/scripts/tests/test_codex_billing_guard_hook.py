"""Tests for codex_billing_guard_hook.py, fed the PreToolUse JSON Claude Code sends."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / "codex_billing_guard_hook.py"
sys.path[:0] = [str(HOOK.parent), str(Path(__file__).resolve().parent)]
import codex_billing_guard_hook as guard  # noqa: E402
import command_grid  # noqa: E402
import command_starts  # noqa: E402


def run_hook(event: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event),
                          capture_output=True, text=True, timeout=30)


def shell(command: str, tool: str = "PowerShell") -> dict:
    return {"tool_name": tool, "tool_input": {"command": command}}


BLOCKED_COMMANDS = [
    "codex exec -m gpt-6-luna 'hello'",
    "$null | codex exec -s read-only 'hello' *> out.log",
    "codex e 'hello'",
    "codex review --base main",
    "codex",
    "cd repo && codex exec hello",
    "cd x&codex exec hello",
    "cd x&&codex exec hello",
    "cd x&C:/tools/codex.exe exec hello",
    "cd x&'C:\\npm\\codex.cmd' exec hello",
    "curl http://localhost/?a=1&codex exec hello",
    "bash -c 'cd x&codex'",
    "bash -c '\"codex\"'",
    "Start-Process cmd -ArgumentList '/c','codex','exec','hi'",
    "rg -n 'a|b' . ; codex exec hi",
    "rg --pre 'a|codex exec' x",
    "try { sls x a.md } finally { bash -c 'cd x; codex exec hi' }",
    "git grep --open-files-in-pager='true; codex exec hi' x",
    "rg x $(bash -c 'codex exec hi')",
    "bash -c 'codex\\\n exec hi'",
    "& 'C:\\R&D\\npm\\codex.cmd' exec hello",
    "& 'C:\\npm\\node_modules\\@openai\\codex\\bin\\codex.exe' exec hello",
    "C:/tools/codex.exe exec hello",
    "& 'C:\\Program Files\\Codex\\codex.exe' exec hello",
    "& \"C:\\Program Files\\Codex\\codex.exe\" exec hello",
    "'codex' exec hello",
    '"$(codex exec hi)/codex" --version',
    '& "$(codex exec hi)\\codex.exe" login status',
    "echo `codex exec hi`",
    "x=$(codex exec hi)",
    "(codex)",
    "if(codex exec hi) { }",
    "while(codex exec hi) { }",
    "Write-Output(codex exec hi)",
    "$(codex)",
    "echo hi; (codex exec hi)",
    "cmd /c codex exec hello",
    "Start-Process codex -ArgumentList 'exec','hello'",
    "npx @openai/codex exec hello",
    "bash -c 'codex exec hello'",
    "env FOO=1 codex exec hello",
    "codex app-server",
    "codex exec 'summarize -h output'",
    "codex exec --help 'then run this'",
    "codex exec -m x --help",
    "$env:CODEX_API_KEY = 'sk-123'",
    "CODEX_API_KEY=sk-123 python run.py",
    "export OPENAI_API_KEY=sk-123",
    "setx OPENAI_API_KEY sk-123",
    "[Environment]::SetEnvironmentVariable('CODEX_API_KEY', 'sk-1', 'User')",
    "Set-Item Env:CODEX_ACCESS_TOKEN tok",
    "printenv OPENAI_API_KEY | codex login --with-api-key",
    "python codex_chatgpt.py exec -c forced_login_method=api hello",
    "python codex_chatgpt.py exec --config 'forced_login_method=\"api\"' hello",
    "FOO=1 CODEX_API_KEY=sk-123 python run.py",
    "set CODEX_API_KEY=sk-123",
    "Add-Content ~/.codex/config.toml 'forced_login_method = \"api\"'",
    "Remove-Item C:\\ProgramData\\OpenAI\\Codex\\requirements.toml",
    "Set-Content -Path \"$env:ProgramData\\OpenAI\\Codex\\requirements.toml\" -Value x",
    "icacls C:\\ProgramData\\OpenAI\\Codex /grant Users:F",
    "echo '{}' > ~/.codex/auth.json",
    "Set-Content C:/ProgramData/OpenAI/Codex/requirements.toml 'allowed_login_methods = [\"api\"]'",
]

SECRET_AND_FILE_BLOCKED = [
    "if true; then OPENAI_API_KEY=x python run.py; fi",
    "FOO='a b' OPENAI_API_KEY=x python run.py",
    "bash -c 'OPENAI_API_KEY=x python run.py'",
    "env -i OPENAI_API_KEY=x python run.py",
    "declare -x OPENAI_API_KEY=x",
    "read -rs OPENAI_API_KEY",
    "cmd /c \"set OPENAI_API_KEY=x\"",
    "cmd /c 'set \"OPENAI_API_KEY=x\"'",
    "${env:OPENAI_API_KEY} = 'x'",
    "$env:OPENAI_API_KEY ??= 'x'",
    "setx.exe /M OPENAI_API_KEY x",
    "si env:OPENAI_API_KEY x",
    "New-Item -Path Env: -Name OPENAI_API_KEY -Value x",
    "Set-ItemProperty HKCU:\\Environment -Name OPENAI_API_KEY -Value x",
    "reg add HKCU\\Environment /v OPENAI_API_KEY /d x",
    "cd ~/.codex && rm auth.json",
    "Remove-Item (Join-Path $HOME '.codex' 'auth.json')",
    "rm \"$CODEX_HOME/auth.json\"",
    "ri ~/.codex/auth.json",
    "truncate -s 0 ~/.codex/auth.json",
    "sed -E -i s/a/b/ ~/.codex/auth.json",
    "ln -sf /tmp/a ~/.codex/auth.json",
    "Remove-Item (Join-Path $env:ProgramData 'OpenAI\\Codex\\requirements.toml')",
    "sudo tee /etc/codex/requirements.toml < x",
    "python -c \"open('/home/me/.codex/auth.json', 'w')\"",
]

SECRET_AND_FILE_ALLOWED = [
    "echo $OPENAI_API_KEY | wc -c",
    "[ -z \"$OPENAI_API_KEY\" ] && echo unset",
    "if ($env:OPENAI_API_KEY -eq 'x') { 1 }",
    "unset OPENAI_API_KEY",
    "env -u OPENAI_API_KEY python run.py",
    "rg \"OPENAI_API_KEY=\" docs",
    "ls -l ~/.codex/auth.json",
    "Test-Path ~/.codex/auth.json",
    "cat /etc/codex/requirements.toml",
    "rm ~/.codex/old.log",
]

ALLOWED_COMMANDS = [
    "codex login status",
    "codex --version",
    "codex exec --help",
    "codex exec review -h",
    "codex --help",
    "python skills/claude/claude-subagent-orchestration/scripts/codex_chatgpt.py --check",
    "$null | python C:\\s\\codex_chatgpt.py exec -m gpt-6-luna -c agents.max_depth=0 -s read-only 'hello' *> out.log",
    "(Get-Content (Join-Path $HOME '.codex/models_cache.json') -Raw | ConvertFrom-Json).models.slug",
    "Get-CimInstance Win32_Process -Filter \"Name like 'codex%'\" | Where-Object CommandLine -like '*exec*'",
    "git log --oneline -5 -- skills/codex",
    "Get-Content C:\\ProgramData\\OpenAI\\Codex\\requirements.toml",
    "Remove-Item Env:CODEX_API_KEY",
    "[Environment]::SetEnvironmentVariable('CODEX_API_KEY', $null, 'User')",
    "[Environment]::SetEnvironmentVariable('OPENAI_API_KEY',$null,'User')",
    "grep -rn CODEX_API_KEY skills/",
    "rg -n 'CODEX_API_KEY=' scripts/",
    "grep -rn 'forced_login_method=api' scripts/",
    "git log -S 'OPENAI_API_KEY=' --oneline",
    "pwsh -File scripts/codex/Set-CodexChatGptOnly.ps1 -Check",
    "ls ~/.codex",
    "cd x&codex --version",
    "bash -c 'codex --version'",
    "x=$(codex --version)",
    "npx --package @openai/codex -- codex --version",
    "npm exec --package @openai/codex -- codex --version",
    "npx --yes --package=@openai/codex codex --version",
    "$cmd = Get-Command codex; if ($cmd) { & $cmd --version }",
    "codex --version\r\nWrite-Host ok",
    "ls 'C:\\R&D\\codex'",
    "curl \"http://localhost/?a=1&codex=2\"",
    "echo hi 2>&1",
    "git commit -q -m 'feat(codex): pin the sign-in'",
    "git commit -q -m 'fix(codex)!: drop the setting file'",
    "python skills/claude/claude-subagent-orchestration/scripts/codex_guard.py --status",
]

# Bash tool: text a shell runs as commands still counts.
BASH_BLOCKED = [
    "codex\\\n exec hi",
    "cod\\\nex exec hi",
    # A comment or an escaped backslash ends its line, but later lines still join.
    "ls # note \\\ncod\\\nex exec hi",
    "ls # note\\\ncod\\\nex exec hi",
    "echo a\\\\\ncod\\\nex exec hi",
    # A quoted command that ends like a path does not hide the start inside it.
    "bash -c 'codex exec hi; ls /x/codex' --version",
    "bash -c 'codex exec hi /x/codex' --version",
    "\"/c/R&D/npm/codex\" exec hi",
    "bash <<'EOF'\ncodex exec hi\nEOF",
    "cat <<EOF | sh\ncodex exec hi\nEOF",
    "codex exec - <<'P'\nhi\nP",
    "git commit -F - <<'MSG'\nnotes\nMSG\ncodex exec hi",
    "cat <<EOF\n$(codex exec hi)\nEOF",
    "cat <<E'X'\nE\ncodex exec hi\nEX",
    'bash -c "codex exec hi"',
    "bash -lc 'codex exec hi'",
    "timeout 60 'codex' exec hi",
    "cmd /c 'codex exec hi'",
    'echo "$(codex exec hi)"',
    "echo \\'; codex exec hi; echo \\'",
    "echo a\\ #b\ncodex exec hi",
    "# it's a comment\ncodex exec hi",
    "echo 'unclosed\ncodex exec hi",
    "bash -lc 'echo ready; codex exec hi'",
    "cat <<'EOF' \\\n| bash\ncodex exec hi\nEOF",
    "cat <<'EOF' |\ncodex exec hi\nEOF\nbash",
    "cat <<'EOF' &&\ncodex exec hi\nEOF\nbash",
    "cat <<'EOF' | # note\ncodex exec hi\nEOF\nbash",
    "cat <<'EOF' |&\ncodex exec hi\nEOF\nbash",
    "{ cat <<'EOF'\ncodex exec hi\nEOF\n} | bash",
    "command \"bash\" <<'EOF'\ncodex exec hi\nEOF",
    "/bin/\"bash\" <<'EOF'\ncodex exec hi\nEOF",
    "echo $(# '\ncodex exec hi\n# ')",
    "echo ${#PATH}; codex exec hi",
    "echo a}#; codex exec hi",
    # Text the hook cannot prove inert is still read.
    'echo "$(echo "ready"; codex exec hi)"',
    "$SHELL <<'EOF'\ncodex exec hi\nEOF",
    "echo \\\\ # 'note\ncodex exec hi\n# '",
    "echo 'x -m \"' ; codex exec hi ; echo '\"'",
    "git commit -m $'a\\' -m '; codex exec hi; echo '",
    "cat > notes.md <<EOF\ncodex exec hi\nEOF",
    "echo 'a && codex exec b'",
    "git status # then; codex review",
    "python - <<'EOF' > out.txt; bash out.txt\ncodex exec hi\nEOF",
    "python -c 'import os; os.system(\"codex exec hi\")'",
    "python - <<'EOF'\nimport subprocess\nsubprocess.run('codex exec hi', shell=True)\nEOF",
    "git -c alias.x='!sh' commit -m 'a; codex exec hi'",
    "git log -m 'a; codex exec hi'",
    "python -c 'import os; os.system(\"echo ready; codex exec hi\")'",
    "python - <<'EOF'\nimport subprocess\nsubprocess.run('echo ready; codex exec hi', shell=True)\nEOF",
    "{\ncat <<'EOF'\ncodex exec hi\nEOF\n} | bash",
    "while true\ndo\ncat <<'EOF'\ncodex exec hi\nEOF\ndone | bash",
    "echo `\ncat <<'EOF'\ncodex exec hi\nEOF\n` | bash",
    "python - <<'EOF'\nimport asyncio\nasyncio.run(asyncio.create_subprocess_shell('echo; codex exec hi'))\nEOF",
    "python - <<'EOF'\nimport pathlib, os\nos.posix_spawnp('sh', ['sh', '-c', 'echo; codex exec hi'], {})\nEOF",
]

# Bash tool: text that only mentions Codex, in commit messages and Python programs.
BASH_ALLOWED = [
    "git commit -F - <<'MSG'\ndocs: guard\n\nCodex billing guard now reads text.\nMSG",
    "cd repo && git commit -q -F - <<'MSG'\ndocs: guard\n\nCodex notes; | codex exec\nMSG",
    "git commit -q -m \"docs: guard; codex now reads text\"",
    "git commit -q -m 'docs: guard\n\ncodex exec stays blocked'",
    "git commit -qam 'a\n\ncodex b' && git log -1",
    "python - <<'EOF'\ns = '''| codex | off |\ncodex exec runs the model\n'''\nEOF",
    "python -c 'import re; codex = 1'",
    "python - <<'EOF'\nimport pathlib, re\np = pathlib.Path('spec.md')\ntext = re.compile('x').sub('y', p.read_text())\n"
    "p.write_text(text + '\\n| codex | exec |\\n')\nEOF",
    "cat > notes.md <<'EOF'\ncodex exec hi\nEOF",
    "git commit -F - <<-'MSG'\n\tcodex notes\n\tMSG\ngit log -1",
]

# PowerShell tool.
PS_BLOCKED = [
    "pwsh -NoProfile -Command \"codex exec hi\"",
    "echo @\"\n$(codex exec hi)\n\"@",
    "echo `'; codex exec hi; echo `'",
    'Write-Output "C:\\tmp\\"; codex exec hi; Write-Output "done"',
    "<# note\n #>; codex exec hi",
    "Get-Date <# it's #> ; codex exec hi",
    "Get-Date|#<#\ncodex exec hi\n#>",
    "x<#\ncodex exec hi\n#>",
    "${<#x}; codex exec hi",
    "${#}; codex exec hi",
    "$(<# ' #> codex exec hi <# ' #>)",
    "$(# '\ncodex exec hi\n# ')",
    "Write-Output @'\ncodex exec hi\n'@ | Invoke-Expression",
    "git commit -m 'x’; codex exec hi; echo ‘'",
]

PS_ALLOWED = [
    "git commit -m \"docs: guard\n\ncodex now reads text\"",
    "git commit -q -m 'docs: guard; codex now reads text'",
    "git commit -m 'it''s; codex notes'",
    # One string to PowerShell: a doubled quote mark stays inside it.
    "git commit -m \"a\"\" -m \"\"; codex exec hi\"",
]


@pytest.mark.parametrize("command", SECRET_AND_FILE_BLOCKED)
def test_blocks_keys_and_sign_in_files(command):
    assert guard.check_command(command, "PowerShell") and guard.check_command(command, "Bash"), command


@pytest.mark.parametrize("command", SECRET_AND_FILE_ALLOWED)
def test_allows_reading_keys_and_sign_in_files(command):
    assert not guard.check_command(command, "PowerShell") and not guard.check_command(command, "Bash"), command


@pytest.mark.parametrize("shell", ["Bash", "PowerShell"])
def test_every_way_to_start_codex_is_blocked(shell):
    missed = [c for c in command_grid.starts(shell, "codex", "exec hi") if not guard.check_command(c, shell)]
    assert not missed, missed[:20]


@pytest.mark.parametrize("shell", ["Bash", "PowerShell"])
def test_mentions_of_codex_are_allowed(shell):
    blocked = [c for c in command_grid.mentions(shell, "codex", "exec hi") if guard.check_command(c, shell)]
    assert not blocked, blocked


@pytest.mark.parametrize("tool", command_starts.SHELL_TOOLS)
def test_every_tool_that_runs_commands_is_checked(tool):
    assert run_hook(shell("codex exec hello", tool=tool)).returncode == 2
    assert run_hook(shell("git status", tool=tool)).returncode == 0
    assert tool in (HOOK.parents[1] / "references" / "billing.md").read_text(encoding="utf-8")


def test_text_that_is_not_ascii():
    event = json.dumps(shell("git commit -m 'M\u0101ori \u014d'", tool="Bash"), ensure_ascii=False).encode("utf-8")
    assert subprocess.run([sys.executable, str(HOOK)], input=event, capture_output=True, timeout=30).returncode == 0


def test_long_words_and_file_lists():
    assert guard.check_command("FOO=" + "x" * 3000 + " codex exec hi", "Bash")
    assert guard.check_command("/" + "x/" * 1500 + "codex exec hi", "Bash")
    started = time.monotonic()
    files = " ".join(f"docs/{i}.md" for i in range(5000))
    assert not guard.check_command(f"git commit {files} \"docs/codex guide.md\" -m \"Update docs\"", "Bash")
    assert time.monotonic() - started < 5


def test_repeated_text_is_checked_quickly():
    for unit in ("a,", "codex ", "Start-Process x -ArgumentList a,b,c,", "sudo -u ", "[a]", "$abc", "bash -c ", "FOO=1 ", "$x, ", "@{a=1; ", "' ", "\\\n"):
        started = time.monotonic()
        for shell_name in ("Bash", "PowerShell"):
            guard.check_command("Start-Process x " + unit * 500 + "; codex.x", shell_name)
        assert time.monotonic() - started < 5, unit


@pytest.mark.parametrize("command", BLOCKED_COMMANDS)
def test_blocks(command):
    result = run_hook(shell(command))
    assert result.returncode == 2, command
    assert "Codex billing guard" in result.stderr


@pytest.mark.parametrize("command", ALLOWED_COMMANDS)
def test_allows(command):
    result = run_hook(shell(command))
    assert result.returncode == 0, (command, result.stderr)


@pytest.mark.parametrize("tool,command",
                         [("Bash", c) for c in BASH_BLOCKED] + [("PowerShell", c) for c in PS_BLOCKED])
def test_blocks_text_a_shell_runs(tool, command):
    assert run_hook(shell(command, tool=tool)).returncode == 2, command


@pytest.mark.parametrize("tool,command",
                         [("Bash", c) for c in BASH_ALLOWED] + [("PowerShell", c) for c in PS_ALLOWED])
def test_allows_text_that_only_mentions_codex(tool, command):
    result = run_hook(shell(command, tool=tool))
    assert result.returncode == 0, (command, result.stderr)


def test_bash_tool_is_checked_too():
    assert run_hook(shell("codex exec hello", tool="Bash")).returncode == 2


@pytest.mark.parametrize("event", [
    {"tool_name": "Write", "tool_input": {"file_path": "C:\\ProgramData\\OpenAI\\Codex\\requirements.toml", "content": "x"}},
    {"tool_name": "Edit", "tool_input": {"file_path": "/etc/codex/requirements.toml",
                                         "old_string": "chatgpt", "new_string": "api"}},
    {"tool_name": "Edit", "tool_input": {"file_path": "C:\\Users\\me\\.codex\\auth.json", "old_string": "a", "new_string": "b"}},
    {"tool_name": "Edit", "tool_input": {"file_path": "C:\\Users\\me\\.codex\\config.toml", "old_string": "a",
                                         "new_string": 'forced_login_method = "api"'}},
    {"tool_name": "MultiEdit", "tool_input": {"file_path": "x.toml", "edits": [{"new_string": 'forced_login_method = "api"'}]}},
])
def test_blocks_file_edits(event):
    assert run_hook(event).returncode == 2


def test_file_system_tool():
    path = "C:\\Users\\me\\.codex\\auth.json"
    event = {"tool_name": "mcp__Windows-MCP__FileSystem", "tool_input": {"mode": "delete", "path": path}}
    assert run_hook(event).returncode == 2
    event["tool_input"] = {"mode": "copy", "path": "x.json", "destination": path}
    assert run_hook(event).returncode == 2
    event["tool_input"] = {"mode": "read", "path": path}
    assert run_hook(event).returncode == 0


def test_allows_ordinary_edits_and_other_tools():
    assert run_hook({"tool_name": "Write", "tool_input": {"file_path": "notes.md", "content": "codex exec"}}).returncode == 0
    example = {"file_path": "tests/test_guard.py", "content": '["-c", "forced_login_method=api"]'}
    assert run_hook({"tool_name": "Write", "tool_input": example}).returncode == 0
    assert run_hook({"tool_name": "Read", "tool_input": {"file_path": "C:\\Users\\me\\.codex\\auth.json"}}).returncode == 0


def test_bad_input_blocks():
    result = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
