#!/usr/bin/env python3
"""STATUS board checker: validates DOCS/STATUS.md against the STATUS contract (core/workflow/status-board.md).

  python tools/status_check.py                          # summary (lines, cards per lane)
  python tools/status_check.py --check                  # exit 1 and list every violation
  python tools/status_check.py --check FILE             # check another file (a proposal)
  python tools/status_check.py --check --fence FILE     # check the first fenced block of FILE that starts with `# STATUS`
  python tools/status_check.py --root DIR               # project root that card paths are resolved against (default: cwd)
  python tools/status_check.py --config FILE            # JSON settings (below); default: status_check.json next to this script, if any

Contract (Tern renders `##` as lanes, `- [ ]` as cards, indented lines as notes):
  `# STATUS`, one short header paragraph, then `##` lanes in the configured order.
  Card: `- [ ] <short title> (YYYY-MM-DD)` (`- [x]` in the done lane), at most `max_notes` indented note lines.
  Cards in the reference lanes (default: the first three) carry at least one existing repo path, plan or design reference.
  A referenced path must exist (repo-relative, or a short suffix such as `Props/Fridge/...`). Backticked tokens with a `/` or a known
  file extension, bare paths under `ref_roots`, absolute paths and `기획 NN` design references (DOCS/design/NN_*.md) count as references.
  At most `max_lines` lines.
Conflict heuristic (optional, on by default): a card in a conflict lane that links a `DOCS/plan/*.md` whose `상태:` header (first 10
lines) holds a plan_open word while the card holds a card_done word (or the plan holds a plan_done word while the card holds a
card_open word). Empty word lists switch it off.

Settings (all optional; JSON object; defaults in DEFAULTS below):
  status          path of the STATUS file relative to the root          lanes          lane names, in order (`##` titles)
  ref_lanes       lanes whose cards must carry a reference               conflict_lanes lanes the conflict heuristic looks at
  done_lane       the lane whose cards are `- [x]`                       max_lines, max_notes, max_header_chars
  ref_roots       top-level folders that a bare (unquoted) path may start with; the root's own dot folders
                  (harness folders such as `.omp`, `.claude`, `.codex`; not `.git`) are always added
  design_dir      folder of the design files `NN_*.md`                   plan_dir folder of the plan files
  skip_dirs       extra folder names the path index skips                extensions file extensions that make a backticked token a path
  plan_open_words, plan_done_words, card_done_words, card_open_words    regexes for the conflict heuristic
"""
import argparse
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

DEFAULTS = {
    "status": "DOCS/STATUS.md",
    "lanes": ["답을 기다리는 질문", "사람 확인 (플레이 또는 렌더)", "진행 중과 다음 빌드", "나중·참고", "커밋 대기", "완료"],
    "ref_lanes": None,       # None = the first three lanes
    "conflict_lanes": None,  # None = the first and the third lane
    "done_lane": None,       # None = the last lane
    "max_lines": 100,
    "max_notes": 2,
    "max_header_chars": 400,
    "ref_roots": ["DOCS"],
    "design_dir": "DOCS/design",
    "plan_dir": "DOCS/plan",
    "skip_dirs": [],
    "extensions": "md|py|png|jpg|gif|json|cpp|h|cs|gd|tscn|tres|unity|prefab|asset|blend|fbx|glb|ps1|yml|yaml|wav|ts|csv|uproject|txt|usf|ush",
    "plan_open_words": "미구현",
    "plan_done_words": "구현 완료",
    "card_done_words": "코드 끝|빌드 통과|통과|구현 완료|구현 끝",
    "card_open_words": "미구현|구현 중|구현 시작",
}
BASE_SKIP_DIRS = {".git", "Intermediate", "Binaries", "DerivedDataCache", "Library", "Temp", "obj", "bin", ".godot", ".vs",
                  "node_modules", "__pycache__"}

CARD_RE = re.compile(r"^- \[( |x)\] (.+?) \((\d{4}-\d{2}-\d{2})\)$")
ANY_CARD_RE = re.compile(r"^- \[[ xX]\]")
TICK_RE = re.compile(r"`([^`]+)`")
LINESPEC_RE = re.compile(r":\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*$")
DESIGN_RE = re.compile(r"기획\s*(\d{2})(?!\d)")
URL_RE = re.compile(r"\w+://\S+")


