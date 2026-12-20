#!/usr/bin/env python3
"""Install a GameDevHub project layer into an existing engine project."""
import argparse
from datetime import date
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools"))
import render

ENGINES = ("unreal", "unity", "godot")
HARNESSES = ("omp", "claude-code", "codex", "mixdog")
ASSET_URL = "https://github.com/SoftHamzzi/GameAssetHub.git"
VALUES_PATH = ".hub/values.json"
ASSET_NAME = "game-asset-hub"
LEFTOVER = re.compile(rb"\{\{(?:[A-Z][A-Z0-9_]*|(?:skill|rule):[a-z0-9-]+)\}\}")
SHARED_TOOLS = ("bug_index.py", "status_check.py", "frames_to_gif.py", "refactor_move_check.py",
                "arch_gate.py", "doc_rows.py", "delete_audit.py", "temp_delete.py")


def detect_engine(project, engine=None, preferred=None):
    candidates = []
    nested = [p for p in project.iterdir() if p.is_dir() and not p.name.startswith('.')
              and p.resolve() == p and not p.is_symlink()]
    for folder in [project, *sorted(nested)]:
        candidates.extend(("unreal", p) for p in sorted(folder.glob("*.uproject")) if p.is_file())
        for kind, marker in (("unity", "ProjectSettings/ProjectVersion.txt"), ("godot", "project.godot")):
            if (folder / marker).is_file():
                candidates.append((kind, folder / marker))
    if preferred:
        path = (project / preferred).resolve()
        candidates = [(kind, p) for kind, p in candidates if p.resolve() == path]
    candidates = [(kind, p) for kind, p in candidates if engine is None or kind == engine]
    if len(candidates) != 1:
        detail = ", ".join(p.relative_to(project).as_posix() for _, p in candidates) or "none"
        raise ValueError(f"Expected one engine project, found {detail}. Choose --engine or set ENGINE_PROJECT_FILE in --values.")
    return candidates[0]


def find_blender():
    path = os.environ.get("BLENDER_EXE") or shutil.which("blender")
    if path and Path(path).is_file():
        return Path(path).resolve().as_posix()
    if sys.platform == "win32" and (programs := os.environ.get("ProgramFiles")):
        installs = (Path(programs) / "Blender Foundation").glob("Blender */blender.exe")
        detected = max(installs, key=lambda p: tuple(int(v) for v in re.findall(r"\d+", p.parent.name)), default=None)
        if detected:
            return detected.as_posix()
    return None


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def values_for(project, engine, marker, overrides, blender):
    defaults = read_object(ROOT / f"examples/kit-values/{engine}.json")
    engine_root = marker.parent.parent if engine == "unity" else marker.parent
    project_dir = engine_root.relative_to(project).as_posix()
    name = marker.stem if engine == "unreal" else engine_root.name
    if engine == "godot":
        config = marker.read_text(encoding="utf-8-sig")
        if match := re.search(r'^config/name\s*=\s*"([^"]+)"\s*$', config, re.M):
            name = match[1]
    elif engine == "unity":
        settings = engine_root / "ProjectSettings/ProjectSettings.asset"
        if settings.is_file() and (match := re.search(r"^[ \t]*productName:[ \t]*(.+?)\s*$",
                                                      settings.read_text(encoding="utf-8-sig"), re.M)):
            name = match[1].strip("'\"") or name
    identifier = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if not identifier or identifier[0].isdigit():
        identifier = "Game_" + identifier
    defaults.update(PROJECT_ROOT=project.as_posix(), ENGINE_PROJECT_FILE=marker.relative_to(project).as_posix(),
                    GAME_TITLE=name, TODAY=date.today().isoformat(), BLENDER_EXE=blender or "blender",
                    DOC_LANGUAGE="English", AGENT_AUDIO_ENABLED="false", ENGINE_VERSION="not detected")
    if engine == "unreal":
        descriptor = read_object(marker)
        association = descriptor.get("EngineAssociation")
        if association:
            defaults["ENGINE_VERSION"] = str(association)
        module = next((str(m["Name"]) for m in descriptor.get("Modules", [])
                       if m.get("Type") == "Runtime" and m.get("Name")), identifier)
        target = next((p.name.removesuffix(".Target.cs") for p in sorted((engine_root / "Source").glob("*Editor.Target.cs"))),
                      f"{module}Editor")
        defaults.update(UE_PROJECT_DIR=project_dir, UE_GAME_MODULE=module, EDITOR_TARGET=target,
                        UE_ROOT=os.environ.get("UE_ROOT", "UE_ROOT"))
    elif engine == "unity":
        if match := re.search(r"^m_EditorVersion:\s*(\S+)", marker.read_text(encoding="utf-8-sig"), re.M):
            defaults["ENGINE_VERSION"] = match[1]
        defaults.update(UNITY_PROJECT_DIR=project_dir, GAME_NAMESPACE=identifier,
                        SOURCE_GLOB="{{UNITY_PROJECT_DIR}}/Assets/**/*.cs", GAME_TEXT_GLOBS='"{{UNITY_PROJECT_DIR}}/Assets/**/*.cs"',
                        BUG_INDEX_CMD='python "{{TOOLS_DIR}}/bug_index.py" --src "{{UNITY_PROJECT_DIR}}/Assets" --ext .cs --comment //')
    else:
        if match := re.search(r'config/features\s*=\s*PackedStringArray\("([\d.]+)"', marker.read_text(encoding="utf-8-sig")):
            defaults["ENGINE_VERSION"] = match[1]
        defaults.update(GODOT_PROJECT_DIR=project_dir, GODOT_EXE=shutil.which("godot") or os.environ.get("GODOT_EXE", "godot"))
    defaults.update(overrides)
    if defaults["ENGINE_ID"] != engine or (project / defaults["ENGINE_PROJECT_FILE"]).resolve() != marker.resolve():
        raise ValueError("ENGINE_ID and ENGINE_PROJECT_FILE must describe the detected engine project")
    defaults.update(PROJECT_ROOT=project.as_posix(), ENGINE_PROJECT_FILE=marker.relative_to(project).as_posix())
    defaults[{"unreal": "UE_PROJECT_DIR", "unity": "UNITY_PROJECT_DIR", "godot": "GODOT_PROJECT_DIR"}[engine]] = project_dir
    return defaults, engine_root


