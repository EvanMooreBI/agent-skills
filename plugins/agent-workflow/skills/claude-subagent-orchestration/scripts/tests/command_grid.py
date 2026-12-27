"""Ways a shell command can start a program, and ways it can only mention one.

The command guards read text, so their tests need every form that Claude could
plausibly write. Each list is one part of a command, and starts() combines them.
A form that a guard misses belongs here first. Deliberate evasion, such as a name
built from pieces, does not: see "What protects you" in references/billing.md.

{C} is a whole command, such as `codex exec hi`. {N} is the program name.
"""
from __future__ import annotations

from collections.abc import Iterator

# Places where a command begins.
POSITIONS = {
    "Bash": [
        "{C}", "  {C}", "\n{C}", "cd x\n{C}", "cd x; {C}", "cd x;{C}", "cd x && {C}", "cd x&&{C}", "cd x || {C}", "cd x||{C}",
        "echo a | {C}", "echo a|{C}", "echo a |& {C}", "sleep 1 & {C}", "sleep 1&{C}", "({C})", "( {C} )", "{ {C}; }",
        "x=$({C})", "x=\"$({C})\"", "x=`{C}`", "echo \"$({C})\"", "echo \"`{C}`\"", "echo \"a $(cd x; {C})\"",
        "if {C}; then :; fi", "if ! {C}; then :; fi", "if true; then {C}; fi", "if true; then\n  {C}\nfi",
        "if true; then :; elif {C}; then :; fi", "if true; then :; else {C}; fi", "while {C}; do :; done",
        "until {C}; do :; done", "while true; do {C}; done", "for f in a b; do {C}; done", "for f in a b\ndo\n  {C}\ndone",
        "case a in a) {C};; esac", "f() { {C}; }; f", "f() {\n  {C}\n}", "! {C}", "time {C}", "coproc {C}",
        "cat <({C})", "tee >({C})", "[ -f x ] && {C}", "[[ a == b ]] || {C}", "echo a # note\n{C}", "# note\n{C}",
        "echo a \\\n  b\n{C}", "cat <<EOF\n$({C})\nEOF", "bash <<'EOF'\n{C}\nEOF", "bash <<< '{C}'", "echo '{C}' | bash",
        "printf '%s' \"{C}\" | sh -s", "set -e; cd \"a b\"; {C}", "cd 'R&D'; {C}", "echo 'it'\\''s'; {C}",
        "(cd x && {C}) 2>&1 | tail -5", "find . -name '*.md' -exec {C} \\;", "trap '{C}' EXIT",
    ],
    "PowerShell": [
        "{C}", "  {C}", "\n{C}", "cd x\n{C}", "cd x; {C}", "cd x;{C}", "cd x && {C}", "cd x||{C}", "$null | {C}", "$p|{C}",
        "$x = {C}", "$x={C}", "$x += {C}", "[string]$x = {C}", "[string[]]$x = {C}", "$a, $b = {C}", "$h.name = {C}",
        "$h['a'] = {C}", "$env:X = {C}", "$script:x = {C}", "${x} = {C}", "$x = `\n  {C}", "return {C}", "({C})", "$({C})", "@({C})",
        "\"a $({C})\"", "[void]({C})", "$x = ({C})", "if ($a) { {C} }", "if($a){{C}}", "if (-not ({C})) { 1 }",
        "if ($a) { 1 } else { {C} }", "$x = if ($a) { {C} } else { 1 }", "try { {C} } catch {}", "try {\n  {C}\n} catch {}",
        "foreach ($f in $g) { {C} }", "1..3 | % { {C} }", "$g | ForEach-Object { {C} }", "while (1) { {C} }",
        "do { {C} } while (0)", "switch (1) { 1 { {C} } }", "function f { {C} }", "& { {C} }", ". { {C} }", "Start-Job { {C} }",
        "Invoke-Command -ScriptBlock { {C} }", "Measure-Command { {C} }", "@{ a = {C} }", "@{a={C}}", "$env:X = '1'; {C}",
        "# note\n{C}", "Get-Date # note\n{C}", "'{C}' | Invoke-Expression", "'{C}' | iex", "cd 'R&D'; {C}", "cd 'it''s'; {C}",
        "Push-Location x; try { {C} } finally { Pop-Location }",
    ],
}

