"""Find the commands in shell text that start a given program.

The Claude Code hooks that guard Codex and OpenCode share this module. They see only
the text of a Bash or PowerShell command, so this is a careful reader and not a shell:
- It knows where a command can begin, the words that can stand before a program, such as
  assignments, redirections, and launchers, and the ways to write a program's path.
- It reads a string that goes to another shell, such as after bash -c, as commands too.
- It follows a variable that is set to the program's path in the same command.
When it is not sure, it reports a start. Tests run it over tests/command_grid.py, which
lists every form it must find. It does not see a program that a script starts, or a name
that is built from pieces, encoded, or hidden behind an alias.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from functools import lru_cache
from typing import NamedTuple

# The hook skips only text that it can prove is not run: a commit message
# after git ... -m, a Python program after python -c, an argument to a
# search command such as rg, and the body of a heredoc with a quoted delimiter that git, python, cat, or tee reads. On
# anything it cannot parse with certainty, it stops skipping and reads the
# rest of the command.
# git commit, tag, and notes take a message as data. A git option such as -c
# could define an alias that runs it, so only plain forms count.
_GIT_MESSAGE = r"git\s+(?:commit|tag|notes\s+(?:add|append))\b"
_PYTHON = r"(?:python3?|py)(?:\s+-\w+)*"
# A search pattern, as in rg 'a|b'. rg --pre and git grep
# --open-files-in-pager name a program to run.
_SEARCH = r"(?:rg|(?:git\s+)?grep|egrep|findstr|select-string|sls)\b(?!.*\s--(?:pre|open)\b)"
_MESSAGE_ARGUMENT = re.compile(
    rf"^\s*(?:{_GIT_MESSAGE}.*(?<!\S)(?:-[a-z]*m|--message)|(?P<py>{_PYTHON}\s+-c)|{_SEARCH}[^{{}}]*)(?:\s+|=)$",
    re.IGNORECASE | re.DOTALL)
_SAFE_HEREDOC_LINE = re.compile(
    r"^\s*(?:cd\s+(?:'[^'\n]*'|[^\s;&|$`'\"\\]+)\s*&&\s*)?"
    rf"(?:{_GIT_MESSAGE}|(?P<py>{_PYTHON}\s+-)|cat|tee)(?=\s)[^;&|$`(){{}}\\\n#<]*"
    r"<<-?[ \t]*(?:'(?P<single>[\w.-]+)'|\"(?P<double>[\w.-]+)\")[^;&|$`(){}\\\n#<]*$",
    re.IGNORECASE)
# A Python program that can start a process, or run code it builds, is read.
# The call names have no leading word boundary, so create_subprocess_exec(
# and posix_spawn( match too.
_PYTHON_RUNS_CODEX = re.compile(
    r"(?:subprocess|spawn\w*|popen\w*|system|exec\w*|eval|startfile|getattr|globals|open_code|__import__)\s*\("
    r"|\b(?:import|from)\b[^\n]*\b(?:os|subprocess|pty|ctypes|runpy|importlib|multiprocessing|asyncio|"
    r"builtins|shutil|sys)\b|\b(?:os|sys|builtins|__builtins__)\s*\.",
    re.IGNORECASE)
# A heredoc inside a group, subshell, or compound command can reach a shell
# through a pipe after its closing word, so text before it must have none.
_COMPOUND = re.compile(r"[{(]|\b(?:do|then|else|elif|if|while|until|for|case|select|function)\b")
# PowerShell also reads typographic quote marks as quotes.
_SMART_QUOTES = "\u2018\u2019\u201a\u201b\u201c\u201d\u201e"
_SEPARATORS = ";&|()\n"


def _blank(chars: list[str], start: int, end: int) -> None:
    for index in range(start, end):
        if chars[index] != "\r":
            chars[index] = "_"


def _heredoc_end(command: str, body_start: int, tag: str, strip_tabs: bool) -> int | None:
    """Return the index of the end of the terminator line, or None when it is missing."""
    position = body_start
    while True:
        newline = command.find("\n", position)
        line_end = len(command) if newline == -1 else newline
        line = command[position:line_end].rstrip("\r")
        if (line.lstrip("\t") if strip_tabs else line) == tag:
            return line_end
        if newline == -1:
            return None
        position = newline + 1


def _mask_inert_text(command: str, tool: str) -> str:
    """Replace text that is provably not run as a command with underscores.

    Underscores also replace newlines in that text, so no separator survives.
    """
    bash = tool == "Bash"
    if not bash and any(mark in command for mark in _SMART_QUOTES):
        return command
    escape = "\\" if bash else "`"
    chars = list(command)
    segment_start = 0
    line_start = 0
    index = 0
    length = len(command)
    while index < length:
        char = command[index]
        if char in (escape, "`", "#") or (char == "$" and command[index + 1:index + 2] in ("(", "{", "'", '"')):
            break
        if not bash and (command.startswith("<#", index) or command.startswith("@'", index)
                         or command.startswith('@"', index)):
            break
        if char == "<" and command.startswith("<<", index):
            if not bash:
                break
            line_end = command.find("\n", index)
            if line_end == -1:
                break
            safe = _SAFE_HEREDOC_LINE.match(command[line_start:line_end].rstrip("\r"))
            if not safe or _COMPOUND.search(command[:line_start]):
                break
            tag = safe.group("single") or safe.group("double")
            strip_tabs = command[index:index + 3] == "<<-"
            end = _heredoc_end(command, line_end + 1, tag, strip_tabs)
            if end is None:
                break
            if safe.group("py") and _PYTHON_RUNS_CODEX.search(command[line_end + 1:end]):
                break
            _blank(chars, line_end + 1, end)
            index = segment_start = line_start = min(end + 1, length)
            continue
        if char in "'\"":
            closing = command.find(char, index + 1)
            # In PowerShell a doubled quote mark stands for one inside the string.
            while not bash and closing != -1 and command[closing + 1:closing + 2] == char:
                closing = command.find(char, closing + 2)
            if closing == -1:
                break
            body = command[index + 1:closing]
            if char == '"' and any(mark in body for mark in ("$", "`", "\\")):
                break
            argument = _MESSAGE_ARGUMENT.match(command[segment_start:index])
            if argument and not (argument.group("py") and _PYTHON_RUNS_CODEX.search(body)):
                _blank(chars, index + 1, closing)
            index = closing + 1
            continue
        if char in _SEPARATORS:
            segment_start = index + 1
            if char == "\n":
                line_start = index + 1
        index += 1
    return "".join(chars)


def _join_lines(text: str, mark: str, space: str, comments: bool) -> str:
    """Join each line that ends in an unescaped mark to the next one, with space between.

    With comments, a line that seems to hold a comment is not joined, because a
    comment ends at its newline.
    """
    lines = text.split("\n")
    joined = []
    for line in lines[:-1]:
        body = line.rstrip("\r")
        marks = len(body) - len(body.rstrip(mark))
        if marks % 2 and not (comments and re.search(r"(?:^|[\s;|&()])#", body)):
            joined.append(body[:-1] + space)
        else:
            joined.append(line + "\n")
    return "".join(joined) + lines[-1]


# The tools that run a shell command, and the shell that reads it. The hook's matcher in
# settings.json must name the same tools.
SHELL_TOOLS = {
    "Bash": "Bash",
    "Monitor": "Bash",
    "PowerShell": "PowerShell",
    "mcp__Windows-MCP__PowerShell": "PowerShell",
    "mcp__terminal__run_in_terminal": "PowerShell",
}
# Text at the start of a command that certainly parses as plain words, whole quoted
# strings, escapes, and comments. It ends at anything else, such as $(...).
_PLAIN = {
    "Bash": re.compile(r"""(?<![^\s;|&()])\#[^\n]*|[^'"`\\\#<$]+|'[^'\n]*'|"(?:[^"`\\$\n]|\$\w)*"|\$\w|\\[\s\S]"""),
    "PowerShell": re.compile(r"""(?<![^\s;|&(){}])\#[^\n]*|(?:(?!--%)[^'"`\#<$@\u2018-\u201e])+|'[^'\n]*'"""
                             r"""|"(?:[^"`$\n\u201c-\u201e]|\$\w)*"|\$\w|`(?:\r\n|[\s\S])"""),
}
# A quoted string that is piped to a shell, such as echo 'ls' | bash.
_PIPED_TO_SHELL = re.compile(
    r"\|[ \t]*(?:[^\s;|&]*[\\/])?(?:(?:ba|z|da|k)?sh|pwsh|powershell|cmd|iex|invoke-expression)(?:\.exe)?(?![\w.-])", re.IGNORECASE)


