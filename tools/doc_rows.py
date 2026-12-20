#!/usr/bin/env python3
"""Keep Markdown lines short enough for tools that cut lines at 768 bytes.

  doc_rows.py check <files>   list lines over 700 UTF-8 bytes (file:line, bytes); exit 1 if any
  doc_rows.py check --changed only lines added or modified against HEAD in DOCS/design and DOCS/plan
  doc_rows.py split <files>   verbatim, mechanical split of long table rows and paragraphs

split rules
  * A table row over 700 bytes: its largest cells (fewest needed to fit 700; a cell is moved only if it
    shrinks by more than 10 bytes) become `-> 주 <key>` (key = first cell, or its first word when over 40 bytes,
    `-2`, `-3` for repeats; existing `**주 <key>**` labels count as taken). Right after the table a note block holds the full text:
    `**주 <key>** (<column header>):` and the cell text wrapped to lines of at most 600 bytes.
  * Other long lines (paragraph, bullet, quote) are wrapped in place as continuation lines.
  * Breaks come after a sentence end (`.`, `.」`, `」.`, `)` followed by a space) or at a space,
    never inside backticks. Joining wrapped lines with one space gives back the original text.
  * Code blocks are never touched. Each file is verified (rebuild == original) before writing.
  * Line references `<name>.md:N`, `:N-M`, `:N,M` are remapped in DOCS, .omp, Scripts,
    CLAUDE.md, AGENTS.md. DOCS/STATUS.md and Source (and SourceArt) are only reported.
"""
import os
import re
import sys

LIMIT = 700
WRAP = 600
ARROW = "\u2192"
STATUS_WORDS = sorted(
    ["통과", "실패", "미확인", "사람 확인 필요", "확정", "초안", "미정", "진행 중", "참고", "대체됨", "승인", "보류",
     "PASS", "FAIL", "UNVERIFIED", "HUMAN REVIEW", "Confirmed", "Draft", "Undecided"],
    key=len, reverse=True)
STATUS_RE = re.compile(r"^(" + "|".join(map(re.escape, STATUS_WORDS)) + r")(?=[\s:(]|$)")


def placeholder(col, text, key):
    """Moved-cell stand-in. Keeps the row id (first column) or the leading status word, then the pointer."""
    if col == 0:
        pre = key + " "
    else:
        m = STATUS_RE.match(text.strip())
        pre = m.group(1) + " " if m else ""
    return f"{pre}{ARROW} 주 {key}"
BLOCK_START = re.compile(r"^([-*+>#|]|\d+[.)])(\s|$)|^```|^~~~")
FENCE = re.compile(r"^\s*(```|~~~)")
BULLET = re.compile(r"^(\s*)([-*+]|\d+[.)])(\s+)")
QUOTE = re.compile(r"^(\s*(?:>\s?)+)")
NOWRAP_HEAD = re.compile(r"^\s{0,3}#{1,6}(\s|$)")
WRITE_ROOTS = ["DOCS", ".omp", ".claude", ".codex", ".hub/mixdog", "Scripts", "Tools", "tools"]
WRITE_FILES = ["CLAUDE.md", "AGENTS.md"]
REPORT_ROOTS = ["Source", "SourceArt"]
STATUS = "DOCS/STATUS.md"


def blen(s):
    return len(s.encode("utf-8"))


# ---------------------------------------------------------------- wrapping
def wrap_text(text, width):
    """Split text into lines (<= width bytes where possible); ' '.join(lines) == text."""
    par = [0]
    for ch in text:
        par.append(par[-1] ^ (ch == "`"))
    lines, cur = [], 0
    n = len(text)
    while blen(text[cur:]) > width:
        best_sent = best_space = -1
        first_after = -1
        for p in range(cur + 1, n - 1):
            if text[p] != " " or text[p - 1] == " " or text[p + 1] == " " or par[p]:
                continue
            if BLOCK_START.match(text[p + 1:p + 12]):
                continue
            if blen(text[cur:p]) > width:
                if first_after < 0:
                    first_after = p
                break
            best_space = p
            c1 = text[p - 1]
            if c1 in ".)" or (c1 == "\u300d" and p >= 2 and text[p - 2] == "."):
                best_sent = p
        p = best_sent if best_sent >= 0 else best_space if best_space >= 0 else first_after
        if p < 0:
            break
        lines.append(text[cur:p])
        cur = p + 1
    lines.append(text[cur:])
    assert " ".join(lines) == text
    return lines


