#!/usr/bin/env python3
"""PreToolUse hook for Write|Edit|MultiEdit|NotebookEdit: the kit's pattern-based conditional rules.

Reads the Claude Code hook payload on stdin and `kit-rules.json` next to this file.
A rule is {name, applies_to: all|lead, match_on: tool-call|file-path, regex, files, globs, decision, reason}.
  tool-call: deny when the text being written matches `regex` (and the path matches `files`, if given)
  file-path: the path matches one of `globs`
`applies_to: lead` rules are skipped inside subagents (the payload then carries `agent_id`).
decision `deny` blocks the tool call and gives `reason` to the model; `ask` shows the user a confirmation.
Any internal error exits 0 (the rule is lost, the edit is not blocked).
"""
import json
import os
import re
import sys
from pathlib import Path


def glob_to_regex(glob):
    out, i = [], 0
    while i < len(glob):
        c = glob[i]
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def glob_match(rel, globs):
    return any(glob_to_regex(g).match(rel) for g in globs)


def relative_path(file_path, project_dir):
    if not file_path:
        return ""
    try:
        rel = os.path.relpath(file_path, project_dir)
    except ValueError:  # other drive
        return ""
    rel = rel.replace("\\", "/")
    return "" if rel.startswith("..") else rel


def texts_of(tool_input):
    found = [tool_input.get(k) for k in ("content", "new_string", "new_source")]
    for edit in tool_input.get("edits") or []:
        if isinstance(edit, dict):
            found.append(edit.get("new_string"))
    return [t for t in found if isinstance(t, str) and t]


def decide(payload, rules, project_dir):
    """Returns (decision, reason) of the firing rule (a `deny` wins over an `ask`), or None."""
    tool_input = payload.get("tool_input") or {}
    rel = relative_path(tool_input.get("file_path") or tool_input.get("notebook_path") or "", project_dir)
    in_subagent = bool(payload.get("agent_id"))
    hits = []
    for rule in rules:
        if rule.get("applies_to") == "lead" and in_subagent:
            continue
        if rule["match_on"] == "file-path":
            if rel and glob_match(rel, rule["globs"]):
                hits.append(rule)
            continue
        if rule.get("files") and not (rel and glob_match(rel, rule["files"])):
            continue
        pattern = re.compile(rule["regex"])
        if any(pattern.search(t) for t in texts_of(tool_input)):
            hits.append(rule)
    hits.sort(key=lambda r: r["decision"] != "deny")
    return (hits[0]["decision"], hits[0]["reason"]) if hits else None


def main():
    try:
        payload = json.load(sys.stdin)
        rules = json.loads(Path(__file__).with_name("kit-rules.json").read_text(encoding="utf-8"))
        project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
        hit = decide(payload, rules, project_dir)
    except Exception:
        return 0
    if hit is None:
        return 0
    decision, reason = hit
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