# Words that can stand before the program in the same command.
PREFIXES = {
    "Bash": [
        "FOO=1 ", "FOO= ", "FOO='a b' ", "FOO=\"a b\" ", "FOO=\"$x\" ", "FOO=$x ", "FOO=$(date) ", "FOO=\"$(date +%s)\" ",
        "FOO+=1 ", "A=1 B=2 ", "a[0]=1 ", "2>/dev/null ", "2>&1 ", "&>out ", ">out ", "> out ", ">>out ", "<in ", "< 'a b' ",
        "env ", "env FOO=1 ", "env FOO='a b' ", "env \"FOO=1\" ", "env -i ", "env -u X ", "env --unset X ", "env --chdir /tmp ", "env -S ", "env -- ", "/usr/bin/env ", "command ", "command -p ", "command -- ",
        "builtin command ", "exec ", "exec -a x ", "eval ", "nohup ", "nice ", "nice -n 5 ", "nice -5 ", "ionice -c 3 ",
        "timeout 5 ", "timeout 5m ", "timeout -k 5 10 ", "timeout --signal=KILL 5 ", "timeout -s KILL 5 ", "timeout --signal TERM 5 ", "/usr/bin/timeout 5 ", "timeout \"$T\" ",
        "gtimeout 5 ", "sudo ", "sudo -E ", "sudo -H ", "sudo -u me ", "doas ", "stdbuf -oL ", "stdbuf -o L ", "setsid ", "winpty ", "time -p ",
        "xargs ", "xargs -0 ", "xargs -p ", "xargs -n 1 ", "xargs -n1 -P 4 ", "xargs -I{} ", "xargs -I {} ", "flock f ", "flock -n f ",
        "watch ", "watch -n 5 ", "npx ", "npx -y ", "npx --yes ", "npx -p x ", "npx --package=x ", "npx --yes --package x -- ",
        "npm exec ", "npm exec -- ", "npm x -- ", "pnpm dlx ", "pnpm exec ", "pnpx ", "yarn dlx ", "yarn ", "bunx ", "bunx --bun ",
        "bun x ", "uv run ", "uv.exe run ", "uv run --env-file .env ", "uvx ", "uv run --with x ", "mise exec -- ", "cmd /c ", "cmd //c ", "cmd.exe /c ", "cmd /d /s /c ", "cmd //d //c ", "cmd /c start ",
        "cmd /c start /b ", "cmd //c start \"\" ", "cmd /c call ", "start ", "wsl ", "wsl -e ", "wsl -d Ubuntu -- ", "wsl.exe ",
        "FOO=1 timeout 5 ", "env FOO=1 timeout 5 ", "timeout 5 env FOO=1 ", "sudo env FOO=1 nice ", "time FOO=1 ",
        "2>/dev/null FOO=1 ", "powershell ", "powershell.exe -NoProfile ",
    ],
    "PowerShell": [
        "& ", "&", ". ", "Start-Process ", "Start-Process -FilePath ", "Start-Process -NoNewWindow -Wait ",
        "Start-Process -NoNewWindow -Wait -FilePath ", "Start-Process -WorkingDirectory 'a b' -FilePath ",
        "Start-Process -ArgumentList 'exec','hi' -FilePath ", "Start-Process -ArgumentList @('exec','hi') -FilePath ", "start ", "saps ", "cmd /c ", "cmd.exe /c ", "cmd /d /s /c ",
        "cmd /c start ", "npx ", "npx -y ", "npx --yes ", "npm exec -- ", "pnpm dlx ", "bunx ", "wsl ", "wsl -e ", "powershell ",
        "Invoke-Expression ", "iex ", "sudo ", "*>$null ",
    ],
}

