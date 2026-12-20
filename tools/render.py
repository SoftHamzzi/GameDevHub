#!/usr/bin/env python3
"""Render GameDevHub templates (Python 3.11+, stdlib only). Shared by BOOTSTRAP.md and every harness adapter.

Block format (the only one kit-wide, engines/README.md section 3): the content of block NAME is every
line between a line `<!-- NAME:BEGIN -->` and a line `<!-- NAME:END -->` (each marker alone on its
line, surrounding whitespace allowed). Leading and trailing blank lines of the content are dropped;
everything else, code fences included, is copied verbatim. Text outside markers is ignored.

  render.py fill --blocks FILE [--blocks FILE ...] --in TEMPLATE --out FILE [--force | --append]
      replaces every {{NAME}} in TEMPLATE whose NAME has a block in the given files (repeated until
      no block placeholder is left, so a block may hold another block slot).
      --append adds the result to the end of FILE (for .gitignore / .gitattributes), skipping pattern lines FILE
      already has (and comment lines that only introduced them); nothing is written when every line is present.
  render.py values --values VALUES.json [--off art,audio,lfs,multi-account] PATH [PATH ...]
      in place, for every text file under each PATH: deletes the optional sections named in --off,
      deletes all optional-section marker lines, replaces every {{NAME}} that VALUES.json defines.
      A value may itself contain other {{NAME}} placeholders; they are resolved from the same file first.
      Derived value: UNITY_PROJECT_PATH = PROJECT_ROOT joined with UNITY_PROJECT_DIR (no trailing "/." at the
      repo root), unless the file sets it.
  render.py get --values VALUES.json NAME
      prints the resolved value of NAME (BOOTSTRAP.md run blocks read paths and commands this way).

Library for harness adapters (harness/README.md): read_blocks, load, substitute, fill_all, require,
strip_sections, resolve_values, fill_values, split_header, parse_list, render_tokens.

Exit 0 on success, 1 on a contract error (missing, empty or unclosed block, refusing to overwrite,
unknown or unresolvable value, or a used value that still holds an example marker such as `<user>`). `fill` lists the placeholders left (filled later by `values`);
`values` lists every placeholder still left and then exits 1 if there is any.
"""
import argparse
import json
import re
import sys
from pathlib import Path

MARKER = re.compile(r"^\s*<!--\s*([A-Z0-9_]+):(BEGIN|END)\s*-->\s*$")
PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
TOKEN = re.compile(r"\{\{(skill|rule):([a-z0-9][a-z0-9-]*)\}\}")
SECTIONS = ("art", "audio", "lfs", "multi-account")
SECTION_MARK = re.compile(r"^\s*(?:<!--|#)\s*(>>>|<<<)\s*optional:([a-z-]+)\s*(?:-->)?\s*$")
# An example value still waiting for a real one, e.g. python or <omp only, ...>.
UNSET = re.compile(r"<[a-z][^<>\n]*>")
# Values a values file may leave out (PLACEHOLDERS.md marks them "기본값 있음").
DEFAULT_VALUES = {"COMMIT_STYLE": "Concise imperative subjects."}


class ContractError(Exception):
    pass


def read_blocks(path: Path) -> dict[str, str]:
    blocks: dict[str, str] = {}
    name, buf = None, []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = MARKER.match(line)
        if not m:
            if name is not None:
                buf.append(line)
            continue
        marker, kind = m.groups()
        if kind == "BEGIN":
            if name is not None:
                raise ContractError(f"{path}:{lineno}: BEGIN of {marker} inside unclosed block {name}")
            if marker in blocks:
                raise ContractError(f"{path}:{lineno}: duplicate block {marker}")
            name, buf = marker, []
        else:
            if marker != name:
                raise ContractError(f"{path}:{lineno}: END of {marker} without its BEGIN")
            while buf and not buf[0].strip():
                buf.pop(0)
            while buf and not buf[-1].strip():
                buf.pop()
            blocks[name] = "\n".join(buf)
            name = None
    if name is not None:
        raise ContractError(f"{path}: unclosed block {name}")
    return blocks


