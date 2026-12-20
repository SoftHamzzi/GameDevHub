#!/usr/bin/env python3
"""Claude Code adapter for GameDevHub (Python 3.11+, stdlib only). Contract: harness/README.md.

  install.py project --project DIR [--values FILE] [--off art,audio,lfs,multi-account] [--check]
      Renders everything Claude Code reads in the project: CLAUDE.md (project rules + the "Lead only" part),
      .claude/{agents/*, rules/*, skills/*, hooks/*, settings.json}, .mcp.json, root AGENTS.md.
      --values defaults to DIR/.hub/values.json.
  install.py user [--home DIR] --values FILE [--git-bash PATH] [--address TEXT] [--answer-language TEXT] [--check]
      Renders the user layer: ~/.claude/{CLAUDE.md, agents/escalation.md} and, with --git-bash,
      ~/.claude/settings.json (env.CLAUDE_CODE_GIT_BASH_PATH). An existing file is never overwritten: EXISTS.

Everything is rendered in memory first: blocks (engine adapter.md, agent-blocks.md, blender-export.md,
harness/claude-code/blocks.md), then optional sections and values, then {{skill:..}}/{{rule:..}} tokens.
`project` writes nothing when a placeholder, token or section marker is left or when a target exists.
--check writes nothing: it prints same/differs/missing per file and exits 0 only when all are the same.
"""
import argparse
import json
import re
import sys
import textwrap
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "tools"))
import render  # noqa: E402  (tools/render.py)
from render import ContractError  # noqa: E402

SHELL_TOOLS = ["Bash", "PowerShell"]
TOOLS = {
    "read-only": ["Read", "Grep", "Glob"],
    "read-shell": ["Read", "Grep", "Glob"] + SHELL_TOOLS,
    "edit-docs": ["Read", "Edit", "Write", "Grep", "Glob"],
    "edit": ["Read", "Edit", "Write", "Grep", "Glob"] + SHELL_TOOLS,
}
# Claude Code has no equivalent for ast-edit, eval, debug and image-generation: they are dropped (README lists it).
TOOL_EXTRAS = {"ast-edit": [], "eval": [], "debug": [], "image-generation": [], "web-search": ["WebSearch"]}
MODEL_VALUE = {"light": "MODEL_LIGHT", "worker": "MODEL_WORKER", "heavy": "MODEL_HEAVY",
               "heavy-high": "MODEL_HEAVY_HIGH", "review": "MODEL_REVIEW", "security": "MODEL_SECURITY"}
MODEL_ALIAS = {"light": "haiku", "worker": "sonnet", "heavy": "opus", "heavy-high": "opus", "review": "opus",
               "security": "opus", "escalation": "opus"}
EFFORTS = {"low", "medium", "high"}
MCP_ROLES = {"engine/explorer.md", "engine/qa.md"}
BASE_SKILLS = ["game-workflow", "evidence-gate", "playtest-bug", "game-dream"]
ART_SKILLS = ["meshy-handoff", "blender-modeler-ref"]
NO_EXTERNAL_SKILLS = "이 엔진의 공식 스킬은 키트가 아직 조사하지 않았다 `미확인`. 설치하는 외부 스킬이 없다."
LEFT = re.compile(r"\{\{(?:[A-Z0-9_]+|(?:skill|rule):[a-z0-9-]+)\}\}")
GIT_DENY = ["git stash *", "git reset --hard *", "git checkout *", "git switch *", "git restore *", "git clean *"]
SCHEMA_INTRO = ("End your final message with exactly one JSON object that matches this schema "
                "(`properties` are required, `optionalProperties` may be left out, `elements` is an array, "
                "`enum` lists the only allowed values). Nothing after it.")


