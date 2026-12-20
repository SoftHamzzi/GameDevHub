#!/usr/bin/env python3
"""Validate Unreal Python against its generated stub and run in a disposable project copy."""
import argparse
import ast
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

# The source checkout and the installed engine tools share the same deletion policy.
if not Path(__file__).with_name('temp_delete.py').is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools'))
from temp_delete import RefusedDelete, delete_tree

COPY_DIRS = ('Config', 'Content', 'Binaries', 'Plugins', 'Scripts', 'Source')
EXCLUDED = {'saved', 'intermediate', 'deriveddatacache', '__pycache__', '.git', '.hub'}
FATAL = ('Assertion failed:', 'Fatal error:', 'DIALOG_SUPPRESSED')


def bound_names(nodes):
    for node in nodes:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.name, node
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    yield target.id, node
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                yield alias.asname or alias.name.split('.')[0], node


def preflight(stub, scripts):
    root = ast.parse(stub.read_bytes(), filename=str(stub))
    names = dict(bound_names(root.body))

    def has_member(cls, member, seen):
        if cls in seen or not isinstance(names.get(cls), ast.ClassDef):
            return False
        seen.add(cls)
        definition = names[cls]
        return (member in dict(bound_names(definition.body))
                or any(has_member(base.id, member, seen) for base in definition.bases if isinstance(base, ast.Name)))

    errors = []
    for script in scripts:
        tree = ast.parse(script.read_bytes(), filename=str(script))
        modules, aliases = {'unreal'}, {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.asname or alias.name for alias in node.names if alias.name == 'unreal')
            elif isinstance(node, ast.ImportFrom) and node.module == 'unreal' and node.level == 0:
                for alias in node.names:
                    aliases[alias.asname or alias.name] = alias.name
                    if alias.name not in names:
                        errors.append((script, node.lineno, 'unreal.' + alias.name))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Attribute):
                continue
            value, member = node.value, node.attr
            if isinstance(value, ast.Name) and value.id in modules and member not in names:
                errors.append((script, node.lineno, 'unreal.' + member))
                continue
            cls = None
            if isinstance(value, ast.Name):
                cls = aliases.get(value.id)
            elif (isinstance(value, ast.Attribute) and isinstance(value.value, ast.Name)
                  and value.value.id in modules):
                cls = value.attr
            if isinstance(names.get(cls), ast.ClassDef) and not has_member(cls, member, set()):
                errors.append((script, node.lineno, f'unreal.{cls}.{member}'))
    return sorted(set(errors))


def project_file(value):
    if not value:
        raise ValueError('pass --project or set UE_PROJECT to a .uproject file')
    project = Path(value).expanduser().resolve(strict=True)
    if project.is_dir():
        options = sorted(project.glob('*.uproject'))
        if len(options) != 1:
            raise ValueError('project directory must contain exactly one .uproject')
        project = options[0]
    if project.suffix.lower() != '.uproject' or not project.is_file():
        raise ValueError('project must be a .uproject file or its directory')
    return project


def inside(root, value):
    path = root / value
    if not path.resolve().is_relative_to(root) or path.resolve() != path or path.is_symlink():
        raise ValueError(f'path must be inside the workspace without links: {value}')
    return path


def reject_link(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        raise ValueError(f'isolated copy does not follow links or junctions: {path}')
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError(f'isolated copy supports regular files and directories only: {path}')


def stage_tree(origin, destination):
    def skip(folder, names):
        ignored = []
        for name in names:
            if name.casefold() in EXCLUDED:
                ignored.append(name)
            else:
                reject_link(Path(folder) / name)
        return ignored

    reject_link(origin)
    if origin.is_dir():
        shutil.copytree(origin, destination, dirs_exist_ok=True, ignore=skip)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, destination)


def editor_executable(value):
    if value:
        editor = Path(value).expanduser().resolve(strict=True)
        if not editor.is_file():
            raise ValueError('--editor must be an executable file')
        return editor
    root = os.environ.get('UE_ROOT')
    if root:
        platform, name = {'win32': ('Win64', 'UnrealEditor-Cmd.exe'), 'darwin': ('Mac', 'UnrealEditor'),
                          'linux': ('Linux', 'UnrealEditor')}.get(sys.platform, ('', ''))
        for base in (Path(root) / 'Engine', Path(root)):
            candidate = base / 'Binaries' / platform / name
            if name and candidate.is_file():
                return candidate.resolve()
    raise ValueError('pass --editor or set UE_EDITOR or UE_ROOT')


def launch(argv, cwd, env, stdout, timeout):
    options = dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else dict(start_new_session=True)
    with stdout.open('wb') as stream:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=stream,
                                stderr=subprocess.STDOUT, **options)
        try:
            return proc.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            if os.name == 'nt':
                system_root = Path(os.environ.get('SystemRoot', 'C:/Windows'))
                subprocess.run([str(system_root / 'System32/taskkill.exe'), '/PID', str(proc.pid), '/T', '/F'],
                               stdout=stream, stderr=subprocess.STDOUT, timeout=5, check=False)
            else:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
            if isinstance(exc, KeyboardInterrupt):
                raise
            return None


def verdict(log, stdout, marker, exit_code):
    if exit_code is None:
        return 'TIMEOUT'
    if exit_code:
        return f'editor exited {exit_code}'
    success = re.compile(r'^(?:\[[^\]\r\n]+\])*\s*LogPython: (?:Display: )?' + re.escape(marker) + r'\s*$')
    marked = False
    for path in (log, stdout):
        if path.is_file():
            with path.open(encoding='utf-8-sig', errors='replace') as lines:
                for line in lines:
                    if fatal := next((s for s in FATAL if s in line), None):
                        return fatal
                    if path == log and success.match(line):
                        marked = True
    return None if marked else 'success marker missing from fresh editor log'