# ------------------------------------------------------------------ tables
def split_cells(line):
    """-> (indent, cells, closed, tail). Cells split on unescaped pipes."""
    body = line.rstrip()
    tail = line[len(body):]
    indent = body[:len(body) - len(body.lstrip())]
    body = body.lstrip()
    assert body.startswith("|")
    parts, buf, i = [], [], 1
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            buf.append(body[i:i + 2])
            i += 2
            continue
        if ch == "|":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    closed = not buf
    if buf:
        parts.append("".join(buf))
    return indent, parts, closed, tail


def join_cells(indent, cells, closed, tail):
    return indent + "|" + "|".join(cells) + ("|" if closed else "") + tail


def is_sep(cells):
    return all(re.fullmatch(r"\s*:?-+:?\s*", c) for c in cells) and cells


def pad_of(c):
    s = c.strip()
    if not s:
        return c, "", ""
    i = c.index(s)
    return s, c[:i], c[i + len(s):]


# ------------------------------------------------------------------- split
class Result:
    def __init__(self):
        self.lines = []
        self.start = {}  # old 1-based line -> first new 1-based line
        self.end = {}
        self.rows = 0
        self.paras = 0
        self.warn = []


def split_doc(text, name):
    if "\r" in text:
        raise SystemExit(f"{name}: CR found, abort")
    old = text.split("\n")
    res = Result()
    out = res.lines
    used_keys = set(re.findall(r"^\*\*주 (.+?)\*\* \(", text, re.M))  # labels already in the file
    row_checks, para_checks = [], []

    def emit(line):
        out.append(line)
        return len(out)  # new 1-based

    i, N = 0, len(old)
    in_fence = False
    while i < N:
        line = old[i]
        if FENCE.match(line):
            in_fence = not in_fence
            res.start[i + 1] = res.end[i + 1] = emit(line)
            i += 1
            continue
        if in_fence:
            res.start[i + 1] = res.end[i + 1] = emit(line)
            i += 1
            continue
        if line.lstrip().startswith("|"):
            j = i
            while j < N and old[j].lstrip().startswith("|") and not FENCE.match(old[j]):
                j += 1
            header = split_cells(old[i])[1]
            notes = []  # (label, text)
            for k in range(i, j):
                row = old[k]
                if blen(row) <= LIMIT:
                    res.start[k + 1] = res.end[k + 1] = emit(row)
                    continue
                indent, cells, closed, tail = split_cells(row)
                if is_sep(cells):
                    res.start[k + 1] = res.end[k + 1] = emit(row)
                    continue
                first = cells[0].strip() if cells else ""
                key = first
                if blen(key) > 40:  # descriptive first cell: use its first word as key
                    key = key.split(" ")[0]
                if not key or blen(key) > 40:
                    key = f"row{k + 1}"
                base, n = key, 1
                while key in used_keys:
                    n += 1
                    key = f"{base}-{n}"
                used_keys.add(key)
                order = sorted(range(len(cells)), key=lambda c: -blen(cells[c]))
                moved, newc = [], list(cells)
                for c in order:  # fewest cells, largest first, until the row fits
                    if blen(join_cells(indent, newc, closed, tail)) <= LIMIT:
                        break
                    ph = placeholder(c, cells[c], key)
                    if blen(cells[c].strip()) <= blen(ph) + 10:
                        continue
                    moved.append(c)
                    newc[c] = " " + ph + " "
                moved.sort()
                if blen(join_cells(indent, newc, closed, tail)) > LIMIT:
                    res.warn.append(f"{name}:{k + 1}: row still over {LIMIT} bytes after split")
                newrow = join_cells(indent, newc, closed, tail)
                ln = emit(newrow)
                res.start[k + 1] = res.end[k + 1] = ln
                res.rows += 1
                mv = []
                for c in moved:
                    hdr = header[c].strip() if c < len(header) and header[c].strip() else f"col {c + 1}"
                    notes.append((key, hdr, cells[c].strip()))
                    mv.append(c)
                row_checks.append((len(out) - 1, k + 1, row, mv, key))
            if notes:
                emit("")
                for idx, (key, hdr, txt) in enumerate(notes):
                    label = f"**주 {key}** ({hdr}):"
                    s = len(out)
                    emit(label)
                    for wl in wrap_text(txt, WRAP):
                        emit(wl)
                    para_checks.append(("note", s, len(out), label, txt))
                    if idx != len(notes) - 1:
                        emit("")
                if j < N and old[j].strip() != "":
                    emit("")
            i = j
            continue
        if blen(line) > LIMIT:
            if NOWRAP_HEAD.match(line) or not line.strip():
                res.warn.append(f"{name}:{i + 1}: long heading not wrapped ({blen(line)} bytes)")
                res.start[i + 1] = res.end[i + 1] = emit(line)
                i += 1
                continue
            m = BULLET.match(line)
            q = QUOTE.match(line)
            if m:
                first_pre = m.group(0)
                cont = m.group(1) + " " * max(2, len(m.group(2)) + len(m.group(3)))
            elif q:
                first_pre = cont = q.group(1)
            else:
                first_pre = cont = line[:len(line) - len(line.lstrip())]
            body = line[len(first_pre):]
            if body != body.rstrip():
                res.warn.append(f"{name}:{i + 1}: trailing spaces, not wrapped")
                res.start[i + 1] = res.end[i + 1] = emit(line)
                i += 1
                continue
            wp = blen(first_pre)
            # first line budget accounts for its prefix; later lines for theirs
            width = WRAP - max(wp, blen(cont))
            lines = wrap_text(body, width)
            s = len(out) + 1
            for k2, wl in enumerate(lines):
                emit((first_pre if k2 == 0 else cont) + wl)
            res.start[i + 1] = s
            res.end[i + 1] = len(out)
            res.paras += 1
            para_checks.append(("para", s - 1, len(out), first_pre, cont, body))
            if len(lines) == 1:
                res.warn.append(f"{name}:{i + 1}: long line has no break point")
            i += 1
            continue
        res.start[i + 1] = res.end[i + 1] = emit(line)
        i += 1

    # ---- self-check: rebuild originals from the output
    for ridx, oln, orig, moved, key in row_checks:
        indent, cells, closed, tail = split_cells(out[ridx])
        for c in moved:
            assert cells[c].strip() == placeholder(c, split_cells(orig)[1][c], key), (name, oln, "placeholder")
        for c in moved:
            oc = split_cells(orig)[1][c]
            s0, _, _ = pad_of(oc)
            found = None
            for p2 in para_checks:
                if p2[0] != "note" or not p2[3].startswith(f"**주 {key}** ("):
                    continue
                joined = " ".join(out[p2[1] + 1:p2[2]])
                if joined == s0:
                    found = joined
                    break
            assert found is not None, (name, oln, c, "cell not found in notes")
            lead, trail = pad_of(oc)[1], pad_of(oc)[2]
            cells[c] = lead + found + trail
        assert join_cells(indent, cells, closed, tail) == orig, (name, oln, "row mismatch")
    for p2 in para_checks:
        if p2[0] == "note":
            _, s, e, label, txt = p2
            assert out[s] == label and " ".join(out[s + 1:e]) == txt, (name, "note mismatch")
        else:
            _, s, e, fp, cp, body = p2
            ls = out[s:e]
            assert ls[0].startswith(fp)
            parts = [ls[0][len(fp):]] + [l[len(cp):] for l in ls[1:]]
            assert all(l.startswith(cp) for l in ls[1:])
            assert " ".join(parts) == body, (name, "paragraph mismatch")
    # old line count preserved in map
    assert len(res.start) == N, (name, "map incomplete")
    return res


