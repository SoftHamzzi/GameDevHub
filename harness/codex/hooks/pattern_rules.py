#!/usr/bin/env python3
"""Codex PreToolUse hook for the kit's pattern rules (core/rules/conditional, kind: pattern, applies-to: all).

Installed as .codex/hooks/pattern_rules.py next to pattern_rules.json (rendered by harness/codex/install.py).
Stdlib only, Python 3.11+.

  stdin   hook JSON (Codex PreToolUse). The tool is apply_patch: tool_input.command is the patch text.
  block   exit 2, the rule text on stderr, and on stdout
          {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                  "permissionDecisionReason": <rule text>}}
  allow   exit 0, no output.

Rule JSON (list): {"name", "regex", "files": [glob, ...], "message"}. A rule fires when a line ADDED by the patch
in a file matching one of `files` (globs relative to the project root) matches `regex` (Python re). Patch paths are
relative to the session cwd. Only apply_patch writes are seen: a shell command that writes a file is not (the shell
guard is a different hook). A guard against accidents, not a sandbox.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(HERE, "pattern_rules.json")
ROOT = os.path.dirname(os.path.dirname(HERE))  # <root>/.codex/hooks/this file
FILE_HEADER = re.compile(r"^\*\*\* (?:Add|Update) File: (.+?)\s*$")
MOVE_HEADER = re.compile(r"^\*\*\* Move to: (.+?)\s*$")
OTHER_HEADER = re.compile(r"^\*\*\* (?:Delete File:|End Patch|Begin Patch|End of File)")


def glob_to_regex(glob: str) -> re.Pattern[str]:
    """`**` crosses folders (`**/` may match nothing), `*` and `?` stay inside one path segment."""
    out, i = [], 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def relative(path: str, cwd: str, root: str) -> str:
    """Patch path (relative to the session cwd) as a forward-slash path relative to the project root."""
    full = path if os.path.isabs(path) else os.path.join(cwd, path)
    try:
        rel = os.path.relpath(os.path.abspath(full), os.path.abspath(root))
    except ValueError:  # another drive
        rel = full
    return rel.replace("\\", "/")


def added_lines(patch: str, cwd: str, root: str) -> dict[str, list[str]]:
    """File (relative to the project root) -> the lines the patch adds to it."""
    files: dict[str, list[str]] = {}
    current = None
    for line in patch.splitlines():
        m = FILE_HEADER.match(line) or MOVE_HEADER.match(line)
        if m:
            current = relative(m.group(1), cwd, root)
            files.setdefault(current, [])
        elif OTHER_HEADER.match(line):
            current = None
        elif current is not None and line.startswith("+"):
            files[current].append(line[1:])
    return files


def find_violation(patch: str, cwd: str, root: str, rules: list[dict]) -> dict | None:
    touched = added_lines(patch, cwd, root)
    for rule in rules:
        regex = re.compile(rule["regex"])
        globs = [glob_to_regex(g) for g in rule["files"]]
        for path, lines in touched.items():
            if any(g.match(path) for g in globs) and lines and regex.search("\n".join(lines)):
                return rule
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read())
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    tool_input = payload.get("tool_input")
    patch = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(patch, str):
        return 0
    with open(RULES_FILE, encoding="utf-8") as f:
        rules = json.load(f)
    session = payload.get("cwd")
    rule = find_violation(patch, session if isinstance(session, str) and session else os.getcwd(), ROOT, rules)
    if rule is None:
        return 0
    message = f"[pattern-rule] {rule['name']}: {rule['message']}"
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