def under(project, value):
    path = project / value
    rel = Path(value)
    if rel.is_absolute() or rel.anchor or '..' in rel.parts or not rel.parts or '.git' in (p.casefold() for p in rel.parts):
        raise ValueError(f"Expected a project-relative directory or file: {value}")
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"Install paths must not traverse links: {path}")
    return path


def load_adapter(harness):
    source = ROOT / "harness" / harness / "install.py"
    spec = importlib.util.spec_from_file_location("hub_adapter", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rendered_files(harness, vals, off, project, engine_root, tools):
    adapter = load_adapter(harness)
    harness_files = adapter.project_files(vals, off, project) if harness == "mixdog" else adapter.project_files(vals, off)
    files = {path: text.encode("utf-8") for path, text in harness_files.items() if text}
    engine = vals["ENGINE_ID"]
    templates = ROOT / "templates/project"
    blocks = render.load([ROOT / "engines" / engine / "adapter.md", ROOT / "harness" / harness / "blocks.md"])
    ignore_values = vals | {key: "" for key in ("UE_PROJECT_DIR", "UNITY_PROJECT_DIR", "GODOT_PROJECT_DIR")
                           if vals.get(key) == "."}

    def fill(text, source, values=vals):
        return render.fill_values(render.fill_all(text, blocks), values, off, source)
    for path in sorted((templates / "DOCS").rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(templates).as_posix().removesuffix(".tmpl")
        if harness == "omp" and rel == "DOCS/HANDOVER.md":
            continue
        if (rel.startswith("DOCS/art/") and "art" in off) or (rel.startswith("DOCS/audio/") and "audio" in off):
            continue
        text = render.fill_values(path.read_text(encoding="utf-8"), vals, off, path)
        files[rel] = render.render_tokens(text, adapter.token_form).encode("utf-8")
    if "art" not in off:
        style = templates / "art/style_tokens.py.tmpl"
        files[vals["STYLE_TOKENS_PATH"]] = render.fill_values(style.read_text(encoding="utf-8"), vals, off, style).encode("utf-8")
        blender_tools = under(project, vals["BLENDER_TOOLS_DIR"])
        for path in sorted((ROOT / "tools/blender").glob("*.py")):
            files[(blender_tools / path.name).relative_to(project).as_posix()] = path.read_bytes()
    if "lfs" not in off:
        attributes = templates / "gitattributes.lfs.tmpl"
        files[".gitattributes"] = merged_lines(project / ".gitattributes",
                                               fill(attributes.read_text(encoding="utf-8"), attributes, ignore_values))
    ignore_source = templates / "gitignore.append"
    ignore = fill(ignore_source.read_text(encoding="utf-8"), ignore_source, ignore_values)
    ignore += "\n# Local GameDevHub data\n/.hub/vendor/\n/.hub/values.json\n/.hub/project-map.json\n/.hub/codex/\n/.hub/mixdog/game-asset-hub.json\n"
    ignore += f"/{tools.relative_to(project).as_posix()}/GameAssetHub/hub_config.json\n/.assethub/\n"
    files[".gitignore"] = merged_lines(project / ".gitignore", ignore)
    for name in SHARED_TOOLS:
        files[(tools / name).relative_to(project).as_posix()] = (ROOT / "tools" / name).read_bytes()
    for path in sorted((ROOT / "engines" / engine / "tools").iterdir()):
        if not path.is_file() or path.name.startswith("test_"):
            continue
        target = engine_root / "Assets/Editor" if path.suffix == ".cs" else tools
        if engine == "godot":
            target /= "godot"
        payload = path.read_bytes()
        if LEFTOVER.search(payload):
            payload = fill(path.read_text(encoding="utf-8"), path).encode("utf-8")
        files[(target / path.name).relative_to(project).as_posix()] = payload
    return files, adapter.token_form


def merged_lines(path, additions):
    old = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    present = set(old.splitlines())
    new = [line for line in additions.splitlines() if line and line not in present]
    return (old.rstrip("\n") + ("\n\n" if old and new else "") + "\n".join(new) + "\n").encode("utf-8") if new else (path.read_bytes() if path.is_file() else b"")


def git_run(git, *args, capture=False):
    return subprocess.run([git, *map(str, args)], check=True, capture_output=capture, text=True).stdout


def install_asset_hub(git, checkout):
    if not checkout.exists():
        checkout.parent.mkdir(parents=True, exist_ok=True)
        git_run(git, "clone", "--", ASSET_URL, checkout)
    else:
        top = git_run(git, "-C", checkout, "rev-parse", "--show-toplevel", capture=True)
        origin = git_run(git, "-C", checkout, "config", "--get", "remote.origin.url", capture=True)
        if Path(top.strip()).resolve() != checkout or origin.strip().removesuffix(".git").rstrip("/").casefold() != ASSET_URL.removesuffix(".git").casefold():
            raise ValueError(f"Not a GameAssetHub checkout: {checkout}")
        git_run(git, "-C", checkout, "pull", "--ff-only")
    if not (checkout / "mcp_server.py").is_file():
        raise ValueError("GameAssetHub checkout does not yet provide mcp_server.py")


def json_data(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def asset_files(files, project, engine, engine_root, tools, vals, harness, checkout, force):
    config = tools / "GameAssetHub/hub_config.json"
    art = under(project, vals["SOURCE_ART_DIR"])
    audio = under(project, vals["SOURCE_AUDIO_DIR"])
    content = engine_root / {"unreal": "Content", "unity": "Assets", "godot": "assets"}[engine]
    directories = [art, audio, under(project, content.relative_to(project))]
    for i, path in enumerate(directories):
        if any(path.is_relative_to(other) or other.is_relative_to(path) for other in directories[:i]):
            raise ValueError("GameAssetHub source and content roots must not overlap")
    def relative(path):
        return Path(os.path.relpath(path, config.parent)).as_posix()

    data = {"title": vals["GAME_TITLE"], "state_dir": relative(project / ".assethub"),
            "roots": dict(zip(("SourceArt", "SourceAudio", "EngineContent"), map(relative, directories)))}
    if engine == "unreal":
        data["content"] = relative(content)
    files[config.relative_to(project).as_posix()] = json_data(data)
    server = {"command": "python", "args": [(checkout / "mcp_server.py").as_posix(), "--config", config.as_posix()]}
    merged = set()
    if harness in {"omp", "claude-code"}:
        path = ".omp/mcp.json" if harness == "omp" else ".mcp.json"
        destination = under(project, path)
        current = read_object(destination) if destination.exists() else {}
        generated = json.loads(files.get(path, b"{}"))
        servers = current.setdefault("mcpServers", {})
        if not isinstance(servers, dict):
            raise ValueError(f"Expected mcpServers object in {path}")
        for name, specification in generated.get("mcpServers", {}).items():
            servers.setdefault(name, specification)
        if ASSET_NAME in servers and servers[ASSET_NAME] != server and not force:
            raise ValueError(f"{path} already has a different {ASSET_NAME} entry; use --force to replace it")
        servers[ASSET_NAME] = server
        files[path] = json_data(current)
        merged.add(path)
    elif harness == "codex":
        path = ".hub/codex/lead-mcp.toml"
        files[path] += (f'\n[mcp_servers.{ASSET_NAME}]\ncommand = "python"\nargs = '
                        + json.dumps(server["args"], ensure_ascii=False) + "\n").encode("utf-8")
    else:
        path = ".hub/mixdog/game-asset-hub.json"
        files[path] = json_data({"name": ASSET_NAME, "server": {"type": "stdio", **server}})
    return path, merged, directories, config


def install(args):
    project = Path(args.project).expanduser().resolve(strict=True)
    if not project.is_dir() or project.is_relative_to(ROOT) or ROOT.is_relative_to(project):
        raise ValueError("Target must be a separate existing project directory")
    git = shutil.which("git")
    if not git:
        raise ValueError("Git was not found on PATH")
    local_values = under(project, VALUES_PATH)
    overrides = read_object(Path(args.values)) if args.values else read_object(local_values) if local_values.is_file() else {}
    if args.engine and "ENGINE_ID" in overrides and args.engine != overrides["ENGINE_ID"]:
        raise ValueError("--engine conflicts with ENGINE_ID in values")
    engine, marker = detect_engine(project, args.engine or overrides.get("ENGINE_ID"), overrides.get("ENGINE_PROJECT_FILE"))
    blender = find_blender()
    raw, engine_root = values_for(project, engine, marker, overrides, blender)
    vals = render.resolve_values(raw)
    tools = under(project, vals["TOOLS_DIR"])
    off = set(args.off.split(",")) - {""}
    files, token_form = rendered_files(args.harness, vals, off, project, engine_root, tools)
    files[VALUES_PATH] = json_data({key: render.render_tokens(value, token_form) for key, value in vals.items()})
    merged = {".gitignore", ".gitattributes"}
    asset_path, directories, config = None, [], None
    checkout = (Path(args.asset_hub_dir).expanduser() if args.asset_hub_dir else project / ".hub/vendor/GameAssetHub").resolve()
    if args.install_asset_hub:
        asset_path, registered, directories, config = asset_files(files, project, engine, engine_root, tools,
                                                                  vals, args.harness, checkout, args.force)
        merged.update(registered)
    if args.install_project_map:
        folder = ROOT / "tools/project_map"
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.name == "test_project_map.py":
                continue
            files[(tools / "ProjectMap" / path.relative_to(folder)).relative_to(project).as_posix()] = path.read_bytes()
        settings = {"directory": (tools / "ProjectMap").relative_to(project).as_posix(), "title": vals["GAME_TITLE"]}
        if config is not None:
            settings.update(asset_server=(checkout / "server.py").as_posix(), asset_config=config.relative_to(project).as_posix())
        files[".hub/project-map.json"] = json_data(settings)
        files[".hub/project-map-dir"] = (settings["directory"] + "\n").encode("utf-8")
    paths = {name: under(project, name) for name in files}
    unresolved = [name for name, data in files.items() if LEFTOVER.search(data)]
    if unresolved:
        raise ValueError("Unresolved templates: " + ", ".join(unresolved))
    conflicts = [name for name, path in paths.items() if path.exists() and (
        not path.is_file() or (name not in merged and path.read_bytes() != files[name]))]
    if any(not paths[name].is_file() for name in conflicts) or (conflicts and not args.force and not args.verify):
        raise ValueError("Existing files would change; merge by hand or use --force: " + ", ".join(conflicts))
    if not args.verify:
        if args.install_asset_hub and not args.skip_asset_hub_clone:
            install_asset_hub(git, checkout)
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
        for name, path in paths.items():
            if path.is_file() and path.read_bytes() == files[name]:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[name])
    differs = [name for name, path in paths.items() if not path.is_file() or path.read_bytes() != files[name]]
    if differs:
        raise ValueError("verify failed: " + ", ".join(differs))
    print(f"verify OK: {len(files)} files ({engine}/{args.harness}); Git detected, Blender: {blender or 'not detected'}")
    if asset_path:
        mode = "registration" if args.harness in {"omp", "claude-code"} else "Lead-only setup snippet"
        print(f"GameAssetHub {mode}: {asset_path}" + (" (clone/update skipped)" if args.skip_asset_hub_clone else ""))
    if args.install_project_map:
        print(f"ProjectMap: python {json.dumps(str(tools / 'ProjectMap/server.py'))}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="existing game project directory (omit for interactive wizard)")
    parser.add_argument("--engine", choices=ENGINES, help="auto-detected if omitted")
    parser.add_argument("--harness", choices=HARNESSES)
    parser.add_argument("--values", help="JSON value overrides")
    parser.add_argument("--off", default="audio,lfs,multi-account", help="comma-separated template sections to omit")
    parser.add_argument("--install-asset-hub", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--asset-hub-dir", help="checkout location (default: .hub/vendor/GameAssetHub)")
    parser.add_argument("--skip-asset-hub-clone", action="store_true", help="configure without network or checkout validation")
    parser.add_argument("--install-project-map", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--force", action="store_true", help="replace conflicting generated files")
    parser.add_argument("--verify", action="store_true", help="compare planned files without writing or cloning")
    args = parser.parse_args(argv)
    try:
        if not args.project:
            if not sys.stdin.isatty():
                parser.error("--project is required without an interactive terminal")
            args.project = input("Engine project directory: ").strip() or "."
            if not args.harness:
                args.harness = input(f"Harness ({'/'.join(HARNESSES)}) [omp]: ").strip() or "omp"
        if args.harness not in HARNESSES:
            parser.error("choose --harness " + "/".join(HARNESSES))
        install(args)
    except (OSError, ValueError, render.ContractError, subprocess.SubprocessError, EOFError) as exc:
        print(f"GameDevHub setup: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