def run(project, workspace, script, inputs, executable, marker, timeout, output, keep):
    scratch = Path(tempfile.mkdtemp(prefix='gamedevhub-generator-')).resolve()
    try:
        copy = scratch / 'workspace'
        stage_tree(project, copy / project.relative_to(workspace))
        for relative in COPY_DIRS:
            source = project.parent / relative
            if source.exists() or source.is_symlink():
                stage_tree(source, copy / source.relative_to(workspace))
        for path in [script, *inputs]:
            target = copy / path.relative_to(workspace)
            if not target.exists():
                stage_tree(path, target)
        run_dir = Path(tempfile.mkdtemp(prefix='generator-', dir=output))
        log, stdout = run_dir / 'editor.log', run_dir / 'stdout.log'
        clone_project = copy / project.relative_to(workspace)
        clone_script = copy / script.relative_to(workspace)
        user_dir = scratch / 'user'
        user_dir.mkdir()
        child_env = {k: v for k, v in os.environ.items() if k.upper() not in {'PYTHONPATH', 'PYTHONHOME'}}
        child_env.update(TEMP=str(user_dir), TMP=str(user_dir), TMPDIR=str(user_dir))
        argv = [str(executable), str(clone_project), f'-ExecutePythonScript={clone_script}',
                '-AgentMode', '-AgentModeTextStdOut', '-unattended', '-nosplash', '-nop4', '-NullRHI',
                '-FORCELOGFLUSH', f'-UserDir={user_dir}', f'-abslog={log}']
        exit_code = launch(argv, clone_project.parent, child_env, stdout, timeout)
        failed = verdict(log, stdout, marker, exit_code)
        print(f'{"FAIL: " + failed if failed else "PASS"}: {run_dir}')
        return 4 if exit_code is None else int(failed is not None)
    finally:
        if keep:
            print(f'Isolated copy: {scratch}')
        else:
            delete_tree(scratch)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('check', 'run'))
    parser.add_argument('script', type=Path, help='workspace-relative generator script')
    parser.add_argument('--project', help='UE_PROJECT fallback')
    parser.add_argument('--workspace', type=Path, help='workspace root (default: .uproject directory)')
    parser.add_argument('--editor', help='UE_EDITOR or UE_ROOT fallback')
    parser.add_argument('--stub', type=Path, help='override the generated unreal.py location')
    parser.add_argument('--config', type=Path, help='JSON defaults: project, workspace, editor, stub, inputs, timeout, marker, output')
    parser.add_argument('--input', action='append', default=[], help='workspace-relative auxiliary script or data path to copy')
    parser.add_argument('--marker', help='exact success log line (default: GENERATOR_OK)')
    parser.add_argument('--timeout', type=float, help='editor timeout in seconds (default: 120)')
    parser.add_argument('--output', type=Path, help='existing log parent outside the workspace (default: OS temp)')
    parser.add_argument('--keep-copy', action='store_true', help='retain the isolated working copy for review')
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig')) if args.config else {}
        if not isinstance(config, dict) or set(config) - {'project', 'workspace', 'editor', 'stub', 'inputs', 'timeout', 'marker', 'output'}:
            raise ValueError('invalid generator configuration keys')
        project = project_file(args.project or config.get('project') or os.environ.get('UE_PROJECT'))
        workspace = Path(args.workspace or config.get('workspace') or project.parent).resolve(strict=True)
        if not workspace.is_dir() or not project.is_relative_to(workspace):
            raise ValueError('the project must be inside the workspace')
        script = inside(workspace, args.script)
        if script.suffix.lower() != '.py' or not script.is_file():
            raise ValueError('generator script must be a Python file')
        configured_inputs = config.get('inputs', [])
        if not isinstance(configured_inputs, list) or not all(isinstance(item, str) for item in configured_inputs):
            raise ValueError('inputs must be a list of workspace-relative paths')
        inputs = [inside(workspace, value) for value in (*configured_inputs, *args.input)]
        stub = Path(args.stub or config.get('stub') or project.parent / 'Intermediate/PythonStub/unreal.py')
        if not stub.is_file():
            raise ValueError(f'unreal.py stub missing: {stub}; enable developer mode in the Unreal Python plugin')
        source_files = [script, *(p for path in inputs for p in (list(path.rglob('*.py')) if path.is_dir() else [path])
                                  if p.suffix == '.py')]
        errors = preflight(stub, dict.fromkeys(source_files))
        for file, line, symbol in errors:
            print(f'{file}:{line}: unknown stub symbol {symbol}', file=sys.stderr)
        if errors:
            return 1
        if args.mode == 'check':
            print(f'PASS: statically checked Unreal Python references in {len(set(source_files))} file(s)')
            return 0
        timeout = args.timeout if args.timeout is not None else config.get('timeout', 120)
        if not isinstance(timeout, (float, int)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('timeout must be positive and finite')
        marker = args.marker or config.get('marker', 'GENERATOR_OK')
        if not isinstance(marker, str) or not marker.strip() or '\n' in marker or '\r' in marker:
            raise ValueError('marker must be one nonempty line')
        output = Path(args.output or config.get('output') or tempfile.gettempdir()).resolve(strict=True)
        if not output.is_dir() or output.is_relative_to(workspace):
            raise ValueError('log parent must be an existing directory outside the workspace')
        editor = editor_executable(args.editor or config.get('editor') or os.environ.get('UE_EDITOR'))
        return run(project, workspace, script, inputs, editor, marker, timeout, output, args.keep_copy)
    except (OSError, ValueError, TypeError, SyntaxError, RefusedDelete, subprocess.SubprocessError) as exc:
        print(f'run_ue_generator: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
