#!/usr/bin/env python3
"""destructive-guard hook: blocks shell commands that recursively delete or wipe files or discard git work.

Implements core/guards/destructive.spec.json (format: core/guards/README.md). Stdlib only, Python 3.11+.

Hook contract (harness/README.md section 8):
  stdin   hook JSON. The command is tool_input.command, else command. The working directory is
          tool_input.cwd (resolved against the session cwd), else the payload cwd, else the process cwd.
  block   exit 2, the spec message on stderr, and on stdout
          {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                  "permissionDecisionReason": <message>}}
  allow   exit 0, no output.

Env PI_DESTRUCTIVE_GUARD_NO_TEMP=1 turns the temp-dir exception off.
A guard against accidents, not a sandbox: see "not_covered" in the spec.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile

MESSAGE = "[destructive-guard] blocked: {pattern}. Do not work around it; report blocked and ask the Lead."
ENV_DISABLE = "PI_DESTRUCTIVE_GUARD_NO_TEMP"

SHELLS = {"cmd", "powershell", "pwsh", "bash", "sh", "zsh"}
WRAPPERS = SHELLS | {
    "sudo", "env", "xargs", "time", "nohup", "command", "exec", "call",
    "if", "then", "else", "elif", "do", "while", "until",
}
PS_DELETERS = {"remove-item", "ri", "rm", "del", "erase", "rd", "rmdir"}
CD = {"cd", "chdir", "pushd", "set-location", "sl"}
PS_RECURSE = re.compile(r"-r(e(c(u(r(se?)?)?)?)?)?", re.I)
UNIX_RECURSE = re.compile(r"-[fivdIrRPx]*[rR][fivdIrRPx]*")
CMD_SWITCH = re.compile(r"/[a-z]", re.I)
PAYLOAD_FLAG = re.compile(r"(-[a-z]*c|-command|/[ck])", re.I)
ENV_ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env", "--attr-source"}
DOTNET_WIPES = [
    ("Directory.Delete recursive", re.compile(r"""Directory\]?(?:::|\.)Delete\s*\(\s*(["']?)([^"',)]*)\1\s*,\s*\$?true\b""", re.I)),
    ("rmtree", re.compile(r"""\brmtree\s*\(\s*(["']?)([^"',)]*)\1""", re.I)),
]
TEMP_VARS = re.compile(r"(\$env:TEMP|\$env:TMP|%TEMP%|%TMP%|\$TEMP|\$TMPDIR|\$\{TMPDIR\})(?=[\\/]|$)", re.I)
UNRESOLVABLE = re.compile(r"[$%]|^~")


class Env:
    """cwd: effective working directory, or None once a `cd` we cannot follow happened.
    root: canonical temp root, or None when the exception is disabled."""

    def __init__(self, cwd: str | None, root: str | None):
        self.cwd = cwd
        self.root = root


def is_flag(t: str) -> bool:
    return t.startswith("-") or bool(CMD_SWITCH.fullmatch(t))


def lc(p: str) -> str:
    return p.lower() if os.name == "nt" else p


def cmd_name(t: str | None) -> str:
    base = re.split(r"[\\/]", t or "")[-1].lower()
    return re.sub(r"\.(exe|cmd|bat)$", "", base)


def split(command: str) -> list[list[str]]:
    """Quote-aware split into statements of tokens. Quotes are removed; quoted text stays one token."""
    stmts: list[list[str]] = []
    toks: list[str] = []
    cur: list[str] = []
    has = False
    quote = ""

    def end_tok() -> None:
        nonlocal cur, has
        if has:
            toks.append("".join(cur))
        cur = []
        has = False

    def end_stmt() -> None:
        nonlocal toks
        end_tok()
        if toks:
            stmts.append(toks)
        toks = []

    i = 0
    n = len(command)
    while i < n:
        c = command[i]
        nxt = command[i + 1] if i + 1 < n else ""
        if quote:
            if c == quote:
                quote = ""
            else:
                cur.append(c)
        elif c in "\"'":
            quote = c
            has = True
        elif c == "$" and nxt == "{":
            end = command.find("}", i)
            stop = n if end < 0 else end + 1
            cur.append(command[i:stop])
            has = True
            i = stop - 1
        elif c == "$" and nxt == "(":
            end_stmt()
            i += 1
        elif c in ";|&\n\r`(){}":
            end_stmt()
        elif c.isspace():
            end_tok()
        else:
            cur.append(c)
            has = True
        i += 1
    end_stmt()
    return stmts


def expand_temp(target: str) -> str:
    tmp = tempfile.gettempdir().replace("\\", "/")
    return TEMP_VARS.sub(lambda _m: tmp, target, count=1) if TEMP_VARS.match(target) else target


def canonical(p: str) -> str:
    """realpath of the nearest existing ancestor plus the not-yet-existing tail."""
    tail: list[str] = []
    cur = p
    while True:
        if os.path.exists(cur):
            return os.path.join(os.path.realpath(cur), *reversed(tail))
        parent = os.path.dirname(cur)
        if parent == cur:
            return p
        tail.append(os.path.basename(cur))
        cur = parent


def resolve(base: str | None, p: str) -> str:
    return os.path.abspath(os.path.join(base or "", p))


def in_temp(target: str, env: Env) -> bool:
    """True only if `target` canonically resolves strictly inside the temp root."""
    if not env.root:
        return False
    t = expand_temp(target)
    if UNRESOLVABLE.search(t):
        return False
    if not os.path.isabs(t) and env.cwd is None:
        return False
    abs_path = resolve(env.cwd, t)
    m = re.search(r"[*?]", abs_path)
    if m:
        w = m.start()
        abs_path = abs_path[: max(abs_path.rfind("/", 0, w + 1), abs_path.rfind("\\", 0, w + 1))]
    try:
        rel = os.path.relpath(lc(canonical(abs_path)), env.root)
    except ValueError:  # different drive
        return False
    return rel != "." and not rel.startswith("..") and not os.path.isabs(rel)


def all_in_temp(targets: list[str], env: Env) -> bool:
    return all(in_temp(t, env) for t in (targets or ["."]))


def ps_switch_on(flags: list[str]) -> bool:
    for f in flags:
        m = re.fullmatch(r"-([A-Za-z]+)(?::(.*))?", f)
        if not m:
            if f == "--recursive":
                return True
            continue
        val = m.group(2)
        if val is not None and re.fullmatch(r"\$?(false|0)", val, re.I):
            continue
        if PS_RECURSE.fullmatch("-" + m.group(1)) or (val is None and UNIX_RECURSE.fullmatch(f)):
            return True
    return False


def git_violation(args: list[str], env: Env, tainted: bool) -> str | None:
    d = env.cwd
    extra: list[str] = []
    j = 0
    while j < len(args) and args[j].startswith("-"):
        name, has_eq, eq = args[j].partition("=")
        if name in GIT_VALUE_OPTS:
            if has_eq:
                value = eq
            else:
                j += 1
                value = args[j] if j < len(args) else ""
            if name == "-C":
                if UNRESOLVABLE.search(value) or (d is None and not os.path.isabs(value)):
                    d = None
                else:
                    d = resolve(d, expand_temp(value))
            elif name in ("--git-dir", "--work-tree"):
                extra.append(value)
        j += 1
    sub = args[j] if j < len(args) else None
    rest = args[j + 1:]
    pattern = None
    if sub == "stash":
        if not (rest and rest[0] in ("list", "show")):
            pattern = "git stash"
    elif sub == "reset":
        if any(a in ("--keep", "--merge") or re.fullmatch(r"--ha(r(d)?)?", a) for a in rest):
            pattern = "git reset --hard"
    elif sub in ("checkout", "switch"):
        if not any(a in ("--help", "-h") for a in rest):
            pattern = f"git {sub}"
    elif sub == "restore":
        if not any(a in ("--staged", "-S") for a in rest) or any(a in ("--worktree", "-W") for a in rest):
            pattern = "git restore"
    elif sub == "clean":
        if not any(a == "--dry-run" or re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a) for a in rest):
            pattern = "git clean"
    if not pattern:
        return None
    proven = not tainted and d is not None and all(in_temp(x, env) for x in [d, *extra])
    return None if proven else pattern


def statement_violation(tokens: list[str], env: Env) -> str | None:
    """Classifies one statement; returns the matched pattern name when it must be blocked."""
    i = 0
    tainted = False
    while True:
        while i < len(tokens) and ENV_ASSIGN.match(tokens[i]):
            if re.match(r"GIT_", tokens[i], re.I):
                tainted = True
            i += 1
        w = cmd_name(tokens[i] if i < len(tokens) else None)
        if w not in WRAPPERS:
            break
        rest = tokens[i + 1:]
        k = next((x for x, t in enumerate(rest) if PAYLOAD_FLAG.fullmatch(t)), -1) if w in SHELLS else -1
        if k >= 0:
            payload = rest[k + 1:]
            return command_violation(payload[0], env) if len(payload) == 1 else statement_violation(payload, env)
        i += 1
        while i < len(tokens) and (is_flag(tokens[i]) or (w == "env" and ENV_ASSIGN.match(tokens[i]))):
            i += 1
    if i >= len(tokens):
        return None
    cmd = cmd_name(tokens[i])
    args = tokens[i + 1:]
    flags = [t for t in args if is_flag(t)]
    targets = [t for t in args if not is_flag(t)]
    for t in args:
        m = re.fullmatch(r"-(?:literal)?path:(.+)", t, re.I)
        if m:
            targets.append(m.group(1))

    if cmd in CD:
        to = targets[0] if targets else None
        if to is not None and env.cwd is not None and not UNRESOLVABLE.search(to):
            env.cwd = resolve(env.cwd, expand_temp(to))
        else:
            env.cwd = None
        return None
    if cmd == "git":
        return git_violation(args, env, tainted)
    if cmd == "robocopy":
        if not any(re.fullmatch(r"/(mir|purge)", f, re.I) for f in flags + [t for t in args if t.startswith("/")]):
            return None
        plain = [t for t in args if not t.startswith("/") and not t.startswith("-")]
        dest = plain[1] if len(plain) > 1 else None
        return None if dest is not None and in_temp(dest, env) else "robocopy /MIR"
    if cmd not in PS_DELETERS:
        return None
    pattern = None
    if ps_switch_on(flags):
        pattern = f"{cmd} recursive"
    elif cmd in ("del", "erase", "rd", "rmdir") and any(f.lower() == "/s" for f in flags):
        pattern = f"{cmd} /s"
    elif cmd in ("remove-item", "ri") and any(re.search(r"[*?]", t) for t in targets):
        pattern = "Remove-Item wildcard"
    return pattern if pattern and not all_in_temp(targets, env) else None


def command_violation(command: str, env: Env) -> str | None:
    for pattern, rx in DOTNET_WIPES:
        for m in rx.finditer(command):
            if not in_temp(m.group(2), env):
                return pattern
    for tokens in split(command):
        hit = statement_violation(tokens, env)
        if hit:
            return hit
    return None


def find_violation(command: str, cwd: str, allow_temp: bool = True) -> str | None:
    """Returns the matched pattern name when the command must be blocked, else None."""
    root = lc(canonical(os.path.abspath(tempfile.gettempdir()))) if allow_temp else None
    return command_violation(command, Env(os.path.abspath(cwd), root))


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        return 0
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    command = tool_input.get("command", payload.get("command"))
    if not isinstance(command, str):
        return 0
    session = payload.get("cwd")
    session = session if isinstance(session, str) and session else os.getcwd()
    given = tool_input.get("cwd")
    cwd = resolve(session, given) if isinstance(given, str) and given else session
    pattern = find_violation(command, cwd, os.environ.get(ENV_DISABLE) != "1")
    if not pattern:
        return 0
    message = MESSAGE.format(pattern=pattern)
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": message,
    }}))
    sys.stdout.flush()
    sys.stderr.write(message + "\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