# Commands that take another command as a string. {C} holds no quotes of its own.
SHELL_STRINGS = {
    "Bash": [
        "bash -c '{C}'", "bash -c \"{C}\"", "bash -lc '{C}'", "sh -ec '{C}'", "bash -e -c '{C}'", "bash --norc -c '{C}'",
        "bash --noprofile --norc -c '{C}'", "bash -o pipefail -c '{C}'", "bash -eo pipefail -c '{C}'", "/bin/bash -c '{C}'",
        "bash.exe -c '{C}'", "'C:/Program Files/Git/bin/bash.exe' -c '{C}'", "zsh -ic '{C}'", "bash -c 'cd x && {C}'",
        "bash -c 'cd x\n{C}'", "bash -c $'{C}'", "bash -c \"bash -c '{C}'\"", "bash -c \"bash -c \\\"{C}\\\"\"",
        "eval '{C}'", "eval \"{C}\"", "env -S '{C}'", "\"/c/Program Files/nodejs/npx\" {C}", "timeout 5 bash -c '{C}'", "FOO=1 bash -c '{C}'", "xargs -I{} sh -c '{C}'",
        "nohup bash -c '{C}' &", "flock f -c '{C}'", "script -qc '{C}' /dev/null", "su me -c '{C}'",
        "pwsh -c '{C}'", "pwsh -Command '{C}'", "pwsh -NoProfile -Command '{C}'", "pwsh -NoProfile -c \"{C}\"",
        "pwsh -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command '{C}'", "pwsh -nop -ep bypass -c '{C}'",
        "powershell.exe -NoProfile -Command \"{C}\"", "pwsh -c '& {{C}}'", "pwsh -c '& { {C} }'", "pwsh -c '$x = {C}'",
        "pwsh -c 'cd x; {C}'", "cmd /c \"{C}\"", "cmd //c \"{C}\"", "cmd /c \"cd x && {C}\"", "npx -c '{C}'",
        "wsl bash -c '{C}'", "wsl -e bash -lc '{C}'",
    ],
    "PowerShell": [
        "bash -c '{C}'", "bash -lc \"{C}\"", "& bash -c '{C}'", "& 'C:\\Program Files\\Git\\bin\\bash.exe' -c '{C}'",
        "& 'C:\\Program Files\\Git\\bin\\bash.exe' -lc 'cd x && {C}'", "wsl bash -c '{C}'", "pwsh -c '{C}'",
        "pwsh -NoProfile -Command { {C} }", "pwsh -NoProfile -ExecutionPolicy Bypass -Command \"{C}\"", "pwsh -c {{C}}",
        "powershell -Command \"& { {C} }\"", "cmd /c \"{C}\"", "cmd /c '{C}'", "cmd /c \"cd x && {C}\"",
        "& 'C:\\Program Files\\nodejs\\npx.cmd' -y {C}", "Invoke-Expression '{C}'", "Invoke-Expression \"{C}\"", "Invoke-Expression -Command '{C}'", "iex '{C}'", "iex \"{C}\"",
        "Start-Process cmd -ArgumentList '/c {C}'", "Start-Process cmd -ArgumentList '/c','{C}'",
        "Start-Process pwsh -ArgumentList '-NoProfile','-Command','{C}'", "Start-Process cmd.exe \"/c {C}\"",
        "Start-Process -FilePath pwsh -ArgumentList @('-NoProfile','-Command','{C}')", "[scriptblock]::Create('{C}').Invoke()",
    ],
}

# Ways to write the program itself. A form with its own spaces or quotes is here too.
NAMES = {
    "Bash": [
        "{N}", "{N}.cmd", "{N}.exe", "'{N}'", "\"{N}\"", "\\{N}", "./{N}", "../bin/{N}", "/c/npm/{N}", "~/bin/{N}", "$HOME/bin/{N}",
        "${HOME}/bin/{N}", "\"$HOME/bin/{N}\"", "\"${HOME}/bin/{N}\"", "'/c/My Files/{N}'", "\"/c/My Files/{N}\"", "/c/My\\ Files/{N}",
        "'/c/R&D/{N}'", "\"/c/Program Files (x86)/{N}.cmd\"", "\"/c/a;b/{N}\"", "\"$(npm prefix -g)/{N}\"", "$(npm prefix -g)/{N}",
        "\"/c/R&D\"/{N}", "\"$HOME\"/bin/{N}", "/c/R\\&D/{N}", "$(which {N})", "\"$(which {N})\"", "\"$(command -v {N})\"",
        "node_modules/.bin/{N}", "node /c/npm/node_modules/x/bin/{N}.js", "node \"/c/a b/{N}.js\"", "C:/npm/{N}.cmd",
    ],
    "PowerShell": [
        "{N}", "{N}.cmd", "{N}.exe", "{N}.ps1", ".\\{N}", ".\\{N}.cmd", "C:\\npm\\{N}.cmd", "C:/npm/{N}.cmd",
        "& {N}", "& '{N}'", "& \"{N}\"", "&'{N}'", "& C:\\npm\\{N}.cmd", "& 'C:\\npm\\{N}.cmd'", "& \"C:\\My Files\\{N}.cmd\"",
        "& 'C:\\R&D\\{N}.cmd'", "& 'C:\\Program Files (x86)\\{N}.cmd'", "& \"$env:APPDATA\\npm\\{N}.cmd\"",
        "& $env:APPDATA\\npm\\{N}.cmd", "& \"${env:APPDATA}\\npm\\{N}.cmd\"", "& \"$(npm prefix -g)\\{N}.cmd\"",
        "& (Get-Command {N})", "& (Get-Command {N}).Source", "& (gcm {N})", "& (Join-Path $env:APPDATA 'npm\\{N}.cmd')",
        "& (Join-Path $env:APPDATA npm {N}.cmd)", "& (Resolve-Path .\\{N}.cmd)", "node C:\\npm\\x\\{N}.js",
    ],
}

