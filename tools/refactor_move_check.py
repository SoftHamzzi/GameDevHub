#!/usr/bin/env python3
"""C++ function-move check for refactors that only move code between files.

Proves that a pure move of function definitions between .cpp files changed
nothing: every definition of the baseline appears exactly once, with the same
normalised text and the same enclosing preprocessor guards, in the new file
set, and no unexpected new definitions exist. C/C++ only (it lexes the
preprocessor and raw strings); it does not read C# or GDScript.

Typical use: copy the folder before the refactor to the OS temp dir, refactor,
then compare the copy (baseline) with the working tree (new).

Usage:
  python refactor_move_check.py --baseline BASE_DIR [BASE_FILE ...] \
      --new NEW_FILE_OR_DIR [...] \
      [--allow-changed AMyActor::Tick] \
      [--allow-new AMyActor::HelperSplitOut] \
      [--allow-new-file "*Internal.h"] [--strict-allow] [--ext .cpp .inl] [--list]

Directories are scanned recursively for --ext (default .cpp); files given
explicitly are always scanned (.h/.inl included). Allowlist entries match a
definition's qualified name (e.g. `AMyActor::Tick`, any overload)
or its full key (`qualified name(params) quals`). Exit code: 0 pass, 1 mismatch,
2 parse error.
"""
import argparse
import difflib
import fnmatch
import os
import re
import sys
from collections import OrderedDict, defaultdict


# ----------------------------------------------------------------- lexing

def _at_line_start(text, i):
    j = i - 1
    while j >= 0 and text[j] in " \t":
        j -= 1
    return j < 0 or text[j] == "\n"


def _directive_end(text, i):
    """Index of the newline ending the preprocessor directive starting at i."""
    n = len(text)
    while i < n:
        if text[i] == "\n" and text[i - 1] != "\\":
            return i
        i += 1
    return n


def _literal_end(text, i):
    """If a string/char literal starts at i, return the index after it, else None."""
    c = text[i]
    n = len(text)
    if c == "'":
        j = i
        while j > 0 and (text[j - 1].isalnum() or text[j - 1] == "_"):
            j -= 1
        if j < i and text[j].isdigit():
            return None  # digit separator such as 1'000
    if c == '"':
        k = i
        while k > 0 and (text[k - 1].isalnum() or text[k - 1] == "_"):
            k -= 1
        if re.fullmatch(r"(?:u8|u|U|L)?R", text[k:i]):
            p = text.find("(", i + 1)
            if p < 0:
                raise ValueError("unterminated raw string at line %d" % _line(text, i))
            end = text.find(")" + text[i + 1:p] + '"', p)
            if end < 0:
                raise ValueError("unterminated raw string at line %d" % _line(text, i))
            return end + len(text[i + 1:p]) + 2
    j = i + 1
    while j < n:
        if text[j] == "\\":
            j += 2
            continue
        if text[j] == c:
            return j + 1
        if text[j] == "\n":
            return j  # unterminated; stop at end of line
        j += 1
    return n


def _line(text, i):
    return text.count("\n", 0, i) + 1


def strip_comments(src):
    out = []
    i, n = 0, len(src)
    in_directive = False
    while i < n:
        c = src[i]
        if c == "\n":
            if in_directive and src[i - 1] != "\\":
                in_directive = False
            out.append(c)
            i += 1
        elif c == "/" and src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and src.startswith("/*", i):
            end = src.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(" " if in_directive else " " + "\n" * src.count("\n", i, end))
            i = end
        elif c == "#" and not in_directive and _at_line_start(src, i):
            in_directive = True
            out.append(c)
            i += 1
        elif c == '"' or (c == "'" and not in_directive):
            end = _literal_end(src, i)
            if end is None:
                out.append(c)
                i += 1
            else:
                out.append(src[i:end])
                i = end
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _match(text, i, open_c, close_c):
    """text[i] == open_c; return the index just after its matching close_c."""
    depth = 0
    n = len(text)
    start = i
    while i < n:
        c = text[i]
        if c == "#" and _at_line_start(text, i):
            i = _directive_end(text, i)
            continue
        if c == '"' or c == "'":
            end = _literal_end(text, i)
            if end is not None:
                i = end
                continue
        elif c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced %r opened at line %d" % (open_c, _line(text, start)))


# ----------------------------------------------------------------- parsing

SKIP_NAMES = {"decltype", "alignas", "__declspec", "noexcept", "UE_DEPRECATED",
              "DEPRECATED", "requires", "sizeof", "static_assert", "TEXT"}

