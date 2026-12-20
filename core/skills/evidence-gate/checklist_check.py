#!/usr/bin/env python3
"""Deterministic plan-checklist check (evidence-gate step 1). Python 3.11+, stdlib only.

Reads every `*.md` directly in the plan folder (default DOCS/plan) except names starting with `_`
(templates). A checklist is a markdown table whose header is exactly
`| 항목 | 확인 종류 | 결과 | 증거 |`; its rows run until the first line that is not a table row.

  python checklist_check.py                      # check DOCS/plan, result cells may still be empty
  python checklist_check.py --final              # Result phase: non-human rows must have a result
  python checklist_check.py --plans DOCS/plan --root <project root>

Errors (`path:line: problem`):
  - a row whose cell count is not 4, or whose 항목 does not start with a row ID
    (`<PLANID>-<NN>`, e.g. `F2-01`, `M4b-12a`, or `BUG-YYYYMMDD-N`), or a row ID used twice in one file;
  - 확인 종류 not exactly one of 자동 / MCP/입력 / 사람 (a method in brackets is allowed: `자동(빌드)`);
  - 결과 not empty and not exactly one of 통과 / 실패 / 미확인 / 사람 확인 필요;
  - `사람 확인 필요` on a non-human row; a human row whose result is 미확인;
  - a filled result with empty evidence (`—`, `-` count as empty);
  - with --final: a non-human row with an empty result.
Plan files with no checklist are listed as notes (not errors): new plans may not have one yet.
Exit code: 0 clean, 1 errors, 2 plan folder missing.
`parse_plan()` is imported by the evidence-gate judge screen so both read rows the same way.
"""
import argparse
import re
import sys
from pathlib import Path

HEADER = ["항목", "확인 종류", "결과", "증거"]
TYPES = {"자동", "MCP/입력", "사람"}
RESULTS = {"통과", "실패", "미확인", "사람 확인 필요"}
HUMAN_RESULTS = {"사람 확인 필요", "통과", "실패"}
EMPTY_EVIDENCE = {"", "—", "-", "–"}
ROW_ID = re.compile(r"^[\s*_`]*(BUG-\d{8}-\d+|[A-Z][A-Za-z0-9]*-\d{2}[a-z]?)(?=[\s*_`:.,)]|$)")


def split_row(line: str) -> list[str] | None:
    s = line.strip()
    if not s.startswith("|"):
        return None
    s = s[1:-1] if s.endswith("|") and len(s) > 1 else s[1:]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.strip() for c in cells]


def check_type(cell: str) -> str | None:
    base = cell.split("(", 1)[0].strip()
    return base if base in TYPES else None


def parse_plan(path: Path):
    """Yield (lineno, cells) for every checklist row of the file; also yields
    (lineno, None) for each checklist header found, so callers can count tables."""
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        if split_row(lines[i]) == HEADER:
            yield i + 1, None
            i += 2  # skip the |---| separator
            while i < len(lines):
                cells = split_row(lines[i])
                if cells is None:
                    break
                yield i + 1, cells
                i += 1
        i += 1


def check_file(path: Path, shown: str, final: bool) -> tuple[list[str], bool]:
    errors, seen, tables = [], {}, 0
    for lineno, cells in parse_plan(path):
        if cells is None:
            tables += 1
            continue
        where = f"{shown}:{lineno}"
        if len(cells) != 4:
            errors.append(f"{where}: row has {len(cells)} cells, expected 4 (escape a literal | as \\|)")
            continue
        item, kind, result, evidence = cells
        m = ROW_ID.match(item)
        if not m:
            errors.append(f"{where}: 항목 does not start with a row ID (<PLANID>-<NN> or BUG-YYYYMMDD-N)")
        else:
            rid = m.group(1)
            if rid in seen:
                errors.append(f"{where}: duplicate row ID {rid} (first at line {seen[rid]})")
            else:
                seen[rid] = lineno
        base = check_type(kind)
        if base is None:
            errors.append(f"{where}: 확인 종류 '{kind}' is not exactly one of 자동 / MCP/입력 / 사람 (split combined rows)")
        if result and result not in RESULTS:
            errors.append(f"{where}: 결과 '{result}' is not one word of 통과 / 실패 / 미확인 / 사람 확인 필요 (notes go in 증거)")
            continue
        human = base == "사람"
        if result == "사람 확인 필요" and base is not None and not human:
            errors.append(f"{where}: '사람 확인 필요' on a non-human row ({base})")
        if human and result and result not in HUMAN_RESULTS:
            errors.append(f"{where}: human row result '{result}'; use 사람 확인 필요 until the user has played it")
        if result and evidence in EMPTY_EVIDENCE:
            errors.append(f"{where}: result '{result}' without evidence")
        if final and not result and not human:
            errors.append(f"{where}: empty result on a non-human row (--final)")
    return errors, tables > 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="project root (default: current directory)")
    ap.add_argument("--plans", default="DOCS/plan", help="plan folder relative to --root")
    ap.add_argument("--final", action="store_true", help="also fail on empty non-human results")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    plan_dir = root / a.plans
    if not plan_dir.is_dir():
        print(f"error: plan folder not found: {plan_dir}", file=sys.stderr)
        return 2
    errors, without = [], []
    files = sorted(p for p in plan_dir.glob("*.md") if not p.name.startswith("_"))
    for p in files:
        shown = p.relative_to(root).as_posix()
        errs, has_table = check_file(p, shown, a.final)
        errors += errs
        if not has_table:
            without.append(shown)
    for e in errors:
        print(e)
    for w in without:
        print(f"note: {w}: no checklist with header | 항목 | 확인 종류 | 결과 | 증거 |")
    print(f"checked {len(files)} plan file(s): {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
