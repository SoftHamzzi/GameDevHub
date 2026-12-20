#!/usr/bin/env python3
"""Mixdog adapter for GameDevHub (Python 3.11+, stdlib only). Contract: harness/README.md.

Mixdog (Desktop app) has no project folder that holds agents, rules or MCP settings: agents, workflows, skills
and MCP servers are machine-wide and are created through its `setup` tool. So `project` renders

  .hub/mixdog/SETUP_PROMPT.md     the one prompt the user pastes into a Mixdog Desktop conversation
  .hub/mixdog/workflow.md         workflow body: shared rules + lead rules + fallback rules (delivered to every agent)
  .hub/mixdog/agents/<id>.md      one source file per agent the prompt creates (header + body)
  .hub/mixdog/rules/<name>.md     engine code rules (read on demand, referenced from the workflow)
  .hub/mixdog/plugin/             local plugin registered in place: plugin.json, skills/, hooks/hooks.json,
                                  guards/destructive.py
  .mixdog/lsp.json                language server registry (only when the engine gives an LSP block)
  CLAUDE.md, AGENTS.md            project files (templates/project)

and `user` renders ~/.claude/CLAUDE.md (the global instruction file Mixdog reads in mode `claude`/`all`).
No root `.mcp.json` is written: Mixdog ignores project `.mcp.json` files (README, "근거").

  install.py project --project DIR [--values FILE] [--off art,audio,lfs,multi-account] [--check]
  install.py user [--home DIR] --values FILE [--address TEXT] [--answer-language TEXT] [--check]

Everything is rendered in memory first: blocks (engine adapter.md, agent-blocks.md, blender-export.md,
harness/mixdog/blocks.md), then optional sections and values, then {{skill:..}}/{{rule:..}} tokens.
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

OUT = ".hub/mixdog"
TOOL_CLASSES = {"read-only", "read-shell", "edit-docs", "edit", "all"}
# Only `read-only` can be enforced: AGENT.md frontmatter `permission: read` (README, "역할과 모델").
PERMISSION = {"read-only": "read"}
MODEL_CLASSES = {"light", "worker", "heavy", "heavy-high", "review", "security", "escalation"}
EFFORTS = {"low", "medium", "high"}
BASE_SKILLS = ["game-workflow", "evidence-gate", "playtest-bug", "game-dream"]
ART_SKILLS = ["meshy-handoff", "blender-modeler-ref"]
NO_EXTERNAL_SKILLS = "이 엔진의 공식 스킬은 키트가 아직 조사하지 않았다 `미확인`. 설치하는 외부 스킬이 없다."
# Roles whose Mixdog name collides with a bundled agent: not created; the text is added to the workflow.
BUNDLED = {"heavy-worker.md": "heavy-worker", "writer.md": "writer"}
ENGINE_ROLES = [f"engine/{r}.md" for r in ("explorer", "worker", "qa", "reviewer")]
LEFT = re.compile(r"\{\{(?:[A-Z0-9_]+|(?:skill|rule):[a-z0-9-]+)\}\}")
SECRET_KEY = re.compile(r"authorization|cookie|api[-_]?key|token|password|secret", re.I)  # extended-actions.mjs:135
LSP_LANGUAGES = {"clangd": ["c", "cpp", "objective-c"], "omnisharp": ["csharp"], "csharp-ls": ["csharp"]}
EXT_LANGUAGES = {".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".cc": "cpp", ".cs": "csharp", ".csx": "csharp"}
MCP_KEYS = {"type", "command", "args", "cwd", "env", "url", "timeout", "enabled"}
RULE_NOTE = {"all": "every agent", "lead": "the Lead only"}


def token_form(kind: str, name: str) -> str:
    return name if kind == "skill" else f"{OUT}/rules/{name}.md"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == '"':
        return s[1:-1].replace('\\"', '"')
    return s


def role_source(text: str, rel: str) -> tuple[str, str]:
    """core/roles header -> (raw role name, agent source file text). The file has its own small header
    (id, description, model-class, effort-class, permission) and then the body."""
    h, body = render.split_header(text, rel)
    for key in ("role", "description", "tool-class", "model-class", "effort-class"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["tool-class"] not in TOOL_CLASSES or h["model-class"] not in MODEL_CLASSES or h["effort-class"] not in EFFORTS:
        raise ContractError(f"{rel}: unknown tool-class, model-class or effort-class")
    desc = " ".join(unquote(h["description"]).split())
    out = ["---", f"id: {h['role']}", f"description: {desc}", f"model-class: {h['model-class']}",
           f"effort-class: {h['effort-class']}", f"permission: {PERMISSION.get(h['tool-class'], 'default')}",
           "mcp: []", "memory: false", "---"]
    body = "Do not use MCP or persistent memory. Use a separate Lead-only workspace for MCP.\n\n" + body
    pre = render.parse_list(h.get("preload-skills", ""))
    extra = "".join(f"Before anything else, read `{{{{BLENDER_SKILLS_DIR}}}}/{s}/SKILL.md`.\n" for s in pre)
    if extra:
        extra += "\n"
    tail = ""
    if "output-schema" in h:
        tail = ("\nEnd your final message with exactly one JSON object that matches this schema "
                "(JSON Type Definition, written as YAML):\n"
                "```yaml\n" + textwrap.dedent(h["output-schema"]).strip("\n") + "\n```\n")
    return h["role"], "\n".join(out) + "\n" + extra + body.lstrip("\n").rstrip("\n") + "\n" + tail


def rule_section(text: str, rel: str) -> tuple[str, str, str]:
    """core/rules/conditional header -> (applies-to, heading, section text). Mixdog has no conditional rule
    engine, so every rule takes the fallback of harness/README.md section 4.1 (3)."""
    h, body = render.split_header(text, rel)
    for key in ("description", "kind", "applies-to", "match-on", "trigger"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["applies-to"] not in RULE_NOTE:
        raise ContractError(f"{rel}: unknown applies-to")
    return h["applies-to"], Path(rel).stem, f"Trigger: {h['trigger']}\n\n{body.strip()}\n"


def engine_rule(text: str, rel: str) -> tuple[str, str, str]:
    """engines/<e>/rules/*.md -> (name, globs, installed text without the header)."""
    h, body = render.split_header(text, rel)
    for key in ("description", "globs"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    return Path(rel).stem, h["globs"], f"{unquote(h['description'])}\n\n{body.strip()}\n"


def parse_members(block: str, label: str) -> dict:
    """`"name": {...},` members (harness/README.md section 5.1) -> dict."""
    text = block.strip().rstrip(",")
    if not text:
        return {}
    try:
        return json.loads("{" + text + "}")
    except json.JSONDecodeError as e:
        raise ContractError(f"{label}: not valid JSON members: {e}") from e


def mixdog_server(name: str, cfg: dict, label: str) -> tuple[dict, bool]:
    """One engine MCP member -> (add_mcp_server `server` object, enabled)."""
    unknown = set(cfg) - MCP_KEYS
    if unknown:
        raise ContractError(f"{label}: {name}: unknown MCP keys {sorted(unknown)}")
    kind = cfg.get("type") or ("stdio" if "command" in cfg else "http")
    server: dict = {"name": name, "type": kind}
    if kind == "stdio":
        if "command" not in cfg:
            raise ContractError(f"{label}: {name}: stdio server without command")
        for k in ("command", "args", "cwd"):
            if k in cfg:
                server[k] = cfg[k]
        env = cfg.get("env") or {}
        bad = [k for k in env if SECRET_KEY.search(k)]
        if bad:
            raise ContractError(f"{label}: {name}: env keys look like secrets ({bad}); name them in env_vars instead")
        if env:
            server["env"] = env
    elif "url" in cfg:
        server["url"] = cfg["url"]
    else:
        raise ContractError(f"{label}: {name}: {kind} server without url")
    if "timeout" in cfg:
        server["toolTimeoutSec"] = max(1, round(cfg["timeout"] / 1000))
    return server, cfg.get("enabled", True) is not False


def lsp_registry(block: str, label: str) -> str:
    """LSP_BLOCK members -> `.mixdog/lsp.json` (object form of the registry; each server needs `languages`).
    A member whose fileTypes have no Mixdog (Monaco) language id is skipped with a warning (README, 알려진 차이);
    returns "" when nothing is left."""
    members = parse_members(block, label)
    servers = {}
    for name, cfg in members.items():
        if "fileTypes" in cfg:
            langs = [EXT_LANGUAGES.get(ext) for ext in cfg["fileTypes"]]
            if None in langs:
                print(f"warning: {label}: {name}: file types {cfg['fileTypes']} have no Mixdog language id; "
                      "not registered", file=sys.stderr)
                continue
            languages = sorted(set(langs))
        elif name in LSP_LANGUAGES:
            languages = LSP_LANGUAGES[name]
        else:
            raise ContractError(f"{label}: no Mixdog language ids known for LSP server {name!r} (add it to LSP_LANGUAGES)")
        args = list(cfg.get("args", []))
        # Mixdog does not substitute $PID: drop the host-process pair, refuse any other use.
        while "$PID" in args:
            i = args.index("$PID")
            if i == 0 or args[i - 1] != "--hostPID":
                raise ContractError(f"{label}: {name}: $PID used other than as `--hostPID $PID`")
            del args[i - 1:i + 1]
        entry = {"command": cfg["command"], "languages": languages}
        if args:
            entry["args"] = args
        servers[name] = entry
    return json.dumps({"servers": servers}, indent=2) + "\n" if servers else ""


def call(action: str, **fields) -> str:
    return "```json\n" + json.dumps({"action": action, **fields}, indent=2, ensure_ascii=False) + "\n```"


def project_files(vals: dict[str, str], off: set[str], proj: Path) -> dict[str, str]:
    """Rendered text for every project file, keyed by repo-relative path ('' = do not install)."""
    engine = vals.get("ENGINE_ID")
    if not engine or not (KIT / "engines" / engine).is_dir():
        raise ContractError(f"values: ENGINE_ID {engine!r} is not a folder under engines/")
    eb = KIT / "engines" / engine
    art = "art" not in off
    audio = "audio" not in off
    srcs = [eb / "adapter.md", eb / "agent-blocks.md", HARNESS / "blocks.md"] + ([eb / "blender-export.md"] if art else [])
    blocks = render.load(srcs)
    render.require(blocks, ["ENGINE_BLOCK_EXPLORER", "ENGINE_BLOCK_WORKER", "ENGINE_BLOCK_HEAVY", "ENGINE_BLOCK_QA",
                            "ENGINE_BLOCK_REVIEWER", "ENGINE_RULE_LINES", "HARNESS_MCP_AFTER_RESTART"], eb / "agent-blocks.md")
    if art:
        render.require(blocks, ["ENGINE_EXPORT_RULES"], eb / "blender-export.md")
    blocks["KIT_LEAD_RULES"] = read(KIT / "core/rules/lead.md").strip("\n")

    def finish(text: str, src: object) -> str:
        text = render.fill_values(render.fill_all(text, blocks), vals, off, src)
        return render.render_tokens(text, token_form)

    def fv(text: str) -> str:
        return finish(text, "value")

    files: dict[str, str] = {}
    roles = KIT / "core/roles"
    rows, addenda = [], []
    role_files = ENGINE_ROLES + ["heavy-worker.md", "writer.md"] + (["blender-modeler.md"] if art else []) + ["escalation.md"]
    for rel in role_files:
        raw = render.fill_all(read(roles / rel), blocks)
        name, source = role_source(raw, rel)
        if rel in BUNDLED:
            body = source.split("\n---\n", 1)[1]
            addenda.append(f"### Role addendum for the bundled agent `{BUNDLED[rel]}`\n\n"
                           f"Applies only when you are the `{BUNDLED[rel]}` agent.\n\n{body.strip()}\n")
            continue
        text = finish(source, roles / rel)
        rid = re.search(r"^id: (.+)$", text, re.M).group(1).strip()
        files[f"{OUT}/agents/{rid}.md"] = text
        h = render.split_header(raw, rel)[0]
        rows.append(f"| `{fv(name)}` | `{OUT}/agents/{fv(name)}.md` | {h['model-class']} | {h['effort-class']} | "
                    f"{PERMISSION.get(h['tool-class'], 'default')} |")
    # workflow body: shared rules, fallback rules for every agent, engine rules, lead rules, addenda
    parts = ["# {{GAME_TITLE}} workflow ({{ENGINE}})\n\nThis text reaches the Lead and every subagent. Sections marked "
             "\"Lead only\" are for the Lead; a subagent ignores them.\n",
             "## Shared rules (every agent)\n\n" + read(KIT / "core/rules/shared.md").strip() + "\n"]
    cond = {"all": [], "lead": []}
    for p in sorted((KIT / "core/rules/conditional").glob("*.md")):
        who, title, section = rule_section(render.fill_all(read(p), blocks), p.name)
        cond[who].append(f"### {title}\n\n{section}")
    parts.append("## Self-check before you send (every agent)\n\nMixdog has no conditional rules: before you send a "
                 "message or write a file, check yourself against each rule below.\n\n" + "\n".join(cond["all"]))
    erules = []
    for p in sorted((eb / "rules").glob("*.md")):
        name, globs, text = engine_rule(render.fill_all(read(p), blocks), p.name)
        files[f"{OUT}/rules/{name}.md"] = finish(text, p)
        erules.append(f"- Read `{OUT}/rules/{name}.md` before you edit or review files matching {globs}.")
    if erules:
        parts.append("## Engine code rules (every agent)\n\n" + "\n".join(erules) + "\n")
    parts.append("# Lead rules (Lead only; a subagent ignores everything under this heading)\n\n"
                 + read(KIT / "core/rules/lead.md").strip() + "\n")
    if cond["lead"]:
        parts.append("## Self-check before you send (Lead only)\n\n" + "\n".join(cond["lead"]))
    if addenda:
        parts.append("# Role addenda for Mixdog's bundled agents (read only the one for your own role)\n\n"
                     + "\n".join(addenda))
    files[f"{OUT}/workflow.md"] = finish("\n".join(parts), "workflow")
    # plugin: skills, guard hook, manifest
    plugin = f"{OUT}/plugin"
    skills = BASE_SKILLS + (ART_SKILLS if art else [])
    for s in skills:
        for p in sorted((KIT / "core/skills" / s).iterdir()):
            if p.is_file() and p.suffix in (".md", ".py"):
                files[f"{plugin}/skills/{s}/{p.name}"] = finish(read(p), p)
    files[f"{plugin}/guards/destructive.py"] = read(KIT / "core/guards/destructive.py")
    files[f"{plugin}/hooks/hooks.json"] = json.dumps({"hooks": {"PreToolUse": [{
        "matcher": "shell|terminal",
        "hooks": [{"type": "command", "command": "python", "args": ["${CLAUDE_PLUGIN_ROOT}/guards/destructive.py"]}]}]}},
        indent=2) + "\n"
    plugin_name = fv("{{AGENT_PREFIX}}-GameDevHub")
    files[f"{plugin}/plugin.json"] = json.dumps({
        "name": plugin_name, "version": "1.0.0", "skills": "./skills/",
        "description": fv("Skills and the destructive-command guard for {{GAME_TITLE}} (GameDevHub)")}, indent=2) + "\n"
    # MCP servers for the prompt: engine members and the root file, agent-audio, optional ElevenLabs
    servers = []
    root_text = finish(read(KIT / "templates/project/root.mcp.json.tmpl"), "root.mcp.json.tmpl")
    root = json.loads(root_text)["mcpServers"] if root_text.strip() else {}
    members = parse_members(finish(blocks.get("ENGINE_MCP_BLOCK", ""), "ENGINE_MCP_BLOCK"), "ENGINE_MCP_BLOCK")
    dup = set(root) & set(members)
    if dup:
        raise ContractError(f"engine MCP servers in both ENGINE_MCP_BLOCK and ENGINE_ROOT_MCP_JSON: {sorted(dup)}")
    for name, cfg in {**root, **members}.items():
        servers.append(mixdog_server(name, cfg, "engine MCP"))
    engine_calls = "\n\n".join(
        f"Server `{s['name']}`:\n\n{call('add_mcp_server', server=s)}"
        + ("" if on else "\n\nThen turn it off: `set_mcp_enabled` with its name and `enabled: false`.")
        for s, on in servers) or "This engine has no MCP server. Skip 2.1."
    audio_server = {"name": "agent-audio", "type": "stdio", "command": fv("{{AGENT_AUDIO_PYTHON}}"),
                    "args": ["-I", "-m", "agent_audio.mcp_server"], "cwd": fv("{{AGENT_AUDIO_DIR}}"),
                    "env": {"AGENT_AUDIO_HOME": fv("{{AGENT_AUDIO_HOME}}")}, "toolTimeoutSec": 600}
    enabled = fv("{{AGENT_AUDIO_ENABLED}}")
    if enabled not in ("true", "false"):
        raise ContractError(f"values: AGENT_AUDIO_ENABLED must be true or false, got {enabled!r}")
    scope_names = [s["name"] for s, _ in servers] + ["agent-audio"]
    root_dir = proj.resolve().as_posix()
    gen = {
        "PROJECT_ROOT": root_dir,
        "PLUGIN_DIR": f"{root_dir}/{plugin}",
        "PLUGIN_NAME": plugin_name,
        "WORKFLOW_ID": fv("{{AGENT_PREFIX}}-workflow"),
        "WORKFLOW_NAME": fv("{{GAME_TITLE}} workflow"),
        "ROLE_TABLE": "\n".join(rows),
        "ENGINE_MCP_CALLS": engine_calls,
        "AUDIO_CALL": call("add_mcp_server", server=audio_server),
        "AUDIO_ENABLED": enabled,
        "AUDIO_PYTHON": audio_server["command"],
        "SCOPE_NAMES": ", ".join(f"`{n}`" for n in scope_names),
        "SKILL_LIST": ", ".join(f"`{s}`" for s in skills),
        "ENGINE": fv("{{ENGINE}}"),
        "ART_STEP": ("Art is on: `blender-modeler` is in the table. Its text refers to the Blender skill pack folder "
                     + fv("`{{BLENDER_SKILLS_DIR}}`") + ".") if art else "Art is off: there is no `blender-modeler`.",
        "ELEVENLABS_CALL": call("add_mcp_server", server={"name": "elevenlabs", "type": "http",
                                                          "url": "https://api.elevenlabs.io/v1/mcp"}),
    }
    prompt = read(HARNESS / "templates/SETUP_PROMPT.md.tmpl")
    for k, v in gen.items():
        prompt = prompt.replace(f"@@{k}@@", v)
    if re.search(r"@@[A-Z_]+@@", prompt):
        raise ContractError("SETUP_PROMPT.md.tmpl: unknown @@NAME@@ left: " + ", ".join(sorted(set(re.findall(r"@@[A-Z_]+@@", prompt)))))
    files[f"{OUT}/SETUP_PROMPT.md"] = finish(prompt, "SETUP_PROMPT.md.tmpl")
    # language servers
    lsp = finish(blocks.get("LSP_BLOCK", ""), "LSP_BLOCK")
    files[".mixdog/lsp.json"] = lsp_registry(lsp, "LSP_BLOCK") if lsp.strip() else ""
    t = KIT / "templates/project"
    files["CLAUDE.md"] = finish(read(t / "CLAUDE.md.tmpl"), "CLAUDE.md.tmpl")
    files["AGENTS.md"] = finish(read(t / "AGENTS.md.tmpl"), "AGENTS.md.tmpl")
    blocks.setdefault("ENGINE_EXTERNAL_SKILLS", NO_EXTERNAL_SKILLS)
    files[".hub/external-skills.md"] = finish(read(t / "external-skills.md.tmpl"), "external-skills.md.tmpl")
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
            print(f"EXISTS {p.as_posix()}: compare with the kit file and merge by hand (harness/mixdog/README.md)")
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
    files = project_files(vals, off, proj)
    if a.check:
        return check(proj, files)
    write(proj, files)
    print(f"mixdog project OK ({vals['ENGINE_ID']}, off: {a.off or 'none'}); next: {OUT}/SETUP_PROMPT.md")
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
    files = {".claude/CLAUDE.md": body}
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
    p = sub.add_parser("project", help="render the Mixdog project files and the setup prompt")
    p.add_argument("--project", required=True, help="the game repository root")
    p.add_argument("--values", help="values JSON (default: <project>/.hub/values.json)")
    p.add_argument("--off", default="", help=f"optional sections to drop: {', '.join(render.SECTIONS)}")
    p.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    u = sub.add_parser("user", help="render the global instruction file (~/.claude/CLAUDE.md)")
    u.add_argument("--home", help="home folder (default: the user's home)")
    u.add_argument("--values", required=True, help="the project's .hub/values.json (for DOC_LANGUAGE)")
    u.add_argument("--git-bash", default="", help="accepted for contract parity; Mixdog does not use it")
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