_ID_RE = re.compile(
    r"((?:[A-Za-z_]\w*(?:<[^<>;{}()]*>)?\s*::\s*)*"
    r"(?:operator__[0-9a-f_]+|operator\s+[A-Za-z_][\w:]*(?:\s*[*&]+)?"
    r"|~\s*[A-Za-z_]\w*|[A-Za-z_]\w*))\s*$")
_OP_RE = re.compile(r"\boperator\s*(\(\s*\)|\[\s*\]|[^\s\w()\[\]]+)")
_OP_BACK = re.compile(r"operator__((?:[0-9a-f]+_)+)")


def _enc_op(m):
    return "operator__" + "".join("%x_" % ord(ch) for ch in re.sub(r"\s", "", m.group(1)))


def _dec_op(s):
    return _OP_BACK.sub(
        lambda m: "operator" + "".join(chr(int(h, 16)) for h in m.group(1).split("_") if h), s)


def _ws(s):
    return re.sub(r"\s+", " ", s).strip()


def parse_function(h):
    """Return (qualified id, params, qualifiers, has_init_list) or None."""
    h2 = _OP_RE.sub(_enc_op, h)
    cands = []
    eq = None
    depth = 0
    i, n = 0, len(h2)
    while i < n:
        c = h2[i]
        if c == '"' or c == "'":
            end = _literal_end(h2, i)
            if end is not None:
                i = end
                continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
        elif c == "(":
            close = _match(h2, i, "(", ")")
            if depth == 0:
                m = _ID_RE.search(h2[:i])
                if m:
                    cands.append((i, close, _ws(m.group(1))))
            i = close
            continue
        elif (c == "=" and depth == 0 and eq is None
              and h2[i - 1:i] not in ("=", "!", "<", ">") and h2[i + 1:i + 2] != "="):
            eq = i
        i += 1
    chosen = None
    for k, (pos, close, name) in enumerate(cands):
        last = re.sub(r"<.*?>", "", name).split("::")[-1].strip()
        if last in SKIP_NAMES:
            continue
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", last) and k + 1 < len(cands):
            continue
        chosen = (pos, close, name)
        break
    if chosen is None:
        return None
    pos, close, name = chosen
    if eq is not None and eq < pos:
        return None
    rest = h2[close:]
    colon = re.search(r"(?<!:):(?!:)", rest)
    quals = _ws(rest[:colon.start()] if colon else rest)
    params = _ws(h2[pos + 1:close - 1])
    return _dec_op(re.sub(r"\s*::\s*", "::", name)), _dec_op(params), _dec_op(quals), bool(colon)


class Definition(object):
    def __init__(self, qname, key, guards, text, file, line):
        self.qname, self.key, self.guards = qname, key, guards
        self.text, self.file, self.line = text, file, line

    def where(self):
        return "%s:%d" % (self.file, self.line)


def normalise(text):
    """Collapse whitespace; preprocessor lines stay on their own line."""
    parts = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#") or (parts and parts[-1].startswith("#")):
            parts.append(_ws(s))
        elif parts:
            parts[-1] += " " + _ws(s)
        else:
            parts.append(_ws(s))
    return "\n".join(parts)


def _apply_directive(guards, directive):
    m = re.match(r"#\s*(\w+)\s*(.*)", directive, re.S)
    if not m:
        return
    kind, rest = m.group(1), _ws(m.group(2).replace("\\\n", " "))
    if kind in ("if", "ifdef", "ifndef"):
        guards.append("#%s %s" % (kind, rest))
    elif kind in ("elif", "else", "elifdef", "elifndef") and guards:
        guards[-1] += " | #%s %s" % (kind, rest)
    elif kind == "endif" and guards:
        guards.pop()


