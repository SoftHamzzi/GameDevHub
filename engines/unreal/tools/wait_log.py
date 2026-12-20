#!/usr/bin/env python3
"""Wait for a pattern in the Unreal project log, counting only what was written after a saved byte offset.

  python wait_log.py <end-regex> [fail-regex] [timeout-seconds] [--project DIR] [--log FILE] [--qa-dir DIR] [--show REGEX]

Typical use: the Lead rebuilds with `rebuild_editor.ps1 -QaDir <UE project>/Saved/QA`, which writes the log length to
<qa-dir>/log_offset.txt. Start a run (an automation test, a console scenario), then wait for its last log line:
  python wait_log.py "Test Completed\\. Result=\\{(Success|Fail)" "Fatal error|Assertion failed" 120

Behaviour:
  - Reads <log> from the byte offset in <qa-dir>/log_offset.txt (0 when the file is missing).
  - Polls once a second until <end-regex> matches (exit 0), <fail-regex> matches (exit 1), or the timeout passes (exit 2;
    default 90 s). A fail-regex is optional; give a number as the second argument to set only the timeout.
  - Prints the lines that match --show (default: the end and fail patterns), writes the whole new slice to
    <qa-dir>/seg_<timestamp>.log (printed as SEGMENT=...), and saves the new end of the log as the next offset, so the
    next call sees only newer lines.
  - If the log is shorter than the saved offset (the editor restarted and rotated it) the offset restarts at 0.
Defaults: --project = current directory (the folder that holds Saved/), --log = the newest Saved/Logs/*.log that is not a
backup, --qa-dir = <project>/Saved/QA.
"""
import argparse
import re
import sys
import time
from pathlib import Path


def newest_log(logs_dir):
    logs = [p for p in logs_dir.glob("*.log") if "-backup-" not in p.name]
    return max(logs, key=lambda p: p.stat().st_mtime) if logs else None


def read_from(path, offset):
    size = path.stat().st_size
    if size < offset:
        offset = 0
    with open(path, "rb") as f:
        f.seek(offset)
        return offset, f.read().decode("utf-8", "replace"), size


def main(argv=None):
    ap = argparse.ArgumentParser(description="Wait for a regex in the project log after a saved offset.")
    ap.add_argument("end_regex")
    ap.add_argument("rest", nargs="*", help="[fail-regex] [timeout-seconds]")
    ap.add_argument("--project", default=".")
    ap.add_argument("--log")
    ap.add_argument("--qa-dir")
    ap.add_argument("--show", help="regex of lines to print (default: end and fail patterns)")
    args = ap.parse_args(argv)

    fail_regex, timeout = None, 90.0
    for item in args.rest:
        try:
            timeout = float(item)
        except ValueError:
            if fail_regex is not None:
                print("error: more than one fail-regex", file=sys.stderr)
                return 3
            fail_regex = item
    project = Path(args.project).resolve()
    qa_dir = Path(args.qa_dir) if args.qa_dir else project / "Saved" / "QA"
    log = Path(args.log) if args.log else newest_log(project / "Saved" / "Logs")
    if not log or not log.is_file():
        print(f"error: no log found (looked in {project / 'Saved' / 'Logs'})", file=sys.stderr)
        return 3
    offset_file = qa_dir / "log_offset.txt"
    try:
        offset = int(offset_file.read_text().strip() or 0)
    except (OSError, ValueError):
        offset = 0

    end_re = re.compile(args.end_regex)
    fail_re = re.compile(fail_regex) if fail_regex else None
    show_re = re.compile(args.show) if args.show else re.compile("|".join(filter(None, [args.end_regex, fail_regex])))
    deadline = time.time() + timeout
    code = 2
    while True:
        offset_used, text, size = read_from(log, offset)
        if end_re.search(text):
            code = 0
            break
        if fail_re and fail_re.search(text):
            code = 1
            break
        if time.time() >= deadline:
            break
        time.sleep(1)

    for line in text.splitlines():
        if show_re.search(line):
            print(line)
    qa_dir.mkdir(parents=True, exist_ok=True)
    segment = qa_dir / f"seg_{int(time.time())}.log"
    segment.write_text(text, encoding="utf-8")
    offset_file.write_text(str(size))
    print("SEGMENT=" + str(segment))
    print({0: "RESULT=matched", 1: "RESULT=failed (fail-regex)", 2: f"RESULT=timeout after {timeout:.0f} s"}[code])
    return code


if __name__ == "__main__":
    sys.exit(main())