class Checker:
    def __init__(self, root, cfg):
        self.root = Path(root).resolve()
        c = dict(DEFAULTS)
        c.update({k: v for k, v in cfg.items() if k in DEFAULTS})
        lanes = c["lanes"]
        self.cfg = c
        self.lanes = lanes
        self.ref_lanes = c["ref_lanes"] if c["ref_lanes"] is not None else lanes[:3]
        self.conflict_lanes = c["conflict_lanes"] if c["conflict_lanes"] is not None else lanes[:1] + lanes[2:3]
        self.done_lane = c["done_lane"] if c["done_lane"] is not None else lanes[-1]
        self.skip = BASE_SKIP_DIRS | set(c["skip_dirs"])
        dot_dirs = sorted(d.name for d in self.root.iterdir() if d.is_dir() and d.name.startswith(".") and d.name != ".git")
        roots = "|".join([re.escape(r) for r in c["ref_roots"] + dot_dirs] + [r"[A-Za-z]:"])
        self.bare_re = re.compile(r"(?<![\w/`])(?:" + roots + r")/[^\s`)」,;]+")
        self.done_re = re.compile(c["card_done_words"]) if c["card_done_words"] else None
        self.open_re = re.compile(c["card_open_words"]) if c["card_open_words"] else None
        self._index = None

    # --- paths ---
    def build_index(self):
        if self._index is None:
            self._index = []
            for dirpath, dirnames, filenames in os.walk(self.root):
                dirnames[:] = [d for d in dirnames if d not in self.skip]
                rel = Path(dirpath).relative_to(self.root).as_posix()
                for name in dirnames + filenames:
                    self._index.append(name if rel == "." else rel + "/" + name)
        return self._index

    def path_exists(self, token):
        if re.match(r"^[A-Za-z]:[/\\]", token):
            return Path(token).exists()
        tok = token.rstrip("/")
        if "*" in tok:
            return any(fnmatch.fnmatch(p, tok) or fnmatch.fnmatch(p, "*/" + tok) for p in self.build_index())
        if (self.root / tok).exists():
            return True
        return any(p == tok or p.endswith("/" + tok) for p in self.build_index())

    def design_exists(self, num):
        return any((self.root / self.cfg["design_dir"]).glob(num + "_*.md"))

    def extract_refs(self, text):
        """Return (path tokens, design numbers) found in a card's title and notes."""
        text = URL_RE.sub(" ", text)
        ext_re = re.compile(r"\.(?:" + self.cfg["extensions"] + r")(?::\d|$)")
        tokens = []
        for span in TICK_RE.findall(text):
            span = span.strip()
            if re.search(r"[\s(=→]|::|^--|^~|^/", span):
                continue
            if "/" in span or ext_re.search(span):
                tokens.append(span)
        tokens += [m.rstrip(".,」") for m in self.bare_re.findall(text)]
        paths = []
        for t in tokens:
            t = LINESPEC_RE.sub("", t).strip()
            if t and t not in paths:
                paths.append(t)
        return paths, DESIGN_RE.findall(text)

    def plan_header(self, path):
        """The `상태:` line of a plan (first 10 lines), or None."""
        p = self.root / path
        if not p.is_file():
            return None
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines()[:10]:
            if re.match(r"^[*\s]*상태\s*[:：]", line):
                return line
        return None

    # --- parsing ---
    @staticmethod
    def parse(lines):
        """Return (lanes, header_lines, stray); lanes is a list of dicts in file order."""
        lanes, cur, header, stray = [], None, [], []
        for no, raw in enumerate(lines, 1):
            line = raw.rstrip()
            if line.startswith("## "):
                cur = {"name": line[3:].strip(), "line": no, "cards": []}
                lanes.append(cur)
            elif cur is None:
                if no > 1 and line:
                    header.append((no, line))
            elif not line:
                continue
            elif ANY_CARD_RE.match(line):
                cur["cards"].append({"line": no, "text": line, "notes": []})
            elif raw[:1] in (" ", "\t") and cur["cards"]:
                cur["cards"][-1]["notes"].append((no, line.strip()))
            else:
                stray.append((no, cur["name"], line))
        return lanes, header, stray

    # --- checks ---
    def check(self, lines):
        errors = []
        c = self.cfg
        lanes, header, stray = self.parse(lines)
        if len(lines) > c["max_lines"]:
            errors.append((c["max_lines"] + 1, f"CAP file has {len(lines)} lines, limit {c['max_lines']}"))
        if not lines or lines[0].strip() != "# STATUS":
            errors.append((1, "FORMAT first line must be `# STATUS`"))
        if not header:
            errors.append((2, "FORMAT missing header paragraph"))
        else:
            gaps = [b[0] - a[0] for a, b in zip(header, header[1:])]
            if any(g > 1 for g in gaps):
                errors.append((header[0][0], "FORMAT header must be one paragraph (no blank line inside)"))
            n = sum(len(t) for _, t in header)
            if n > c["max_header_chars"]:
                errors.append((header[0][0], f"FORMAT header paragraph is {n} chars, limit {c['max_header_chars']}"))
        names = [l["name"] for l in lanes]
        for want in self.lanes:
            if want not in names:
                errors.append((1, f"LANE missing lane `## {want}`"))
        for l in lanes:
            if l["name"] not in self.lanes:
                errors.append((l["line"], f"LANE unknown lane `## {l['name']}`"))
        known = [n for n in names if n in self.lanes]
        if known != sorted(known, key=self.lanes.index) or len(set(names)) != len(names):
            errors.append((1, "LANE order is wrong or a lane is repeated; expected " + " > ".join(self.lanes)))
        for no, lane, text in stray:
            errors.append((no, f"CARD [{lane}] line is neither a card nor an indented note: {text[:50]}"))
        for lane in lanes:
            for card in lane["cards"]:
                self.check_card(lane["name"], card, errors)
        return errors, lanes

    def check_card(self, lane, card, errors):
        no, text = card["line"], card["text"]
        m = CARD_RE.match(text)
        label = text[:48]
        if not m:
            errors.append((no, f"CARD [{lane}] not `- [ ] title (YYYY-MM-DD)`: {label}"))
            title = text
        else:
            box, title = m.group(1), m.group(2)
            want = "x" if lane == self.done_lane else " "
            if box != want:
                errors.append((no, f"CARD [{lane}] checkbox should be `[{want}]`: {label}"))
        if len(card["notes"]) > self.cfg["max_notes"]:
            errors.append((no, f"NOTES [{lane}] {len(card['notes'])} note lines, limit {self.cfg['max_notes']}: {label}"))
        body = " ".join([title] + [t for _, t in card["notes"]])
        paths, designs = self.extract_refs(body)
        good = 0
        for p in paths:
            if self.path_exists(p):
                good += 1
            else:
                errors.append((no, f"PATH [{lane}] `{p}` does not exist: {label}"))
        good += sum(1 for d in designs if self.design_exists(d))
        for d in designs:
            if not self.design_exists(d):
                errors.append((no, f"PATH [{lane}] design `기획 {d}` has no {self.cfg['design_dir']}/{d}_*.md: {label}"))
        if lane in self.ref_lanes and good == 0:
            errors.append((no, f"REF [{lane}] no existing path, plan or design reference: {label}"))
        if lane in self.conflict_lanes:
            self.check_conflict(no, label, body, paths, errors)

    def check_conflict(self, no, label, body, paths, errors):
        c = self.cfg
        plan_dir = c["plan_dir"].strip("/")
        plan_re = re.compile(re.escape(plan_dir) + r"/[^/]+\.md$")
        for p in paths:
            if not plan_re.search(p) or "*" in p:
                continue
            head = self.plan_header(p if p.startswith(plan_dir + "/") else p[p.index(plan_dir + "/"):])
            if not head:
                continue
            plan_open = bool(c["plan_open_words"]) and re.search(c["plan_open_words"], head)
            plan_done = bool(c["plan_done_words"]) and re.search(c["plan_done_words"], head) and not plan_open
            if plan_open and self.done_re and self.done_re.search(body):
                errors.append((no, f"CONFLICT plan {p} says {plan_open.group(0)} but the card says done "
                                   f"({self.done_re.search(body).group(0)}): {label}"))
            elif plan_done and self.open_re and self.open_re.search(body):
                errors.append((no, f"CONFLICT plan {p} says {plan_done.group(0)} but the card says "
                                   f"{self.open_re.search(body).group(0)}: {label}"))

    def summary(self, lines, lanes):
        print(f"lines: {len(lines)} / {self.cfg['max_lines']}")
        for lane in lanes:
            notes = sum(len(c["notes"]) for c in lane["cards"])
            print(f"  {lane['name']}: {len(lane['cards'])} cards, {notes} note lines")


