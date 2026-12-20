#!/usr/bin/env python3
"""Codex CLI adapter for GameDevHub (Python 3.11+, stdlib only). Contract: harness/README.md.

  install.py project --project <dir> [--values <file>] [--off art,audio,lfs,multi-account] [--check]
      Renders every Codex project file in memory, refuses to write if one target exists or a {{placeholder}},
      {{skill:..}} token or optional-section marker is left, then writes all files. --check compares instead.
  install.py user --home <dir> --values <file> [--git-bash ..] [--address ..] [--answer-language ..] [--check]
      Writes ~/.codex/AGENTS.md and ~/.codex/agents/escalation.toml. A file that exists is never touched
      (prints EXISTS). --git-bash is accepted for the BOOTSTRAP call and unused: Codex needs no shell path.

Project files (repo-relative):
  AGENTS.md                      slim guidelines + "Shared rules" + "Lead rules" (+ self-check fallbacks)
  CLAUDE.md, .mcp.json           kept for other tools (contract section 7); Codex does not need them
  .codex/agents/<role>.toml      custom subagents; the shared rules are copied into developer_instructions
  .codex/code-rules/<rule>.md    engine code rules (Codex has no path-scoped rules; AGENTS.md says when to read)
  .codex/hooks.json + .codex/hooks/*   PreToolUse hooks: destructive guard (Bash), pattern rules (apply_patch)
  .codex/rules/GameDevHub.rules git commands that discard work (Starlark prefix_rule, decision forbidden)
  .hub/codex/lead-mcp.toml       Opt-in MCP snippet for a separate Lead-only session
  .agents/skills/<name>/         skills

Model ids: Codex ids differ from the omp MODEL_* values, so MODEL_* is not read. The defaults below can be
overridden per class with the optional values keys CODEX_MODEL_LIGHT, _WORKER, _HEAVY, _HEAVY_HIGH, _REVIEW,
_SECURITY, _ESCALATION.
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

# Native feature switches narrow available tools. Filesystem permissions and MCP still follow the parent,
# so tool classes also become instructions and MCP stays out of the delegating session configuration.
TOOL_BOUNDARY = {
    "read-only": "You are read-only. Do not create, edit, move or delete any file by any means (apply_patch, "
                 "redirection, scripts). Use the shell only to read and search (list, print, grep, git log/diff/show/status).",
    "read-shell": "You may run shell commands to inspect and to run checks, but you never create, edit, move or "
                  "delete files by any means. Output files that a build or test run writes by itself are fine.",
    "edit-docs": "You edit the documents and files the brief names. Use the shell only to read and search; do not "
                 "build, run tests or start programs.",
    "edit": None,
}
UNAVAILABLE_EXTRAS = {"ast-edit": "ast_edit", "eval": "eval", "debug": "debug", "image-generation": "generate_image"}
KNOWN_EXTRAS = set(UNAVAILABLE_EXTRAS) | {"web-search"}
# Default model per model-class (ids from https://learn.chatgpt.com/docs/models; account access is 미확인).
MODELS = {"light": "gpt-6-luna", "worker": "gpt-6-luna", "heavy": "gpt-6.1-sol", "heavy-high": "gpt-6.1-sol",
          "review": "gpt-6.1-sol", "security": "gpt-6.1-sol", "escalation": "gpt-6.1-sol"}
EFFORTS = {"low", "medium", "high"}
BASE_SKILLS = ["game-workflow", "evidence-gate", "playtest-bug", "game-dream"]
ART_SKILLS = ["meshy-handoff", "blender-modeler-ref"]
NO_EXTERNAL_SKILLS = "이 엔진의 공식 스킬은 키트가 아직 조사하지 않았다 `미확인`. 설치하는 외부 스킬이 없다."
LEFT = re.compile(r"\{\{(?:[A-Z0-9_]+|(?:skill|rule):[a-z0-9-]+)\}\}")
SUBAGENT_LINE = "You are a subagent. Do not start further subagents; only the Lead delegates."
GIT_PREFIXES = {
    "stash": "git stash", "checkout": "git checkout", "switch": "git switch", "restore": "git restore",
    "clean": "git clean",
}


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def unquote(v: str) -> str:
    """A raw YAML header scalar without its quotes (single quotes: '' is one quote; double: JSON-like escapes)."""
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    if len(v) >= 2 and v[0] == v[-1] == '"':
        try:
            return json.loads(v)
        except ValueError:
            return v[1:-1]
    return v


def toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def toml_text(s: str) -> str:
    """Long text: a multi-line literal string (no escapes needed) unless it holds ''', then a one-line string."""
    if "'''" in s:
        return toml_str(s)
    return "'''\n" + s.rstrip("\n") + "\n'''"


