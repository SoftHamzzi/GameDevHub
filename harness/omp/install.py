#!/usr/bin/env python3
"""omp adapter for GameDevHub (Python 3.11+, stdlib only). Contract: harness/README.md.

  install.py project --project DIR [--values FILE] [--off art,audio,lfs,multi-account] [--check]
      Renders everything omp reads in the project: .omp/{AGENTS.md, RULES.md, config.yml, mcp.json, lsp.json},
      .omp/agents/*, .omp/rules/*, .omp/skills/*, .omp/extensions/destructive-guard.ts,
      .omp/extension-tests/destructive-guard.test.ts, CLAUDE.md, root AGENTS.md and root .mcp.json
      (only when the engine has one). --values defaults to DIR/.hub/values.json.
  install.py user [--home DIR] --values FILE [--git-bash PATH] [--address TEXT] [--answer-language TEXT] [--check]
      Renders the omp user layer: ~/.omp/agent/{AGENTS.md, config.yml, agents/escalation.md}.
      An existing file is never overwritten: it is reported as EXISTS for a hand merge.

Everything is rendered in memory first: blocks (engine adapter.md, agent-blocks.md, blender-export.md,
harness/omp/blocks.md), then optional sections and values, then {{skill:..}}/{{rule:..}} tokens.
`project` writes nothing when a placeholder, token or section marker is left or when a target exists.
--check writes nothing: it prints same/differs/missing per file and exits 0 only when all are the same.
"""
import argparse
import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
HARNESS = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "tools"))
import render  # noqa: E402  (tools/render.py)
from render import ContractError  # noqa: E402

TOOLS = {
    "read-only": ["read", "find", "grep", "glob"],
    "read-shell": ["read", "find", "grep", "glob", "bash"],
    "edit-docs": ["read", "edit", "write", "grep", "find", "glob"],
    "edit": ["read", "edit", "write", "bash", "grep", "find", "glob"],
}
TOOL_EXTRAS = {"ast-edit": "ast_edit", "eval": "eval", "debug": "debug", "web-search": "web_search",
               "image-generation": "generate_image"}
MODELS = {"light": "@light", "worker": "@worker", "heavy": "@heavy", "heavy-high": "@heavy_high",
          "review": "@review", "security": "@security", "escalation": "@slow"}
EFFORTS = {"low", "medium", "high"}
# omp-only frontmatter for one role (role file path relative to core/roles).
ROLE_EXTRAS = {"engine/explorer.md": ["read-summarize: false"]}
JUDGED_SUFFIX = " Needs the Jev judge role to be credentialed (ttsr.judge auto)."
SCOPES = {"text": "text", "tool-call": "tool", "file-path": None}
BASE_SKILLS = ["game-workflow", "evidence-gate", "playtest-bug", "game-dream"]
ROLE_SKILLS = {
    "engine/worker.md": ["game-workflow", "playtest-bug"],
    "engine/qa.md": ["game-workflow", "playtest-bug"],
    "engine/reviewer.md": ["game-workflow", "evidence-gate", "playtest-bug"],
    "heavy-worker.md": ["game-workflow", "evidence-gate", "playtest-bug"],
    "blender-modeler.md": ["blender-modeler-ref", "meshy-handoff"],
}
ART_SKILLS = ["meshy-handoff", "blender-modeler-ref"]
NO_EXTERNAL_SKILLS = "이 엔진의 공식 스킬은 키트가 아직 조사하지 않았다 `미확인`. 설치하는 외부 스킬이 없다."
LEFT = re.compile(r"\{\{(?:[A-Z0-9_]+|(?:skill|rule):[a-z0-9-]+)\}\}")


def token_form(kind: str, name: str) -> str:
    return f"{kind}://{name}"