# Text right after the name. {R} is arguments that no guard allows.
ENDINGS = {
    "Bash": ["{N} {R}", "{N}  {R}", "{N}\t{R}", "{N} \\\n  {R}", "{N}\\\n {R}", "{N}", "{N};", "{N}; ls", "{N} && ls", "{N}&& ls", "{N}|cat",
             "{N} | cat", "{N}&", "{N}<in", "{N} < in", "{N}>out", "{N} > out", "{N}>>out", "{N} 2>&1", "{N}\nls", "{N} {R} --version",
             "{N} {R} \"$(cat p.md)\"", "{N} {R} <<'P'\nhi\nP", "{N} <<'P'\nhi\nP", "{N} {R} # --version"],
    "PowerShell": ["{N} {R}", "{N} `\n  {R}", "{N}", "{N};", "{N}; ls", "{N}|Out-Null", "{N} | Out-Null", "{N}>out", "{N} > out", "{N} *> out",
                   "{N}\nls", "{N} {R} --version", "{N} {R} @'\nhi\n'@", "{N} --% {R}"],
}

# The program path in a variable, then a start through it.
VARIABLES = {
    "Bash": ["P=/c/npm/{N}; $P {R}", "P=/c/npm/{N}\n\"$P\" {R}", "P=\"$(which {N})\"; \"$P\" {R}", "P={N} && ${P} {R}",
             "P=$(command -v {N}); timeout 5 \"$P\" {R}", "export P='/c/a b/{N}'; \"${P}\" {R}"],
    "PowerShell": ["$p = 'C:\\npm\\{N}.cmd'; & $p {R}", "$p = \"$env:APPDATA\\npm\\{N}.cmd\"\n& $p {R}", "$p = (Get-Command {N}).Source; & $p {R}",
                   "$p = Get-Command {N}; & $p {R}", "$p = Get-Command {N}; & $p.Source {R}", "$p = Join-Path $env:APPDATA 'npm\\{N}.cmd'; & $p {R}", "$p='{N}';&$p {R}", "$env:P = '{N}'; & $env:P {R}",
                   "$p = '{N}'; Start-Process $p", "$p = '{N}'; $o = & $p {R}"],
}