def load(path, fence):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    if fence:
        m = re.search(r"```[a-z]*\r?\n(# STATUS\r?\n.*?)\r?\n```", text, re.S)
        if not m:
            print("no fenced block starting with `# STATUS`")
            sys.exit(2)
        text = m.group(1)
    return text.splitlines()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate DOCS/STATUS.md against the STATUS contract.")
    ap.add_argument("file", nargs="?", help="STATUS file to check (default: the configured status file under --root)")
    ap.add_argument("--check", action="store_true", help="exit 1 and list every violation")
    ap.add_argument("--fence", action="store_true", help="check the first fenced block of FILE that starts with `# STATUS`")
    ap.add_argument("--root", default=".", help="project root for card paths (default: current directory)")
    ap.add_argument("--config", help="JSON settings file (default: status_check.json next to this script, if present)")
    args = ap.parse_args(argv)
    cfg_path = Path(args.config) if args.config else Path(__file__).resolve().with_name("status_check.json")
    cfg = {}
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    elif args.config:
        print(f"error: config not found: {cfg_path}", file=sys.stderr)
        return 2
    checker = Checker(args.root, cfg)
    target = Path(args.file) if args.file else checker.root / checker.cfg["status"]
    if not target.is_file():
        print(f"error: STATUS file not found: {target}", file=sys.stderr)
        return 2
    lines = load(target, args.fence)
    errors, lanes = checker.check(lines)
    checker.summary(lines, lanes)
    if not args.check:
        return 0
    for no, msg in sorted(errors, key=lambda e: e[0]):
        print(f"VIOLATION line {no}: {msg}")
    print(f"check: {len(errors)} violation(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