def token_form(kind: str, name: str) -> str:
    return f".agents/skills/{name}/SKILL.md" if kind == "skill" else f".codex/code-rules/{name}.md"


def model_for(vals: dict[str, str], model_class: str, rel: str) -> str:
    if model_class not in MODELS:
        raise ContractError(f"{rel}: unknown model-class {model_class!r}")
    return vals.get("CODEX_MODEL_" + model_class.upper().replace("-", "_")) or MODELS[model_class]


def codex_role(text: str, rel: str, vals: dict[str, str], shared: str | None) -> tuple[str, str]:
    """Filled core/roles file -> (agent name, Codex agent TOML). shared = text appended as 'Shared rules' (None: user level)."""
    h, body = render.split_header(text, rel)
    for key in ("role", "description", "tool-class", "model-class", "effort-class"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["tool-class"] not in TOOL_BOUNDARY or h["effort-class"] not in EFFORTS:
        raise ContractError(f"{rel}: unknown tool-class or effort-class")
    name = h["role"]
    parts = [body.strip("\n"), "## Codex notes (generated)", SUBAGENT_LINE]
    parts.append("Do not use MCP or persistent memory. Enable project MCP only in a separate Lead session.")
    boundary = TOOL_BOUNDARY[h["tool-class"]]
    if boundary:
        parts.append("Tool boundary (Codex cannot restrict this agent's tools, so this is a rule): " + boundary)
    extras = render.parse_list(h.get("tool-extras", ""))
    unknown = [e for e in extras if e not in KNOWN_EXTRAS]
    if unknown:
        raise ContractError(f"{rel}: unknown tool-extras {unknown}")
    missing = [UNAVAILABLE_EXTRAS[e] for e in extras if e in UNAVAILABLE_EXTRAS]
    if missing:
        parts.append(f"These tools do not exist in Codex: {', '.join(missing)}. Do the work with the shell and apply_patch.")
    if "preload-skills" in h:
        paths = []
        for s in render.parse_list(h["preload-skills"]):
            if s in BASE_SKILLS + ART_SKILLS:
                paths.append(f".agents/skills/{s}/SKILL.md")
            elif vals.get("BLENDER_SKILLS_DIR"):
                paths.append(f"{vals['BLENDER_SKILLS_DIR']}/{s}/SKILL.md")
            else:
                raise ContractError(f"{rel}: preload skill {s} needs the value BLENDER_SKILLS_DIR")
        parts.append("Before you start, read: " + ", ".join(f"`{p}`" for p in paths) + ".")
    if "output-schema" in h:
        schema = textwrap.dedent(h["output-schema"].strip("\n"))
        parts.append("## Final message structure\nEnd your final message with exactly one JSON object that matches this "
                     "schema (JSON Type Definition, written as YAML), and no text after it:\n```yaml\n" + schema + "\n```")
    if shared:
        parts.append("# Shared rules (every agent)\n\n" + shared.strip("\n"))
    effort = h["effort-class"]
    out = [f"# Generated by GameDevHub harness/codex/install.py from core/roles/{rel}. Do not edit by hand.",
           f"name = {toml_str(name)}", f"description = {toml_str(unquote(h['description']))}",
           f"model = {toml_str(model_for(vals, h['model-class'], rel))}", f"model_reasoning_effort = {toml_str(effort)}",
           "developer_instructions = " + toml_text("\n\n".join(parts)),
           "\n[features]", "memories = false", "apps = false", "plugins = false"]
    if h["tool-class"] in {"read-only", "edit-docs"}:
        out.append("shell_tool = false")
    return name, "\n".join(out) + "\n"


def safe_skill_header(text: str, rel: str) -> str:
    """SKILL.md header with name and description re-emitted as JSON strings (a plain YAML scalar with ': ' is invalid)."""
    h, body = render.split_header(text, rel)
    for key in ("name", "description"):
        if key not in h:
            raise ContractError(f"{rel}: skill header has no {key}")
    extra = [f"{k}: {v}" for k, v in h.items() if k not in ("name", "description")]
    head = ["---", f"name: {toml_str(unquote(h['name']))}", f"description: {toml_str(unquote(h['description']))}"] + extra
    return "\n".join(head) + "\n---\n" + body


def rule_items(vals: dict[str, str], finish) -> list[dict]:
    """Every core/rules/conditional file as {stem, h, body}; headers are filled and checked."""
    items = []
    for p in sorted((KIT / "core/rules/conditional").glob("*.md")):
        h, body = render.split_header(finish(read(p), p), p.name)
        for key in ("description", "kind", "applies-to", "match-on", "trigger", "match"):
            if key not in h:
                raise ContractError(f"{p.name}: header has no {key}")
        if h["kind"] not in ("judged", "pattern") or h["applies-to"] not in ("all", "lead") \
                or h["match-on"] not in ("text", "tool-call", "file-path"):
            raise ContractError(f"{p.name}: unknown kind, applies-to or match-on")
        items.append({"stem": p.stem, "h": h, "body": body.strip("\n")})
    return items


def is_hook_rule(item: dict) -> bool:
    """A pattern rule on tool calls for every agent runs as the apply_patch hook; the rest become self-checks."""
    h = item["h"]
    return h["kind"] == "pattern" and h["applies-to"] == "all" and h["match-on"] == "tool-call"


def hook_rule(item: dict) -> dict:
    h = item["h"]
    regex = unquote(h["match"])
    try:
        re.compile(regex)
    except re.error as e:
        raise ContractError(f"{item['stem']}: match is not a valid Python regex ({e})")
    files = [unquote(x) for x in render.parse_list(h.get("files", ""))] or ["**"]
    return {"name": item["stem"], "regex": regex, "files": files, "message": item["body"]}


def self_check(items: list[dict], heading: str, intro: str) -> str:
    if not items:
        return ""
    out = [f"## {heading}", "", intro, ""]
    for it in items:
        h = it["h"]
        out += [f"### {it['stem']}", unquote(h["trigger"])]
        if h["match-on"] == "file-path":
            out.append(f"Applies to files matching `{unquote(h['match'])}`.")
        out += [it["body"], ""]
    return "\n".join(out).rstrip("\n")


def code_rules_section(eb: Path, finish) -> str:
    lines = []
    for p in sorted((eb / "rules").glob("*.md")):
        h, _ = render.split_header(finish(read(p), p), p.name)
        globs = ", ".join(f"`{unquote(g)}`" for g in render.parse_list(h.get("globs", "")))
        lines.append(f"- Files matching {globs}: read `.codex/code-rules/{p.stem}.md` first.")
    if not lines:
        return ""
    return "\n".join(["## Code rules by path (read before you edit)", "",
                      "Codex has no path-scoped rules. Before you edit or review a file, read the rule file for its path:", ""]
                     + lines)


def git_rules() -> str:
    quoted = ", ".join(f'"{g}"' for g in GIT_PREFIXES)
    return textwrap.dedent(f'''\
        # GameDevHub: git commands that discard work. Parallel agents share one working tree.
        # Written by harness/codex/install.py. Format: https://learn.chatgpt.com/docs/agent-configuration/rules
        # A prefix rule cannot tell `git stash list` or `git restore --staged` from the harmful forms, so it blocks
        # them too. The destructive_guard.py hook is the precise check (core/guards/destructive.spec.json).

        prefix_rule(
            pattern = ["git", [{quoted}]],
            decision = "forbidden",
            justification = "Discards or moves other agents' uncommitted work. Report blocked and ask the Lead.",
            match = [["git", "stash"], ["git", "checkout", "main"]],
            not_match = [["git", "status"]],
        )

        prefix_rule(
            pattern = ["git", "reset", ["--hard", "--keep", "--merge"]],
            decision = "forbidden",
            justification = "Discards uncommitted work. Report blocked and ask the Lead.",
            match = [["git", "reset", "--hard"]],
            not_match = [["git", "reset", "--soft"]],
        )
        ''')


def hook_command(script: str) -> tuple[str, str]:
    """(posix command, Windows command): run .codex/hooks/<script> from the git root, whatever the hook's cwd is."""
    code = ("import os,runpy,subprocess;"
            "r=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True).stdout.strip() or os.getcwd();"
            f"runpy.run_path(r+'/.codex/hooks/{script}',run_name='__main__')")
    return f'python3 -c "{code}"', f'py -3 -c "{code}"'


def hooks_json() -> str:
    entries = []
    for matcher, script, msg in (("^Bash$", "destructive_guard.py", "GameDevHub: checking the shell command"),
                                 ("^apply_patch$", "pattern_rules.py", "GameDevHub: checking the patch against pattern rules")):
        cmd, cmd_win = hook_command(script)
        entries.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd, "commandWindows": cmd_win,
                                                        "timeout": 30, "statusMessage": msg}]})
    return json.dumps({"hooks": {"PreToolUse": entries}}, indent=2, ensure_ascii=False) + "\n"