# -------------------------------------------------------------- references
def build_ref(names):
    return re.compile(
        r"(?<![\w])((?:[\w.~\\/-]*[/\\])?)(" + "|".join(map(re.escape, names)) + r")\.md:"
        r"(\d+(?:[-\u2013,]\d+)*)"
    )


def remap_nums(nums, res):
    toks = re.split(r"([-\u2013,])", nums)
    out = []
    prev_sep = None
    for t in toks:
        if t in "-\u2013,":
            out.append(t)
            prev_sep = t
            continue
        n = int(t)
        if n not in res.start:
            out.append(t)
        elif prev_sep in ("-", "\u2013"):
            out.append(str(res.end[n]))
        else:
            out.append(str(res.start[n]))
        prev_sep = None
    return "".join(out)


def rewrite_refs(text, maps, ref, log=None):
    def sub(m):
        prefix, name, nums = m.group(1), m.group(2), m.group(3)
        if "_history" in prefix:
            return m.group(0)
        new = remap_nums(nums, maps[name])
        if new != nums and log is not None:
            log.append((m.group(0), f"{prefix}{name}.md:{new}"))
        return f"{prefix}{name}.md:{new}"

    return ref.sub(sub, text)


def walk(roots):
    for r in roots:
        for d, dirs, fs in os.walk(r):
            dirs[:] = [x for x in dirs if x not in (".git", "node_modules", "__pycache__")]
            for f in fs:
                path = os.path.join(d, f)
                if not os.path.islink(path) and os.path.commonpath([os.getcwd(), os.path.realpath(path)]) == os.getcwd():
                    yield path.replace("\\", "/")


def read_text(p):
    try:
        with open(p, "rb") as fh:
            b = fh.read()
        bom = b.startswith(b"\xef\xbb\xbf")
        return b.decode("utf-8-sig"), bom
    except (UnicodeDecodeError, OSError):
        return None, False