def omp_role(text: str, rel: str, unreal=False) -> str:
    """core/roles header -> omp agent frontmatter (name, description, tools, model, thinking-level, extras)."""
    h, body = render.split_header(text, rel)
    for key in ("role", "description", "tool-class", "model-class", "effort-class"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["tool-class"] not in TOOLS or h["model-class"] not in MODELS or h["effort-class"] not in EFFORTS:
        raise ContractError(f"{rel}: unknown tool-class, model-class or effort-class")
    out = ["---", f"name: {h['role']}", f"description: {h['description']}"]
    tools = TOOLS[h["tool-class"]]
    extras = render.parse_list(h.get("tool-extras", ""))
    if tools is not None:
        unknown = [e for e in extras if e not in TOOL_EXTRAS]
        if unknown:
            raise ContractError(f"{rel}: unknown tool-extras {unknown}")
        out.append("tools: " + ", ".join(tools + [TOOL_EXTRAS[e] for e in extras]))
    out += [f'model: "{MODELS[h["model-class"]]}"', f"thinking-level: {h['effort-class']}"]
    out += ROLE_EXTRAS.get(rel, [])
    servers = ["unreal-mcp"] if unreal and rel in {"engine/explorer.md", "engine/qa.md"} else []
    allowed_skills = [*ROLE_SKILLS.get(rel, []), *render.parse_list(h.get("preload-skills", ""))]
    out += ["memory: false", f"mcp: [{', '.join(servers)}]", f"skills: [{', '.join(allowed_skills)}]"]
    if "output-schema" in h:
        out += ["structured: true", "output:" + h["output-schema"]]
    if "preload-skills" in h:
        out.append(f"autoloadSkills: [{', '.join(render.parse_list(h['preload-skills']))}]")
    return "\n".join(out) + "\n---\n" + body


def omp_rule(text: str, rel: str) -> str:
    """core/rules/conditional header -> omp TTSR rule frontmatter."""
    h, body = render.split_header(text, rel)
    for key in ("description", "kind", "applies-to", "match-on", "trigger", "match"):
        if key not in h:
            raise ContractError(f"{rel}: header has no {key}")
    if h["kind"] not in ("judged", "pattern") or h["applies-to"] not in ("all", "lead") or h["match-on"] not in SCOPES:
        raise ContractError(f"{rel}: unknown kind, applies-to or match-on")
    desc = h["description"] + (JUDGED_SUFFIX if h["kind"] == "judged" else "")
    out = ["---", f"description: {desc}", f"condition: {h['match']}"]
    if "question" in h:
        out.append(f"question: {h['question']}")
    if SCOPES[h["match-on"]]:
        out.append(f"scope: {SCOPES[h['match-on']]}")
    if h["applies-to"] == "lead":
        out.append("agents: main")
    if "files" in h:
        out.append(f"globs: {h['files']}")
    return "\n".join(out) + "\n---\n" + body


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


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

    def finish(text: str, src: object) -> str:
        text = render.fill_values(render.fill_all(text, blocks), vals, off, src)
        return render.render_tokens(text, token_form)

    files: dict[str, str] = {}
    roles = KIT / "core/roles"
    role_files = [f"engine/{r}.md" for r in ("explorer", "worker", "qa", "reviewer")]
    role_files += ["heavy-worker.md", "writer.md"] + (["blender-modeler.md"] if art else [])
    for rel in role_files:
        text = omp_role(finish(read(roles / rel), roles / rel), rel, unreal=engine == "unreal")
        name = re.search(r"^name: (.+)$", text, re.M).group(1).strip()
        files[f".omp/agents/{name}.md"] = text
    files[".omp/RULES.md"] = finish(read(KIT / "core/rules/shared.md"), "core/rules/shared.md")
    for p in sorted((KIT / "core/rules/conditional").glob("*.md")):
        files[f".omp/rules/{p.name}"] = finish(omp_rule(read(p), p.name), p)
    for p in sorted((eb / "rules").glob("*.md")):
        files[f".omp/rules/{p.name}"] = finish(read(p), p)
    for s in BASE_SKILLS + (ART_SKILLS if art else []):
        for p in sorted((KIT / "core/skills" / s).iterdir()):
            if p.is_file() and p.suffix in (".md", ".py"):
                files[f".omp/skills/{s}/{p.name}"] = finish(read(p), p)
    files[".omp/extensions/destructive-guard.ts"] = finish(read(HARNESS / "extensions/destructive-guard.ts"), "guard")
    files[".omp/extension-tests/destructive-guard.test.ts"] = finish(
        read(HARNESS / "extensions/destructive-guard.test.ts"), "guard test")
    t = KIT / "templates/project"
    files["CLAUDE.md"] = finish(read(t / "CLAUDE.md.tmpl"), "CLAUDE.md.tmpl")
    files["AGENTS.md"] = finish(read(t / "AGENTS.md.tmpl"), "AGENTS.md.tmpl")
    blocks.setdefault("ENGINE_EXTERNAL_SKILLS", NO_EXTERNAL_SKILLS)
    files[".hub/external-skills.md"] = finish(read(t / "external-skills.md.tmpl"), "external-skills.md.tmpl")
    files[".omp/AGENTS.md"] = finish(read(HARNESS / "templates/AGENTS.md.tmpl"), "AGENTS.md.tmpl")
    files[".omp/config.yml"] = finish(read(HARNESS / "templates/config.yml.tmpl"), "config.yml.tmpl")
    files[".omp/mcp.json"] = finish(read(HARNESS / "templates/mcp.json.tmpl"), "mcp.json.tmpl")
    files[".omp/lsp.json"] = finish(read(HARNESS / "templates/lsp.json.tmpl"), "lsp.json.tmpl")
    root_mcp = finish(read(t / "root.mcp.json.tmpl"), "root.mcp.json.tmpl")
    files[".mcp.json"] = root_mcp if root_mcp.strip() else ""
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
            print(f"EXISTS {p.as_posix()}: compare with the kit file and merge by hand (harness/omp/setup.md)")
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
    print(f"omp project OK ({vals['ENGINE_ID']}, off: {a.off or 'none'})")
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
    snippet = read(HARNESS / "user/config.yml.snippet")
    if a.git_bash:
        snippet = snippet.replace("{{GIT_BASH}}", a.git_bash)
    else:
        snippet = re.sub(r"^shellPath: \{\{GIT_BASH\}\}\n", "", snippet, flags=re.M)
    esc = omp_role(render.fill_all(read(KIT / "core/roles/escalation.md"), blocks), "escalation.md")
    files = {".omp/agent/AGENTS.md": body, ".omp/agent/config.yml": snippet, ".omp/agent/agents/escalation.md": esc}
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
    p = sub.add_parser("project", help="render the omp project files")
    p.add_argument("--project", required=True, help="the game repository root")
    p.add_argument("--values", help="values JSON (default: <project>/.hub/values.json)")
    p.add_argument("--off", default="", help=f"optional sections to drop: {', '.join(render.SECTIONS)}")
    p.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    u = sub.add_parser("user", help="render the omp user layer (~/.omp/agent)")
    u.add_argument("--home", help="home folder (default: the user's home)")
    u.add_argument("--values", required=True, help="the project's .hub/values.json (for DOC_LANGUAGE)")
    u.add_argument("--git-bash", default="", help="bash.exe for omp's shellPath (empty: omit the line)")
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