def mcp_servers_from(text: str, what: str, wrapped: bool) -> dict[str, dict]:
    """Engine MCP JSON -> {name: server}. wrapped: a whole {"mcpServers": {...}} file; else the member lines of
    ENGINE_MCP_BLOCK (contract 5.1: parsed as `{` + block + `"_": {}}`)."""
    text = text.strip()
    if not text:
        return {}
    try:
        data = json.loads(text if wrapped else "{" + text + '"_": {}}')
    except ValueError as e:
        raise ContractError(f"{what}: not valid JSON ({e})")
    servers = data.get("mcpServers", {}) if wrapped else {k: v for k, v in data.items() if k != "_"}
    if not isinstance(servers, dict):
        raise ContractError(f"{what}: mcpServers is not an object")
    return servers


def toml_server(name: str, s: dict, what: str, extra: list[str] | None = None) -> list[str]:
    """One MCP server as [mcp_servers.<name>] TOML (fields: https://learn.chatgpt.com/docs/extend/mcp).
    JSON keys: type, url, command, args, cwd, env, timeout (milliseconds, as in the omp entry), enabled."""
    allowed = {"type", "url", "command", "args", "env", "cwd", "timeout", "enabled"}
    if set(s) - allowed:
        raise ContractError(f"{what}: MCP server {name} has fields the Codex conversion does not handle: {sorted(set(s) - allowed)}")
    out = [f"[mcp_servers.{name}]"]
    if "url" in s:
        out.append(f"url = {toml_str(s['url'])}")
    elif "command" in s:
        out.append(f"command = {toml_str(s['command'])}")
        out.append("args = [" + ", ".join(toml_str(a) for a in s.get("args", [])) + "]")
        if "cwd" in s:
            out.append(f"cwd = {toml_str(s['cwd'])}")
    else:
        raise ContractError(f"{what}: MCP server {name} has neither url nor command")
    if "timeout" in s:
        out.append(f"tool_timeout_sec = {-(-int(s['timeout']) // 1000)}")
    if "enabled" in s:
        out.append(f"enabled = {'true' if s['enabled'] else 'false'}")
    out += extra or []
    if s.get("env"):
        out += ["", f"[mcp_servers.{name}.env]"] + [f"{k} = {toml_str(v)}" for k, v in s["env"].items()]
    return out