def load(paths: list[Path]) -> dict[str, str]:
    merged: dict[str, str] = {}
    for p in paths:
        for k, v in read_blocks(p).items():
            if k in merged:
                raise ContractError(f"block {k} defined in more than one --blocks file")
            merged[k] = v
    return merged


def substitute(text: str, blocks: dict[str, str]) -> str:
    out = []
    for line in text.splitlines():
        alone = re.fullmatch(r"(\s*)\{\{([A-Z0-9_]+)\}\}\s*", line)
        if alone and alone.group(2) in blocks:
            indent, content = alone.group(1), blocks[alone.group(2)]
            if content:
                out.extend(indent + c if c else c for c in content.splitlines())
            continue  # an intentionally empty block removes the slot line
        out.append(PLACEHOLDER.sub(lambda m: blocks.get(m.group(1), m.group(0)), line))
    return "\n".join(out) + "\n"


def fill_all(text: str, blocks: dict[str, str]) -> str:
    """substitute() until no placeholder with a block is left; text without one is returned unchanged."""
    for _ in range(5):
        if not any(n in blocks for n in PLACEHOLDER.findall(text)):
            return text
        text = substitute(text, blocks)
    raise ContractError("blocks: block slots nest more than 5 deep (a block refers to itself?)")


def require(blocks: dict[str, str], names: list[str], source: Path) -> None:
    for n in names:
        if n not in blocks:
            raise ContractError(f"{source}: missing block {n}")
        if not blocks[n].strip():
            raise ContractError(f"{source}: empty block {n} (write '- No engine-specific additions.')")


def split_header(text: str, source: object = "") -> tuple[dict[str, str], str]:
    """Split a `---` header block from the body. Values stay raw (quotes kept); an indented continuation
    line belongs to the key above it (for example `output-schema:`), joined with its newline."""
    if not text.startswith("---\n"):
        raise ContractError(f"{source}: no header block (file must start with '---')")
    end = text.find("\n---\n", 3)
    if end < 0:
        raise ContractError(f"{source}: header block not closed with '---'")
    fields: dict[str, str] = {}
    key = None
    for line in text[4:end].split("\n"):
        m = re.match(r"([a-z][a-z0-9-]*):(.*)$", line)
        if m and not line[0].isspace():
            key = m.group(1)
            if key in fields:
                raise ContractError(f"{source}: header key {key} twice")
            fields[key] = m.group(2).strip()
        elif key is not None:
            fields[key] += "\n" + line
        else:
            raise ContractError(f"{source}: header line before the first key: {line!r}")
    return fields, text[end + 5:]


def parse_list(raw: str) -> list[str]:
    """`[a, b]` or `a, b` -> ['a', 'b'] (header list values)."""
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return [x.strip() for x in raw.split(",") if x.strip()]


def render_tokens(text: str, form) -> str:
    """Replace {{skill:NAME}} / {{rule:NAME}} with form(kind, name) (each harness has its own reference form)."""
    return TOKEN.sub(lambda m: form(m.group(1), m.group(2)), text)


def write_all(jobs: list[tuple[Path, str]], out_root: Path, force: bool, append: bool = False) -> None:
    if not force and not append:
        existing = [str(p) for p, _ in jobs if p.exists()]
        if existing:
            raise ContractError("refusing to overwrite (use --force): " + ", ".join(existing))
    for p, text in jobs:
        p.parent.mkdir(parents=True, exist_ok=True)
        if append and p.exists():
            old = p.read_text(encoding="utf-8")
            text, dropped = drop_present_lines(text, old)
            if not text.strip():
                print(f"unchanged {p} (all {dropped} line(s) already present)")
                continue
            sep = "" if not old or old.endswith("\n") else "\n"
            p.write_text(old + sep + "\n" + text, encoding="utf-8", newline="\n")
            print(f"appended to {p}" + (f" ({dropped} line(s) already present, skipped)" if dropped else ""))
        else:
            p.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {p}")
    left = []
    for p, text in jobs:
        names = sorted(set(PLACEHOLDER.findall(text)))
        if names:
            rel = p.relative_to(out_root) if p.is_relative_to(out_root) else p
            left.append(f"  {rel.as_posix()}: {', '.join(names)}")
    if left:
        print("remaining placeholders (filled by `render.py values`):")
        print("\n".join(left))