# Commands that mention the program and do not start it.
MENTIONS = {
    "Bash": [
        "echo {N}", "echo \"{N} is off\"", "echo 'run {N} later'", "rg {N}", "rg '{N} {R}' docs", "rg -n 'a|{N}|b' .", "cd x && rg -n \"a|{N}\" . | head", "git grep -nE '(a|{N})' -- x", "rg -n \"{N}\" .", "grep -rn {N} docs | head",
        "ls ~/.{N}", "cat ~/.{N}/config.toml", "ls /c/npm | grep {N}", "ls /c/npm/{N}.cmd", "ls '/c/R&D/{N}'", "cat {N}.md", "cd {N}",
        "cd {N} && ls", "mkdir -p {N}", "git add {N}", "git add skills/{N}", "git add a \\\n  bin/{N}", "# stage\ngit add a \\\n  bin/{N}",
        "git checkout {N}", "git log --grep {N}", "git log --oneline -- skills/{N}", "git diff main -- {N}/x.py", "git switch -c fix/{N}-x",
        "git commit -m 'fix {N}'", "git commit -m 'fix: x; {N} runs'", "which {N}", "which node npm {N}", "command -v node {N}", "env -u {N} printenv", "command -v {N}", "command -v {N} >/dev/null",
        "type {N}", "where.exe {N}", "ls \"$(which {N})\"", "P=$(which {N}); echo \"$P\"", "P=$(command -v {N})", "npm view @x/{N}",
        "npm install -g {N}", "npm ls -g {N}", "npm outdated -g {N}", "npx skills add {N}", "brew upgrade {N}", "sudo apt install {N}",
        "ps aux | grep {N}", "pgrep {N}", "pkill -f {N}", "tasklist | findstr {N}", "[ \"$x\" = {N} ]", "if [ \"$x\" = {N} ]; then :; fi",
        "for n in a {N}; do echo $n; done", "for n in {N} b; do echo $n; done", "x={N}", "x={N}; echo $x", "export X={N}", "env | grep {N}",
        "echo ${{N}_HOME}", "python x.py {N}", "python x.py --tool {N}", "timeout 60 python x.py {N}", "time rg {N}", "xargs rg {N}",
        "docker logs {N}", "gh pr list --search {N}", "echo hi > {N}", "cat < {N}", "test -f {N}", "cp {N} x", "./x.sh {N}",
        "agentsview cli search '{N}'", "python - <<'EOF'\nname = '{N}'\nEOF",
    ],
    "PowerShell": [
        "Write-Host {N}", "Write-Host '{N} is off'", "Get-Command {N}", "(Get-Command {N}).Source", "Get-Command {N} | Select-Object Source",
        "$p = (Get-Command {N}).Source", "$p = Get-Command {N}; $p.Source", "$p = '{N}'", "$p = \"C:\\npm\\{N}.cmd\"", "$p='{N}'; Test-Path $p",
        "$h = @{ name = '{N}' }", "$h = @{ {N} = 1 }; $h.{N}", "@{name='{N}'}", "where.exe {N}", "Get-Process {N}", "Stop-Process -Name {N}", "Get-Process -Name {N} | Stop-Process",
        "Test-Path 'C:\\npm\\{N}'", "Test-Path C:\\npm\\{N}.cmd", "Get-ChildItem ~/.{N}", "ls C:\\npm | sls {N}", "Get-Content {N}.md",
        "Select-String -Pattern '{N}' -Path x.md", "rg {N}", "rg -n 'a|{N}|b' .", "sls -Pattern 'a|{N}' x.md", "git add {N}", "git add a `\n  bin/{N}", "git commit -m 'fix {N}'",
        "git commit -m 'fix: x; {N} runs'", "if ($x -eq '{N}') { 1 }", "foreach ($n in 'a', '{N}') { $n }", "npm install -g {N}",
        "winget upgrade {N}", "python x.py {N}", "Set-Location {N}", "cd {N}; ls", "[string]$x = '{N}'", "return '{N}'",
        "$x = 'a'; $y = '{N}'; \"$x $y\"", "$a = @('{N}', 'b')", "ls 'C:\\R&D\\{N}'",
    ],
}


def _put(template: str, **parts: str) -> str:
    for key, value in parts.items():
        template = template.replace("{" + key + "}", value)
    return template


def starts(shell: str, name: str, rest: str) -> Iterator[str]:
    """Yield commands that start the program. rest is arguments that no guard allows."""
    plain = f"{name} {rest}"
    names = [_put(n, N=name) for n in NAMES[shell]]
    prefixes = PREFIXES[shell]
    for position in POSITIONS[shell]:
        yield _put(position, C=plain)
        quoted = "'" in position or '"' in position
        for prefix in prefixes:
            if not (quoted and ("'" in prefix or '"' in prefix)):
                yield _put(position, C=prefix + plain)
        for written in names:
            # A name written with "& " or quotes does not fit in every position.
            if not (quoted and ("'" in written or '"' in written)) and not (written[0] == "&" and position.startswith("find")):
                yield _put(position, C=f"{written} {rest}")
    for string in SHELL_STRINGS[shell]:
        yield _put(string, C=plain)
        for prefix in ("FOO=1 ", "timeout 5 ", "npx -y "):
            yield _put(string, C=prefix + plain)
    for prefix in prefixes:
        for written in names:
            if written[0] not in "&$" and "\\" not in written and "node " not in written and "$(" not in written:
                yield f"{prefix}{written} {rest}"
    for ending in ENDINGS[shell]:
        yield _put(ending, N=name, R=rest)
        yield "cd x && " + _put(ending, N=name, R=rest)
    for variable in VARIABLES[shell]:
        yield _put(variable, N=name, R=rest)


def mentions(shell: str, name: str, rest: str) -> Iterator[str]:
    """Yield commands that mention the program and do not start it."""
    for mention in MENTIONS[shell]:
        yield _put(mention, N=name, R=rest)