def readings(command: str, shell: str) -> set[str]:
    """Return the ways to read a command that spans lines. A guard checks all of them.

    The first joins lines only where this shell certainly does, so "git add a", continued
    with a path to the program, is one command. The others join everywhere, with and
    without lines that hold a comment, because a quoted command can go to another shell.
    """
    masked = _mask_inert_text(command, shell)
    joined, position = [], 0
    while match := _PLAIN[shell].match(masked, position):
        word, position = match.group(), match.end()
        # Bash removes the pair, even inside a word. PowerShell reads it as a space.
        joined.append({"\\\n": "", "`\n": " ", "`\r\n": " "}.get(word, word))
    texts = {_join_lines(_join_lines(masked, "\\", "", comments), "`", " ", comments) for comments in (False, True)}
    texts.add("".join(joined) + masked[position:])
    if _PIPED_TO_SHELL.search(masked):
        texts |= {re.sub(r"""['"]""", "\n", text) for text in texts}
    return texts



@lru_cache(maxsize=None)
def _regex(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


_GAP = r"[ \t]+"
_WORD_END = r"(?=\s|$)"
# One character of a word, or a quoted or escaped part of it.
_W = r"""(?:[^\s'"`;|&<>()\\]|\\[^\n]|'[^'\n]*'|"(?:[^"\\\n]|\\[^\n])*")"""

# Where a command begins. "&" needs no space around it: "cd x&ls" runs ls. An "&" inside
# a quoted path, such as 'C:\R&D\x.exe', has the rest of the path and its quote after it.
# "${" and a ")" or "}" inside a word do not begin a command.
_START = (r"""(?=((?:[;\n|(`]|(?<!\$)\{|\$\{(?=\s)|\}(?=\s)|\)(?![\\/.])|#>|(?<![\w-])&|&(?![^\s'"&;|]*[\\/][^\s'"&;|]*['"])|^)"""
          r"""[ \t\r]*(?:&[ \t]*)?))""")
# The value of a key in a PowerShell hashtable. A quoted string is only a value.
_HASHTABLE = r"@\{[^}]*"
_HASHTABLE_VALUE = r"""(?:\{|[;\n])[ \t]*\w+[ \t]*=[ \t]*(?!['"=])"""

# Words that can stand before a program at the start of a command. The limits on a word's
# length keep long text without spaces, such as minified JSON, fast.
_PREFIXES = [
    rf"[a-z_]\w*(?:\[[^\]\s]*\])?\+?={_W}{{0,4096}}{_GAP}",  # NAME=value
    rf"(?:\d|&|\*)?[<>]{{1,3}}[&|]?[ \t]*{_W}{{1,4096}}{_GAP}",  # 2>/dev/null
    rf"(?:if|then|elif|else|while|until|do|coproc|!){_GAP}",
    rf"return{_GAP}(?!['\"])",
    rf"\.{_GAP}",
    # $x = program. A quoted string after "=" is only a value.
    rf"(?:\[[\w.\[\], ]+\][ \t]*)?\$(?:\{{[^}}\n]*\}}|[\w:]+)(?:\.\w+|\[[^\]\n]*\])*(?:[ \t]*,[ \t]*\$[\w:]+)*"
    r"[ \t]*(?:[-+*/%]|\?\?)?=[ \t]*(?!['\"])",
]


class Launcher(NamedTuple):
    """A program that starts the program named after its options."""

    name: str
    options: Sequence[str] = ()
    ends: Sequence[str] = (_GAP,)  # What stands between the options and the program.


def _launcher(name: str, letters: str = "", words: str = "", more: Sequence[str] = (), after: str = "") -> Launcher:
    """Describe a launcher whose arguments begin with options.

    letters and words are its short and long options whose value is a separate word.
    """
    # Case matters in a short option: sudo -h takes a host, and sudo -H takes nothing.
    value = rf"-(?:(?-i:[{letters or ' '}])|-(?:{words or ' '})){_WORD_END}"
    options = [
        rf"{_GAP}{value}{_GAP}{_W}+{_WORD_END}",
        rf"{_GAP}(?!{value})-[\w{{}}%.:-]*(?:={_W}+)?{_WORD_END}",
        # A number or {} after an option is always its value.
        rf"{_GAP}-[\w{{}}%.:-]+{_GAP}(?:\d[\w.]*|\{{\}}){_WORD_END}",
    ]
    return Launcher(name, [*options, *(rf"{_GAP}{word}{_WORD_END}" for word in more)], [after + _GAP])


# A command given as one string. Its opening quotes can belong to the string or to the
# path of the program inside it.
_STRING = [r"""(?=[\s'"$\\])(?:[ \t,]|[$\\]?['"])*""", _GAP, rf"""{_GAP}['"](?=['"])"""]


def _takes_string(name: str, options: Sequence[str] = (), flag: str = "") -> Launcher:
    return Launcher(name, options, [flag + string for string in _STRING])


_ASSIGNMENT = rf"(?:\w+={_W}*|['\"]\w+=[^'\"\n]*['\"])"
# The value of a Start-Process parameter: a list of words, or @(...).
_ITEM = _W.replace("""[^\\s""", """[^,\\s""")
_LIST = rf"(?:@\([^()\n]*\)|{_ITEM}+(?:[ \t]*,[ \t]*{_ITEM}+)*)"
_RUN_FLAG = r"['\"]?(?://?[ck]|-\w*c|-command)\b"

# Programs that take a command as a string. They count anywhere in the text.
_LAUNCHERS = [
    _launcher("exec(?:dir)?", "ap", "package"),  # Also npm exec, with its --package option.
    _takes_string("(?:ba|z|da|k|fi)?sh", [rf"{_GAP}-\w*o{_GAP}\w+{_WORD_END}", rf"{_GAP}(?:--?\w[\w-]*|\+\w){_WORD_END}"],
                  rf"(?:{_GAP}-\w*c|[ \t]*<<<)"),
    _takes_string("(?:pwsh|powershell)", [rf"{_GAP}-(?!c)\w+{_WORD_END}", rf"{_GAP}-(?!c)\w+{_GAP}(?!-)[\w.]+{_WORD_END}"],
                  rf"{_GAP}-(?:com\w*|c)"),
    _takes_string("cmd", [rf"{_GAP}//?\w+(?::\w+)?{_WORD_END}"], rf"{_GAP}//?[ck]"),
    _takes_string("start-process", [rf"{_GAP}{_LIST}{_WORD_END}"], rf"{_GAP}{_RUN_FLAG}"),
    # Start-Process pwsh -ArgumentList '-NoProfile','-Command','...'
    _takes_string(rf"-ArgumentList(?:{_GAP}@\([ \t]*)?", [rf"(?:{_GAP}|,[ \t]*|(?<=[('\"]))['\"]?-[\w-]+['\"]?(?=[\s,])"],
                  rf"(?:{_GAP}|,[ \t]*|(?<=[('\"])){_RUN_FLAG}"),
    _takes_string("(?:iex|invoke-expression)", [], rf"(?:{_GAP}-command)?"),
    Launcher(r"\[scriptblock\]::create\(", ends=[r"[ \t]*['\"]?"]),
]
# Programs that start the program named after their options. These names are also
# ordinary arguments, as in "which npm x", so they count only where a command begins.
_FIRST_WORDS = [
    _launcher("(?:nohup|setsid|winpty|unbuffer|chronic|caffeinate|node|deno|pnpx|bunx|parallel)"),
    _launcher("nice", "n"),
    _launcher("ionice", "cnpu"),
    _launcher("time", "fo"),
    _launcher("watch", "n"),
    _launcher("wsl", "du", "distribution|user|cd"),
    _launcher("stdbuf", "ioe", "input|output|error"),
    _launcher("xargs", "nPILdsEa", "delimiter|arg-file"),
    _launcher("(?:sudo|doas)", "ugpCTRDhrt", "user|group|host|prompt|chdir", [_ASSIGNMENT]),
    _launcher("env", "uC", "unset|chdir", [_ASSIGNMENT]),
    _takes_string("env", [rf"{_GAP}{_ASSIGNMENT}{_WORD_END}", rf"{_GAP}-[\w-]*{_WORD_END}"], rf"{_GAP}(?:-\w*S|--split-string=?)"),
    _launcher("g?timeout", "ks", "signal|kill-after", after=rf"{_GAP}{_W}+"),
    _launcher("flock", "wE", after=rf"{_GAP}{_W}+"),
    _launcher("npx", "p", "package"),
    _launcher(rf"(?:npm|pnpm|yarn|bun)(?:{_GAP}(?:exec|x|dlx|run)\b)?", "p", "package"),
    _launcher(rf"(?:uv(?:\.exe)?{_GAP}run|uvx)", "p",
              "with|with-editable|with-requirements|python|from|project|directory|env-file|group|extra|index-url"),
    # Start-Process, with other parameters before the program.
    Launcher("start-process", [rf"{_GAP}-(?:NoNewWindow|Wait|PassThru|UseNewEnvironment|LoadUserProfile){_WORD_END}",
                               rf"{_GAP}-(?!FilePath)\w+{_GAP}{_LIST}{_WORD_END}"],
             [rf"(?:{_GAP}-FilePath)?{_GAP}"]),
    # powershell.exe, unlike pwsh, reads its first plain argument as a command.
    Launcher("powershell", [rf"{_GAP}-(?:NoProfile|NonInteractive|NoLogo|nop|noni|nol){_WORD_END}",
                            rf"{_GAP}-(?:ExecutionPolicy|ep|ex){_GAP}\w+{_WORD_END}"]),
    Launcher("command", [rf"{_GAP}-(?!v)[\w-]*{_WORD_END}"]),
    Launcher("(?:builtin|call)"),
    _takes_string("(?:eval|trap)"),
    _takes_string("(?:su|script|flock|npx)", [rf"{_GAP}{_W}+{_WORD_END}"], rf"{_GAP}-\w*c"),
    Launcher("(?:start|saps)", [rf"{_GAP}(?:\"[^\"\n]*\"|/\w+|-\w+){_WORD_END}"]),
]


def _first_word(name: str) -> str:
    """Match a launcher's name with its folder. A quoted path can hold spaces."""
    file = rf"{name}(?:\.exe|\.cmd)?"
    return (rf"""(?:['"]?(?:[^\s'"`;|&()]{{0,4096}}[\\/])?{file}['"]?(?![\w.-])"""
            rf"""|'[^'\n]{{0,4096}}[\\/]{file}'|"[^"\n]{{0,4096}}[\\/]{file}")""")

# The folder part of a path that is not quoted as a whole. A quoted part that begins
# with a space or a separator is the text between two other strings.
_FOLDER = (r"""(?:(?:[^\s'"`;|&<>()$\\]|\\[^\n]|\$(?!\()|\$\([^()\n]*\)|'(?![\s;|&)])[^'\n]*'|"(?![\s;|&)])[^"\n]*"){0,4096}"""
           r"""[\\/])?""")
# A ")" ends the command unless ":" or "!:" follows, as in the commit scope "feat(x): ...".
# "x = 1" in a PowerShell hashtable is a key.
_END = r"(?=[\s;|&<>}]|$|\)(?!!?:))(?![ \t]*=[^=])"


def _command_positions(text: str, runners: Sequence[Launcher]) -> tuple[set[int], set[int]]:
    """Return where a program name can stand in the text, and which of those follow a launcher.

    This walks from each place where a command begins, over one prefix, option, or
    launcher at a time. It visits each place once, so long input stays fast.
    """
    begins = {match.end(1) for match in _regex(_START).finditer(text)}
    for table in _regex(_HASHTABLE).finditer(text):
        begins |= {table.start() + match.end() for match in _regex(_HASHTABLE_VALUE).finditer(table.group())}
    todo: list[tuple[int, Launcher | None]] = [(position, None) for position in begins]
    for launcher in (*_LAUNCHERS, *runners):
        todo += [(match.end(), launcher) for match in _regex(rf"(?<![\w.]){launcher.name}(?:\.exe)?['\"]?").finditer(text)]
    seen: set[tuple[int, int]] = set()
    commands, launched = set(), set()
    while todo:
        position, launcher = todo.pop()
        if (position, id(launcher)) in seen:
            continue
        seen.add((position, id(launcher)))
        if launcher is None:
            commands.add(position)
            todo += [(match.end(), None) for prefix in _PREFIXES if (match := _regex(prefix).match(text, position))]
            todo += [(match.end(), word) for word in _FIRST_WORDS
                     if (match := _regex(_first_word(word.name)).match(text, position))]
            continue
        todo += [(match.end(), launcher) for option in launcher.options if (match := _regex(option).match(text, position))]
        for end in launcher.ends:
            if match := _regex(end).match(text, position):
                launched.add(match.end())
                todo.append((match.end(), None))
    return commands, launched


def _variables_with(text: str, program: str) -> list[str]:
    """Return the variables that the text sets to a value that ends in the program or finds it."""
    names = set()
    for line in re.split(r"[\n;]", text):
        ends = [match.start() for match in _regex(rf"""(?<![\w-]){program}(?=['")\s&]|$)""").finditer(line)]
        if ends:
            names |= set(_regex(r"(?<![\w.])\$?\{?(?:\w+:)?(\w+)\}?[ \t]*=(?!=)").findall(line[:ends[-1]]))
    return sorted(names)


def starts_program(command: str, shell: str, program: str, allowed: str = "(?!)", runners: Sequence[Launcher] = ()) -> bool:
    """Return whether the command starts the program with arguments other than allowed.

    program and allowed are regular expressions without capture groups. allowed is matched
    right after the program's name, so an allowed start cannot hide another one. shell is
    "Bash" or "PowerShell". runners are more launchers to look for.
    """
    rest = rf"{_END}(?!{allowed})"
    forms = [
        rf"(?!-){_FOLDER}['\"]?{program}['\"]{{0,2}}{rest}",
        rf"(?:'[^'\n]*[\\/]{program}'|\"[^\"\n]*[\\/]{program}\"){rest}",
        rf"\"?\$\((?:which|where(?:\.exe)?|command[ \t]+-v|type[ \t]+-p)[ \t]+{program}[^()\n]*\)\"?{rest}",
    ]
    lookup = rf"\((?:get-command|gcm|join-path|resolve-path)\b[^()\n]*(?<![\w-]){program}['\"]?(?:[ \t][^()\n]*)?\)(?:\.\w+)?{rest}"
    for text in readings(command, shell):
        if not _regex(program).search(text):
            continue
        commands, launched = _command_positions(text, runners)
        called = launched | {position for position in commands if text[max(0, position - 9):position].rstrip(" \t").endswith("&")}
        names = "|".join(_variables_with(text, program))
        variable = rf"\"?\$\{{?(?:\w+:)?(?:{names})\}}?(?:\.(?:source|path|definition))?\"?{rest}" if names else "(?!)"
        if any(_regex(form).match(text, position) for form in forms for position in commands):
            return True
        # In Start-Process cmd -ArgumentList '/c','program','x', a comma ends the name.
        listed = rf"['\"]?{program}['\"][ \t]*,"
        if any(_regex(form).match(text, position) for form in (lookup, listed) for position in launched | called):
            return True
        # PowerShell prints "$p" on its own. It runs it after "&" or a launcher.
        if any(_regex(variable).match(text, position) for position in (commands if shell == "Bash" else called)):
            return True
    return False