def drop_present_lines(text: str, old: str) -> tuple[str, int]:
    """For --append to .gitignore-style files: drop pattern lines `old` already has (or `text` repeats).
    A comment run is kept only when a pattern under it is kept, and a blank-line section only when it keeps a
    pattern; a `# ---` header line stays with its section. Returns (text, number of dropped pattern lines)."""
    have = {s for s in (line.strip() for line in old.splitlines()) if s and not s.startswith("#")}
    dropped = 0
    kept_sections: list[str] = []
    for section in text.split("\n\n"):
        out: list[str] = []
        comments: list[str] = []
        kept_any = after_pattern = False
        for line in section.split("\n"):
            s = line.strip()
            if not s:
                continue
            if s.startswith("# ---"):
                out.append(line)
            elif s.startswith("#"):
                comments = [line] if after_pattern else comments + [line]
                after_pattern = False
                continue
            elif s in have:
                dropped += 1
            else:
                have.add(s)
                out += comments + [line]
                comments = []
                kept_any = True
            after_pattern = not s.startswith("#")
        if kept_any:
            kept_sections.append("\n".join(out))
    return ("\n\n".join(kept_sections) + "\n" if kept_sections else ""), dropped


def cmd_fill(a) -> None:
    blocks = load([Path(b) for b in a.blocks])
    out = Path(a.out)
    text = fill_all(Path(a.__dict__["in"]).read_text(encoding="utf-8"), blocks)
    write_all([(out, text)], out.parent, a.force, a.append)


def resolve_values(raw: dict) -> dict[str, str]:
    bad = [k for k, v in raw.items() if not PLACEHOLDER.fullmatch("{{" + str(k) + "}}") or not isinstance(v, str)]
    if bad:
        raise ContractError(f"values: names must be A-Z0-9_ and values strings: {', '.join(map(str, bad))}")
    vals = {**DEFAULT_VALUES, **raw}
    # Derived: the absolute Unity project folder, without a trailing "/." when the project is the repo root.
    if "UNITY_PROJECT_DIR" in vals and "UNITY_PROJECT_PATH" not in vals:
        rel = vals["UNITY_PROJECT_DIR"].strip().strip("/")
        rel = rel[2:] if rel.startswith("./") else rel
        vals["UNITY_PROJECT_PATH"] = "{{PROJECT_ROOT}}" if rel in ("", ".") else "{{PROJECT_ROOT}}/" + rel
    for _ in range(10):
        changed = False
        for k, v in vals.items():
            nv = PLACEHOLDER.sub(lambda m: vals.get(m.group(1), m.group(0)), v)
            if nv != v:
                vals[k], changed = nv, True
        if not changed:
            break
    else:
        raise ContractError("values: circular {{NAME}} references")
    return vals


def strip_sections(text: str, off: set[str], path: Path) -> str:
    out, inside = [], None
    for lineno, line in enumerate(text.split("\n"), 1):
        m = SECTION_MARK.match(line)
        if not m:
            if inside is None or inside not in off:
                out.append(line)
            continue
        kind, name = m.groups()
        if name not in SECTIONS:
            raise ContractError(f"{path}:{lineno}: unknown optional section {name}")
        if kind == ">>>":
            if inside is not None:
                raise ContractError(f"{path}:{lineno}: optional:{name} opens inside optional:{inside}")
            inside = name
        else:
            if inside != name:
                raise ContractError(f"{path}:{lineno}: optional:{name} closes without its opener")
            inside = None
    if inside is not None:
        raise ContractError(f"{path}: unclosed optional:{inside}")
    return "\n".join(out)