def extract(src, filename="<src>"):
    text = strip_comments(src.replace("\r\n", "\n").replace("\r", "\n"))
    n = len(text)
    i = 0
    scopes = []  # namespace names; "" for anonymous, None for extern "C"
    guards = []
    defs = []
    hdr_start = None
    hdr_guards = ()
    while i < n:
        c = text[i]
        if c in " \t\n\f\v":
            i += 1
            continue
        if c == "#" and _at_line_start(text, i):
            end = _directive_end(text, i)
            _apply_directive(guards, text[i:end])
            i = end
            continue
        if c == ";":
            hdr_start = None
            i += 1
            continue
        if c == "}":
            if scopes:
                scopes.pop()
            hdr_start = None
            i += 1
            continue
        if hdr_start is None:
            hdr_start, hdr_guards = i, tuple(guards)
        if c == '"' or c == "'":
            end = _literal_end(text, i)
            i = i + 1 if end is None else end
        elif c == "(":
            i = _match(text, i, "(", ")")
            h = text[hdr_start:i]
            if re.fullmatch(r"[A-Z][A-Z0-9_]*\s*\(.*\)", h, re.S) \
                    and _match(h, h.index("("), "(", ")") == len(h):
                j = i
                while j < n and text[j] in " \t\n":
                    j += 1
                if j >= n or text[j] not in "{:;,":
                    hdr_start = None  # statement-like macro without semicolon
        elif c == "{":
            h = text[hdr_start:i]
            m = re.fullmatch(r"(?:inline\s+)?namespace\b\s*([\w:]*)(?:\s*\[\[.*?\]\])?\s*", h, re.S)
            if m:
                scopes.append(m.group(1))
                hdr_start = None
                i += 1
                continue
            if re.fullmatch(r'extern\s+"[^"]*"\s*', h):
                scopes.append(None)
                hdr_start = None
                i += 1
                continue
            fn = parse_function(h)
            if fn and fn[3] and re.search(r"[\w>]\s*$", h):
                i = _match(text, i, "{", "}")  # brace-init inside a ctor initializer list
                continue
            end = _match(text, i, "{", "}")
            if fn:
                prefix = "".join((s or "(anon)") + "::" for s in scopes if s is not None)
                qname = prefix + fn[0]
                key = "%s(%s)%s" % (qname, fn[1], (" " + fn[2]) if fn[2] else "")
                defs.append(Definition(qname, key, hdr_guards,
                                       normalise(text[hdr_start:end]), filename,
                                       _line(text, hdr_start)))
                hdr_start = None
            i = end
        else:
            i += 1
    if scopes:
        raise ValueError("%s: unbalanced namespace scope" % filename)
    return defs


# ----------------------------------------------------------------- files

def collect_files(paths, exts):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, names in os.walk(p):
                for nm in sorted(names):
                    if os.path.splitext(nm)[1].lower() in exts:
                        files.append(os.path.join(root, nm))
        else:
            files.append(p)
    return files


def extract_files(paths, exts=(".cpp",)):
    defs = []
    for f in collect_files(paths, exts):
        with open(f, "r", encoding="utf-8-sig", errors="replace", newline="") as fh:
            defs.extend(extract(fh.read(), f))
    return defs


# ----------------------------------------------------------------- compare

class Allow(object):
    def __init__(self, changed=(), new=(), new_files=()):
        self.changed, self.new, self.new_files = set(changed), set(new), list(new_files)
        self.used = set()

    def _hit(self, kind, names, d):
        for nm in names:
            if nm == d.key or nm == d.qname:
                self.used.add((kind, nm))
                return True
        return False

    def changed_ok(self, d):
        return self._hit("changed", self.changed, d)

    def new_ok(self, d):
        if self._hit("new", self.new, d):
            return True
        for pat in self.new_files:
            if fnmatch.fnmatch(os.path.basename(d.file), pat):
                self.used.add(("new-file", pat))
                return True
        return False

    def unused(self):
        entries = ([("changed", x) for x in self.changed] + [("new", x) for x in self.new]
                   + [("new-file", x) for x in self.new_files])
        return sorted(e for e in entries if e not in self.used)


class Report(object):
    def __init__(self):
        self.missing, self.duplicated, self.changed, self.unexpected = [], [], [], []
        self.allowed_changed, self.allowed_new = [], []
        self.used, self.unused = [], []

    def ok(self, strict_allow=False):
        bad = self.missing or self.duplicated or self.changed or self.unexpected
        return not bad and not (strict_allow and self.unused)


def _split_for_diff(text):
    return re.sub(r"([;{}])\s", r"\1\n", text).split("\n")


def _diff(a, b):
    lines = list(difflib.unified_diff(_split_for_diff(a.text), _split_for_diff(b.text), "baseline", "new",
                                      lineterm="", n=1))
    if a.guards != b.guards:
        lines.insert(0, "guards: %s -> %s" % (list(a.guards), list(b.guards)))
    if len(lines) > 40:
        lines = lines[:40] + ["... (diff truncated)"]
    return lines