def write_text(p, t, bom):
    with open(p, "wb") as fh:
        fh.write((b"\xef\xbb\xbf" if bom else b"") + t.encode("utf-8"))


# -------------------------------------------------------------------- main
def changed_lines():
    """{path: set(new line numbers)} added or modified against HEAD under DOCS/design and DOCS/plan
    (untracked files count whole)."""
    import subprocess
    scope = ["DOCS/design", "DOCS/plan"]
    git = ["git", "-c", "core.quotepath=false"]
    head = subprocess.run(git + ["rev-parse", "--verify", "HEAD"], capture_output=True).returncode == 0
    diff = subprocess.run(git + ["diff", "-U0", "--no-color", "HEAD", "--"] + scope, check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout if head else ""
    res, cur = {}, None
    for l in diff.split("\n"):
        if l.startswith("+++ "):
            cur = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("@@") and cur:
            m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", l)
            st, n = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            res.setdefault(cur, set()).update(range(st, st + n))
    tracked = [] if head else ["--cached"]
    new = subprocess.run(git + ["ls-files", "-z", "--others", "--exclude-standard", *tracked, "--"] + scope,
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout.split("\0")
    for f in new:
        if f.endswith(".md"):
            res[f] = None  # whole file
    return {f: v for f, v in res.items() if f.endswith(".md")}


def cmd_check(files, changed=False):
    bad = 0
    sel = {f: None for f in files}
    if changed:
        sel = changed_lines()
    for f, only in sel.items():
        t, _ = read_text(f)
        if t is None:
            print(f"{f}: unreadable")
            bad += 1
            continue
        fence = False
        for i, l in enumerate(t.split("\n"), 1):
            if FENCE.match(l):
                fence = not fence
                continue
            if fence or (only is not None and i not in only):
                continue
            b = blen(l)
            if b > LIMIT:
                print(f"{f}:{i} {b} bytes")
                bad += 1
    return 1 if bad else 0


def cmd_split(files):
    norm = lambda p: os.path.normpath(p).replace("\\", "/")
    results, texts, boms = {}, {}, {}
    for f in files:
        t, bom = read_text(f)
        results[f] = split_doc(t, f)
        texts[f] = "\n".join(results[f].lines)
        boms[f] = bom
        r = results[f]
        print(f"{f}: lines {len(t.split(chr(10)))} -> {len(r.lines)}, rows split {r.rows}, paragraphs wrapped {r.paras}, self-check ok")
        for w in r.warn:
            print("  WARN", w)
    maps = {os.path.splitext(os.path.basename(f))[0]: results[f] for f in files}
    ref = build_ref(maps)
    changed_files = {}
    status_repl = []
    stale = []
    fileset = set(norm(f) for f in files)
    write_paths = [p for p in walk(WRITE_ROOTS)] + [p for p in WRITE_FILES if os.path.exists(p)]
    for p in write_paths:
        if norm(p) in fileset:
            t, bom = texts[next(f for f in files if norm(f) == norm(p))], boms[next(f for f in files if norm(f) == norm(p))]
        else:
            t, bom = read_text(p)
            if t is None:
                continue
        log = []
        nt = rewrite_refs(t, maps, ref, log=log)
        if nt == t:
            continue
        if norm(p) == STATUS:
            for old_s, new_s in log:
                status_repl.append((old_s, new_s))
            continue
        if norm(p) in fileset:
            f = next(f for f in files if norm(f) == norm(p))
            texts[f] = nt
        else:
            changed_files[p] = (nt, bom, len(log))
    for p in REPORT_ROOTS:
        for q in walk([p]):
            t, _ = read_text(q)
            if t is None:
                continue
            for ln, l in enumerate(t.split("\n"), 1):
                for m in ref.finditer(l):
                    if "_history" not in m.group(1):
                        stale.append(f"{q}:{ln}: {m.group(0)}")
    for f in files:
        write_text(f, texts[f], boms[f])
    total = 0
    for p, (nt, bom, n) in changed_files.items():
        write_text(p, nt, bom)
        total += n
        print(f"refs updated: {p} ({n})")
    print(f"references updated in {len(changed_files)} other files, {total} refs")
    print("STATUS.md replacements (not written):")
    for a, b in status_repl:
        print(f"  {a} -> {b}")
    print("Stale references outside write scope (not written):")
    for s in stale:
        print("  " + s)
    return 0


def main():
    args = sys.argv[1:]
    if args[:2] == ["check", "--changed"] and len(args) == 2:
        return cmd_check([], changed=True)
    if len(args) < 2 or args[0] not in ("check", "split"):
        print(__doc__)
        return 2
    return cmd_check(args[1:]) if args[0] == "check" else cmd_split(args[1:])


if __name__ == "__main__":
    sys.exit(main())