def unset_error(names: set[str], vals: dict[str, str], source: object = "") -> ContractError:
    where = f"{source}: " if source else ""
    shown = "; ".join(f"{n} = {vals[n]}" for n in sorted(names))
    return ContractError(f"{where}example value not replaced ({shown}). Put the real value in the values file "
                         "(BOOTSTRAP.md 2.1: a path value is where the program is actually installed)")


def fill_values(text: str, vals: dict[str, str], off: set[str], source: object = "") -> str:
    """Drop the off sections and all section markers, then put in every value that vals defines.
    A used value that still holds an example marker (`<user>`, `<omp ...>`) is a ContractError."""
    text = strip_sections(text, off, source)
    unset = {n for n in PLACEHOLDER.findall(text) if n in vals and UNSET.search(vals[n])}
    if unset:
        raise unset_error(unset, vals, source)
    return PLACEHOLDER.sub(lambda m: vals.get(m.group(1), m.group(0)), text)


def cmd_values(a) -> int:
    vals_path = Path(a.values).resolve()
    vals = resolve_values(json.loads(vals_path.read_text(encoding="utf-8")))
    off = {s for s in a.off.split(",") if s} if a.off else set()
    unknown = off - set(SECTIONS)
    if unknown:
        raise ContractError(f"--off: unknown section(s) {', '.join(sorted(unknown))}; known: {', '.join(SECTIONS)}")
    files: list[Path] = []
    for p in map(Path, a.paths):
        if not p.exists():
            raise ContractError(f"path not found: {p}")
        files += sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else [p]
    left = []
    for f in files:
        if f.resolve() == vals_path or "__pycache__" in f.parts:
            continue
        try:
            text = f.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue  # binary file
        new = fill_values(text, vals, off, f)
        if new != text:
            f.write_bytes(new.encode("utf-8"))
            print(f"filled {f.as_posix()}")
        names = sorted(set(PLACEHOLDER.findall(new)))
        if names:
            left.append(f"  {f.as_posix()}: {', '.join(names)}")
    if left:
        print("UNFILLED placeholders (add them to the values file, see PLACEHOLDERS.md):")
        print("\n".join(left))
        return 1
    print(f"values OK: {len(files)} file(s) checked, no placeholder left")
    return 0


def cmd_get(a) -> int:
    vals = resolve_values(json.loads(Path(a.values).read_text(encoding="utf-8")))
    if a.name not in vals:
        raise ContractError(f"{a.values} has no value for {a.name} (see PLACEHOLDERS.md)")
    if UNSET.search(vals[a.name]):
        raise unset_error({a.name}, vals)
    sys.stdout.flush()
    sys.stdout.buffer.write(vals[a.name].encode("utf-8") + b"\n")  # LF only: $(...) in bash keeps a stray \r
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fill", help="fill one template from block files")
    f.add_argument("--blocks", action="append", required=True)
    f.add_argument("--in", required=True)
    f.add_argument("--out", required=True)
    g = f.add_mutually_exclusive_group()
    g.add_argument("--force", action="store_true")
    g.add_argument("--append", action="store_true", help="append to --out instead of creating it")
    v = sub.add_parser("values", help="drop off-sections and fill {{NAME}} values in place")
    v.add_argument("--values", required=True, help="JSON object NAME -> string (the project's .hub/values.json)")
    v.add_argument("--off", default="", help=f"comma list of optional sections to delete: {', '.join(SECTIONS)}")
    v.add_argument("paths", nargs="+", help="files or directories to fill in place")
    gv = sub.add_parser("get", help="print one resolved value from the values file")
    gv.add_argument("--values", required=True, help="the project's .hub/values.json")
    gv.add_argument("name", help="placeholder name, e.g. TOOLS_DIR")
    a = ap.parse_args()
    try:
        if a.cmd == "values":
            return cmd_values(a)
        if a.cmd == "get":
            return cmd_get(a)
        cmd_fill(a)
    except (ContractError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