def config_toml(vals: dict[str, str], engine_servers: dict[str, dict]) -> str:
    for key in ("AGENT_AUDIO_PYTHON", "AGENT_AUDIO_DIR", "AGENT_AUDIO_HOME", "AGENT_AUDIO_ENABLED"):
        if key not in vals:
            raise ContractError(f"values: {key} is missing (see PLACEHOLDERS.md)")
    if vals["AGENT_AUDIO_ENABLED"] not in ("true", "false"):
        raise ContractError("values: AGENT_AUDIO_ENABLED must be true or false")
    out = ["# Project config layer (loaded only after the project is trusted). Written by harness/codex/install.py.",
           "# No secrets here. The Codex login lives in ~/.codex/auth.json or the OS credential store.",
           "# MCP fields: https://learn.chatgpt.com/docs/extend/mcp", ""]
    for name, s in engine_servers.items():
        out += toml_server(name, s, "engine MCP") + [""]
    # timeout 600 s mirrors the omp entry; startup 120 s is this adapter's choice (the key is documented).
    audio = {"command": vals["AGENT_AUDIO_PYTHON"], "args": ["-I", "-m", "agent_audio.mcp_server"],
             "cwd": vals["AGENT_AUDIO_DIR"], "env": {"AGENT_AUDIO_HOME": vals["AGENT_AUDIO_HOME"]},
             "timeout": 600000, "enabled": vals["AGENT_AUDIO_ENABLED"] == "true"}
    out += toml_server("agent-audio", audio, "agent-audio", ["startup_timeout_sec = 120"]) + [""]
    out += ["# Optional, off by default (remote server, OAuth). To use it: set enabled = true, then run",
            "# `codex mcp login elevenlabs` and click Allow in the browser. Never write a key into this file.",
            "# Whether Codex completes this server's OAuth is 미확인.",
            "[mcp_servers.elevenlabs]", 'url = "https://api.elevenlabs.io/v1/mcp"', "enabled = false", ""]
    return "\n".join(out)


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

    def finish(text: str, src: object) -> str:
        text = render.fill_values(render.fill_all(text, blocks), vals, off, src)
        return render.render_tokens(text, token_form)

    items = rule_items(vals, finish)
    hook_rules = [hook_rule(i) for i in items if is_hook_rule(i)]
    shared_checks = self_check([i for i in items if not is_hook_rule(i) and i["h"]["applies-to"] == "all"],
                               "Self-check before you send",
                               "Codex has no judge model watching your output. Before you send a message or a report, "
                               "check it against each item below. If one applies, fix it first.")
    lead_checks = self_check([i for i in items if not is_hook_rule(i) and i["h"]["applies-to"] == "lead"],
                             "Lead self-check (before you act)",
                             "Codex cannot tell the Lead from a subagent in a hook, so the Lead-only rules are checks you "
                             "run yourself before the action they name.")
    shared = "\n\n".join(x for x in (finish(read(KIT / "core/rules/shared.md"), "core/rules/shared.md").strip("\n"),
                                      code_rules_section(eb, finish), shared_checks) if x)

    files: dict[str, str] = {}
    roles = KIT / "core/roles"
    role_files = [f"engine/{r}.md" for r in ("explorer", "worker", "qa", "reviewer")]
    role_files += ["heavy-worker.md", "writer.md"] + (["blender-modeler.md"] if art else [])
    for rel in role_files:
        name, toml = codex_role(finish(read(roles / rel), roles / rel), rel, vals, shared)
        files[f".codex/agents/{name}.toml"] = toml
    for p in sorted((eb / "rules").glob("*.md")):
        files[f".codex/code-rules/{p.name}"] = finish(read(p), p)
    for s in BASE_SKILLS + (ART_SKILLS if art else []):
        for p in sorted((KIT / "core/skills" / s).iterdir()):
            if p.is_file() and p.suffix in (".md", ".py"):
                text = finish(read(p), p)
                files[f".agents/skills/{s}/{p.name}"] = safe_skill_header(text, p.name) if p.name == "SKILL.md" else text
    t = KIT / "templates/project"
    guidelines = finish(read(t / "AGENTS.md.tmpl"), "AGENTS.md.tmpl")
    guidelines = re.sub(r"<!-- Kit:.*?-->\n\n?", "", guidelines, flags=re.S)
    lead = finish(read(KIT / "core/rules/lead.md"), "core/rules/lead.md").strip("\n")
    files["AGENTS.md"] = "\n\n".join([guidelines.strip("\n"), "# Shared rules (every agent)\n\n" + shared,
                                      "# Lead rules (the main session only)\n\n" + "\n\n".join(x for x in (lead, lead_checks) if x)]) + "\n"
    files["CLAUDE.md"] = finish(read(t / "CLAUDE.md.tmpl"), "CLAUDE.md.tmpl")
    blocks.setdefault("ENGINE_EXTERNAL_SKILLS", NO_EXTERNAL_SKILLS)
    files[".hub/external-skills.md"] = finish(read(t / "external-skills.md.tmpl"), "external-skills.md.tmpl")
    root_mcp = finish(read(t / "root.mcp.json.tmpl"), "root.mcp.json.tmpl")
    files[".mcp.json"] = root_mcp if root_mcp.strip() else ""
    servers = mcp_servers_from(root_mcp, "root .mcp.json", True)
    for name, s in mcp_servers_from(finish(blocks.get("ENGINE_MCP_BLOCK", ""), "ENGINE_MCP_BLOCK"), "ENGINE_MCP_BLOCK", False).items():
        if name in servers:
            raise ContractError(f"engine MCP server {name} is defined twice")
        servers[name] = s
    files[".hub/codex/lead-mcp.toml"] = config_toml(vals, servers)
    files[".codex/hooks.json"] = hooks_json()
    files[".codex/hooks/destructive_guard.py"] = read(KIT / "core/guards/destructive.py")
    files[".codex/hooks/pattern_rules.py"] = read(HARNESS / "hooks/pattern_rules.py")
    files[".codex/hooks/pattern_rules.json"] = json.dumps(hook_rules, indent=2, ensure_ascii=False) + "\n"
    files[".codex/rules/GameDevHub.rules"] = git_rules()
    left = []
    for rel, text in files.items():
        names = sorted(set(LEFT.findall(text)))
        if names:
            left.append(f"  {rel}: {', '.join(names)}")
        if any(render.SECTION_MARK.match(line) for line in text.split("\n")):
            left.append(f"  {rel}: optional-section marker")
    if left:
        raise ContractError("not filled (add the values, see PLACEHOLDERS.md):\n" + "\n".join(left))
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
            print(f"EXISTS {p.as_posix()}: compare with the kit file and merge by hand (harness/codex/README.md)")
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
    print(f"codex project OK ({vals['ENGINE_ID']}, off: {a.off or 'none'})")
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
    body = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: uv.get(m.group(1), m.group(0)), render.fill_all(body, blocks))
    # Codex keeps the Lead and shared rules in one file: "`AGENTS.md` and `AGENTS.md`" reads as a mistake.
    body = re.sub(r"(`[^`\n]+`) and \1", r"\1", body)
    text = render.render_tokens(render.fill_all(read(KIT / "core/roles/escalation.md"), blocks), token_form)
    _, esc = codex_role(text, "escalation.md", vals, None)
    files = {".codex/AGENTS.md": body, ".codex/agents/escalation.toml": esc}
    left = [rel for rel, t in files.items() if LEFT.search(t)]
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
    p = sub.add_parser("project", help="render the Codex project files")
    p.add_argument("--project", required=True, help="the game repository root")
    p.add_argument("--values", help="values JSON (default: <project>/.hub/values.json)")
    p.add_argument("--off", default="", help=f"optional sections to drop: {', '.join(render.SECTIONS)}")
    p.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    u = sub.add_parser("user", help="render the Codex user layer (~/.codex)")
    u.add_argument("--home", help="home folder (default: the user's home)")
    u.add_argument("--values", required=True, help="the project's .hub/values.json (for DOC_LANGUAGE)")
    u.add_argument("--git-bash", default="", help="accepted, unused (Codex needs no shell path)")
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