def compare(base_defs, new_defs, allow=None):
    allow = allow or Allow()
    rep = Report()
    bg, ng = OrderedDict(), OrderedDict()
    for d in base_defs:
        bg.setdefault(d.key, []).append(d)
    for d in new_defs:
        ng.setdefault(d.key, []).append(d)
    for key, B in bg.items():
        N = list(ng.get(key, []))
        if len(B) == 1:
            if not N:
                rep.missing.append(B[0])
            elif len(N) > 1:
                rep.duplicated.append((B[0], N))
            else:
                _check_pair(B[0], N[0], allow, rep)
            continue
        for b in B:  # guard variants / repeated keys: pair by guards
            n = next((x for x in N if x.guards == b.guards), None)
            if n is None:
                rep.missing.append(b)
            else:
                N.remove(n)
                _check_pair(b, n, allow, rep)
        for n in N:
            _new(n, allow, rep)
    for key, N in ng.items():
        if key not in bg:
            for n in N:
                _new(n, allow, rep)
    rep.unused = allow.unused()
    rep.used = sorted(allow.used)
    return rep


def _check_pair(b, n, allow, rep):
    if b.text == n.text and b.guards == n.guards:
        return
    if allow.changed_ok(n):
        rep.allowed_changed.append((b, n))
    else:
        rep.changed.append((b, n))


def _new(n, allow, rep):
    if allow.new_ok(n):
        rep.allowed_new.append(n)
    else:
        rep.unexpected.append(n)


def format_report(rep, n_base, n_new, strict_allow=False):
    out = ["baseline definitions: %d, new definitions: %d" % (n_base, n_new)]
    out.append("MISSING (%d)" % len(rep.missing))
    out += ["  %s  [%s]" % (d.key, d.where()) for d in rep.missing]
    out.append("DUPLICATED (%d)" % len(rep.duplicated))
    for b, N in rep.duplicated:
        out.append("  %s  baseline %s; new: %s" % (b.key, b.where(), ", ".join(x.where() for x in N)))
    out.append("CHANGED (%d)" % len(rep.changed))
    for b, n in rep.changed:
        out.append("  %s  baseline %s -> new %s" % (b.key, b.where(), n.where()))
        out += ["    " + ln for ln in _diff(b, n)]
    out.append("UNEXPECTED NEW (%d)" % len(rep.unexpected))
    out += ["  %s  [%s]" % (d.key, d.where()) for d in rep.unexpected]
    out.append("ALLOWED, USED: %d changed, %d new" % (len(rep.allowed_changed), len(rep.allowed_new)))
    for b, n in rep.allowed_changed:
        out.append("  changed: %s  [%s]" % (n.key, n.where()))
        out += ["    " + ln for ln in _diff(b, n)]
    out += ["  new: %s  [%s]" % (d.key, d.where()) for d in rep.allowed_new]
    out.append("ALLOWLIST ENTRIES NEVER USED (%d)%s" % (
        len(rep.unused), " - fails (--strict-allow)" if strict_allow else " - warning"))
    out += ["  %s: %s" % e for e in rep.unused]
    out.append("RESULT: " + ("PASS" if rep.ok(strict_allow) else "FAIL"))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", nargs="+", required=True, help="baseline dir(s) or file(s)")
    ap.add_argument("--new", nargs="+", required=True, help="new files or dirs")
    ap.add_argument("--allow-changed", action="append", default=[], metavar="NAME")
    ap.add_argument("--allow-new", action="append", default=[], metavar="NAME")
    ap.add_argument("--allow-new-file", action="append", default=[], metavar="GLOB",
                    help="definitions found in files matching GLOB (basename) may be new")
    ap.add_argument("--strict-allow", action="store_true", help="fail on never-used allowlist entries")
    ap.add_argument("--ext", nargs="+", default=[".cpp"], help="extensions scanned in directories")
    ap.add_argument("--list", action="store_true", help="print per-file definition counts")
    a = ap.parse_args(argv)
    exts = tuple(e.lower() if e.startswith(".") else "." + e.lower() for e in a.ext)
    try:
        base = extract_files(a.baseline, exts)
        new = extract_files(a.new, exts)
    except ValueError as e:
        print("PARSE ERROR: %s" % e)
        return 2
    if a.list:
        for label, defs in (("baseline", base), ("new", new)):
            counts = defaultdict(int)
            for d in defs:
                counts[d.file] += 1
            for f, c in counts.items():
                print("%s %s: %d definitions" % (label, f, c))
    rep = compare(base, new, Allow(a.allow_changed, a.allow_new, a.allow_new_file))
    print(format_report(rep, len(base), len(new), a.strict_allow))
    return 0 if rep.ok(a.strict_allow) else 1


if __name__ == "__main__":
    sys.exit(main())