def token_form(kind: str, name: str) -> str:
    return f".claude/skills/{name}/SKILL.md" if kind == "skill" else f".claude/rules/{name}.md"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def unquote(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        return json.loads(raw)
    if len(raw) >= 2 and raw[0] == raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def claude_model(model_class: str, vals: dict[str, str]) -> str:
    """MODEL_* `anthropic/<id>[:effort]` -> `<id>`; any other vendor falls back to the class alias."""
    m = re.fullmatch(r"anthropic/([A-Za-z0-9][A-Za-z0-9._-]*)(?::[a-z]+)?", vals.get(MODEL_VALUE.get(model_class, ""), ""))
    return m.group(1) if m else MODEL_ALIAS[model_class]


def claude_role(text: str, rel: str, vals: dict[str, str], mcp_servers: list[str]) -> str:
    """core/roles header -> Claude Code agent frontmatter (name, description, tools, model, effort, skills)."""
    h, body = render.split_header(text, rel)
    for key in ("role", "description", "tool-class", "model-class", "effort-class"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["tool-class"] not in TOOLS or h["model-class"] not in MODEL_ALIAS or h["effort-class"] not in EFFORTS:
        raise ContractError(f"{rel}: unknown tool-class, model-class or effort-class")
    out = ["---", f"name: {h['role']}", f"description: {json.dumps(unquote(h['description']), ensure_ascii=False)}"]
    tools = TOOLS[h["tool-class"]]
    if tools is not None:
        extras = render.parse_list(h.get("tool-extras", ""))
        unknown = [e for e in extras if e not in TOOL_EXTRAS]
        if unknown:
            raise ContractError(f"{rel}: unknown tool-extras {unknown}")
        tools = tools + [t for e in extras for t in TOOL_EXTRAS[e]]
        if rel in MCP_ROLES:
            tools = tools + [f"mcp__{s}__*" for s in mcp_servers if s == "unreal-mcp"]
        out.append("tools: " + ", ".join(tools))
    out += [f"model: {claude_model(h['model-class'], vals)}", f"effort: {h['effort-class']}"]
    if "preload-skills" in h:
        out.append("skills: [" + ", ".join(render.parse_list(h["preload-skills"])) + "]")
    text_out = "\n".join(out) + "\n---\n" + body
    if "output-schema" in h:
        schema = textwrap.dedent(h["output-schema"]).strip("\n")
        text_out = text_out.rstrip("\n") + f"\n\n## Final output structure\n\n{SCHEMA_INTRO}\n\n```yaml\n{schema}\n```\n"
    return text_out


def quote_description(text: str, rel: str) -> str:
    """Re-quote the one-line `description:` of a SKILL.md: a plain YAML scalar with `: ` does not parse."""
    h, _ = render.split_header(text, rel)
    if "description" not in h or "\n" in h["description"]:
        raise ContractError(f"{rel}: expected a one-line description in the header")
    return re.sub(r"^description:.*$", lambda m: "description: " + json.dumps(unquote(h["description"]), ensure_ascii=False),
                  text, count=1, flags=re.M)


def engine_rule(text: str, rel: str) -> str:
    """engines/<e>/rules header (description, globs) -> `paths:` frontmatter, the only field Claude Code reads."""
    h, body = render.split_header(text, rel)
    if "globs" not in h:
        raise ContractError(f"{rel}: header has no globs")
    globs = [unquote(g) for g in render.parse_list(h["globs"])]
    return "---\npaths:\n" + "".join(f"  - {json.dumps(g)}\n" for g in globs) + "---\n" + body


def parse_conditional(p: Path, vals, off, blocks):
    text = render.fill_values(render.fill_all(read(p), blocks), vals, off, p)
    h, body = render.split_header(text, p.name)
    for key in ("kind", "applies-to", "match-on", "trigger", "match"):
        if key not in h:
            raise ContractError(f"{p.name}: header has no {key}")
    if h["kind"] not in ("judged", "pattern") or h["applies-to"] not in ("all", "lead") \
            or h["match-on"] not in ("text", "tool-call", "file-path"):
        raise ContractError(f"{p.name}: unknown kind, applies-to or match-on")
    return h, body.strip("\n")


def conditional_outputs(vals, off, blocks):
    """-> (hook rules, self-check text for shared.md, self-check text for the Lead part)."""
    hook_rules, shared, lead = [], [], []
    for p in sorted((KIT / "core/rules/conditional").glob("*.md")):
        h, body = parse_conditional(p, vals, off, blocks)
        name = p.stem
        hookable = h["kind"] == "pattern" and h["match-on"] in ("tool-call", "file-path")
        if hookable:
            rule = {"name": name, "applies_to": h["applies-to"], "match_on": h["match-on"], "reason": body,
                    "decision": "ask" if h["applies-to"] == "lead" else "deny"}
            if h["match-on"] == "file-path":
                rule["globs"] = [unquote(h["match"])]
            else:
                rule["regex"] = unquote(h["match"])
                try:
                    re.compile(rule["regex"])
                except re.error as e:
                    raise ContractError(f"{p.name}: match is not a valid regex: {e}")
                if "files" in h:
                    rule["files"] = [unquote(g) for g in render.parse_list(h["files"])]
            hook_rules.append(rule)
        else:
            entry = f"### {name}\n\nTrigger: {h['trigger']}\n\n{body}\n"
            (lead if h["applies-to"] == "lead" else shared).append(entry)
    intro = ("Claude Code has no judge model, so these rules are checked by you: before every final message, "
             "read each trigger and fix the message if it applies.\n\n")
    wrap = lambda entries: "## Self-check before you send\n\n" + intro + "\n".join(entries) if entries else ""
    return hook_rules, wrap(shared), wrap(lead)


def project_files(vals: dict[str, str], off: set[str]) -> dict[str, str]:
    """Rendered text for every project file, keyed by repo-relative path ('' = do not install)."""
    engine = vals.get("ENGINE_ID")
    if not engine or not (KIT / "engines" / engine).is_dir():
        raise ContractError(f"values: ENGINE_ID {engine!r} is not a folder under engines/")
    eb = KIT / "engines" / engine
    art = "art" not in off
    srcs = [eb / "adapter.md", eb / "agent-blocks.md", HARNESS / "blocks.md"] + ([eb / "blender-export.md"] if art else [])
    blocks = render.load(srcs)
    render.require(blocks, ["ENGINE_BLOCK_EXPLORER", "ENGINE_BLOCK_WORKER", "ENGINE_BLOCK_HEAVY", "ENGINE_BLOCK_QA",
                            "ENGINE_BLOCK_REVIEWER", "ENGINE_RULE_LINES"], eb / "agent-blocks.md")
    if art:
        render.require(blocks, ["ENGINE_EXPORT_RULES"], eb / "blender-export.md")
    blocks["KIT_LEAD_RULES"] = read(KIT / "core/rules/lead.md").strip("\n")

    def fill(text: str, src: object) -> str:
        return render.fill_values(render.fill_all(text, blocks), vals, off, src)

    def finish(text: str, src: object) -> str:
        return render.render_tokens(fill(text, src), token_form)

    t = KIT / "templates/project"
    root_mcp = fill(read(t / "root.mcp.json.tmpl"), "root.mcp.json.tmpl")
    mcp = json.loads(root_mcp) if root_mcp.strip() else {}
    servers = mcp.setdefault("mcpServers", {})
    block = fill("{{ENGINE_MCP_BLOCK}}", "ENGINE_MCP_BLOCK")
    disabled = []
    if block.strip():  # members in the omp/Codex shape; Claude Code has no `cwd` or `enabled` key
        for name, member in json.loads("{" + block + '"_": {}}').items():
            if name == "_":
                continue
            if "cwd" in member:
                raise ContractError(f"ENGINE_MCP_BLOCK member {name}: `cwd` has no Claude Code equivalent")
            if member.pop("enabled", True) is False:
                disabled.append(name)
            servers[name] = member
    engine_servers = list(servers)
    servers["agent-audio"] = {
        "type": "stdio", "command": vals["AGENT_AUDIO_PYTHON"], "args": ["-I", "-m", "agent_audio.mcp_server"],
        "env": {"AGENT_AUDIO_HOME": vals["AGENT_AUDIO_HOME"]}, "timeout": 600000}
    servers["elevenlabs"] = {"type": "http", "url": "https://api.elevenlabs.io/v1/mcp"}  # OAuth, off by default
    disabled += ["elevenlabs"] + (["agent-audio"] if vals.get("AGENT_AUDIO_ENABLED") == "false" else [])

    files: dict[str, str] = {}
    roles = KIT / "core/roles"
    role_files = [f"engine/{r}.md" for r in ("explorer", "worker", "qa", "reviewer")]
    role_files += ["heavy-worker.md", "writer.md"] + (["blender-modeler.md"] if art else [])
    for rel in role_files:
        text = render.render_tokens(claude_role(fill(read(roles / rel), roles / rel), rel, vals, engine_servers), token_form)
        name = re.search(r"^name: (.+)$", text, re.M).group(1).strip()
        files[f".claude/agents/{name}.md"] = text

    hook_rules, self_shared, self_lead = conditional_outputs(vals, off, blocks)
    shared = finish(read(KIT / "core/rules/shared.md"), "core/rules/shared.md").rstrip("\n") + "\n"
    if self_shared:
        shared += "\n" + render.render_tokens(self_shared, token_form).rstrip("\n") + "\n"
    files[".claude/rules/shared.md"] = shared
    for p in sorted((eb / "rules").glob("*.md")):
        files[f".claude/rules/{p.name}"] = render.render_tokens(engine_rule(fill(read(p), p), p.name), token_form)
    for s in BASE_SKILLS + (ART_SKILLS if art else []):
        for p in sorted((KIT / "core/skills" / s).iterdir()):
            if p.is_file() and p.suffix in (".md", ".py"):
                text = finish(read(p), p)
                files[f".claude/skills/{s}/{p.name}"] = quote_description(text, p.name) if p.name == "SKILL.md" else text

    lead = finish(read(KIT / "core/rules/lead.md"), "core/rules/lead.md").strip("\n")
    lead_part = ("# Lead only\n\nEverything below this heading is for the Lead (the main session). "
                 "If you are a subagent, stop reading here: it does not apply to you.\n\n" + lead + "\n")
    if self_lead:
        lead_part += "\n" + render.render_tokens(self_lead, token_form) + "\n"
    files["CLAUDE.md"] = finish(read(t / "CLAUDE.md.tmpl"), "CLAUDE.md.tmpl").rstrip("\n") + "\n\n" + lead_part
    files["AGENTS.md"] = finish(read(t / "AGENTS.md.tmpl"), "AGENTS.md.tmpl")
    blocks.setdefault("ENGINE_EXTERNAL_SKILLS", NO_EXTERNAL_SKILLS)
    files[".hub/external-skills.md"] = finish(read(t / "external-skills.md.tmpl"), "external-skills.md.tmpl")

    guard = KIT / "core/guards/destructive.py"
    if not guard.is_file():
        raise ContractError("core/guards/destructive.py is missing (contract section 8)")
    guard_text = read(guard)  # verbatim: it is code, not a template
    files[".claude/hooks/destructive_guard.py"] = guard_text
    files[".claude/hooks/kit_rules.py"] = read(HARNESS / "hooks/kit_rules.py")
    files[".claude/hooks/kit-rules.json"] = json.dumps(hook_rules, indent=2, ensure_ascii=False) + "\n"

    def hook(script: str, strict: bool) -> dict:
        h = {"type": "command", "command": "python", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/" + script],
             "timeout": 30}
        if strict:
            h["onFailure"] = "block"
        return h

    deny = [f"{tool}({g})" for tool in SHELL_TOOLS for g in GIT_DENY]
    settings = {
        "permissions": {"deny": deny},
        "hooks": {"PreToolUse": [
            {"matcher": "Bash|PowerShell", "hooks": [hook("destructive_guard.py", True)]},
            {"matcher": "Write|Edit|MultiEdit|NotebookEdit", "hooks": [hook("kit_rules.py", False)]}]},
        "disabledMcpjsonServers": disabled,
    }
    files[".claude/settings.json"] = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    files[".mcp.json"] = json.dumps(mcp, indent=2, ensure_ascii=False) + "\n"

    left = []
    for rel, text in files.items():
        if rel == ".claude/hooks/destructive_guard.py":
            continue
        names = sorted(set(LEFT.findall(text)))
        if names:
            left.append(f"  {rel}: {', '.join(names)}")
        if any(render.SECTION_MARK.match(line) for line in text.split("\n")):
            left.append(f"  {rel}: optional-section marker")
    if left:
        raise ContractError("not filled (add the values, see PLACEHOLDERS.md):\n" + "\n".join(left))
    for rel, text in files.items():
        if rel.endswith(".json"):
            json.loads(text)
    return files


def check(target: Path, files: dict[str, str]) -> int:
    bad = 0
    for rel, text in files.items():
        p = target / rel
        if not text:
            state = "same (not installed)" if not p.exists() else "differs (should not exist)"
        elif not p.exists():
            state = "missing"
        else:
            state = "same" if p.read_bytes() == text.encode("utf-8") else "differs"
        bad += not state.startswith("same")
        print(f"{state}: {rel}")
    print("check OK: every file matches" if not bad else f"check FAIL: {bad} file(s) differ or are missing")
    return 1 if bad else 0


def write(target: Path, files: dict[str, str], skip_existing: bool = False) -> None:
    existing = [rel for rel, text in files.items() if text and (target / rel).exists()]
    if existing and not skip_existing:
        raise ContractError("EXISTS (nothing written; compare and merge by hand, BOOTSTRAP.md step 4 notes):\n  "
                            + "\n  ".join(existing))
    for rel, text in files.items():
        p = target / rel
        if not text:
            continue
        if p.exists():
            print(f"EXISTS {p.as_posix()}: compare with the kit file and merge by hand (harness/claude-code/README.md)")
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        print(f"wrote {rel}")


def load_values(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise ContractError(f"values file not found: {path}")
    return render.resolve_values(json.loads(read(path)))


def cmd_project(a) -> int:
    proj = Path(a.project).resolve()
    vals = load_values(Path(a.values) if a.values else proj / ".hub/values.json")
    off = {s for s in a.off.split(",") if s}
    if off - set(render.SECTIONS):
        raise ContractError(f"--off: unknown section(s); known: {', '.join(render.SECTIONS)}")
    files = project_files(vals, off)
    if a.check:
        return check(proj, files)
    write(proj, files)
    print(f"claude-code project OK ({vals['ENGINE_ID']}, off: {a.off or 'none'})")
    return 0


def user_files(a) -> dict[str, str]:
    vals = load_values(Path(a.values))
    table = re.compile(r"^\| `\{\{([A-Z_]+)\}\}` \| ([^|]+?) \|", re.M)
    user = read(KIT / "core/rules/user.md")
    uv = dict(table.findall(user))
    uv.update({k: v for k, v in (("USER_ADDRESS", a.address), ("ANSWER_LANGUAGE", a.answer_language),
                                 ("DOC_LANGUAGE", vals.get("DOC_LANGUAGE", ""))) if v})
    blocks = render.read_blocks(HARNESS / "blocks.md")
    body = re.search(r"^```markdown\n(.*?)^```", user, re.M | re.S).group(1)
    body = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: uv[m.group(1)], render.fill_all(body, blocks))
    esc = render.render_tokens(render.fill_values(render.fill_all(read(KIT / "core/roles/escalation.md"), blocks),
                                                  vals, set(), "escalation.md"), token_form)
    esc = claude_role(esc, "escalation.md", vals, [])
    files = {".claude/CLAUDE.md": body, ".claude/agents/escalation.md": esc}
    if a.git_bash:
        files[".claude/settings.json"] = json.dumps(
            {"env": {"CLAUDE_CODE_GIT_BASH_PATH": a.git_bash}}, indent=2) + "\n"
    left = [rel for rel, text in files.items() if LEFT.search(text)]
    if left:
        raise ContractError(f"not filled: {', '.join(left)}")
    return files


def cmd_user(a) -> int:
    home = Path(a.home).expanduser() if a.home else Path.home()
    files = user_files(a)
    if a.check:
        return check(home, files)
    write(home, files, skip_existing=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("project", help="render the Claude Code project files")
    p.add_argument("--project", required=True, help="the game repository root")
    p.add_argument("--values", help="values JSON (default: <project>/.hub/values.json)")
    p.add_argument("--off", default="", help=f"optional sections to drop: {', '.join(render.SECTIONS)}")
    p.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    u = sub.add_parser("user", help="render the Claude Code user layer (~/.claude)")
    u.add_argument("--home", help="home folder (default: the user's home)")
    u.add_argument("--values", required=True, help="the project's .hub/values.json (for DOC_LANGUAGE)")
    u.add_argument("--git-bash", default="", help="bash.exe for CLAUDE_CODE_GIT_BASH_PATH (empty: no settings.json)")
    u.add_argument("--address", default="", help="how the AI addresses the user")
    u.add_argument("--answer-language", default="", help="language the Lead answers in")
    u.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    a = ap.parse_args()
    try:
        return cmd_project(a) if a.cmd == "project" else cmd_user(a)
    except (ContractError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
