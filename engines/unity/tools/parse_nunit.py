#!/usr/bin/env python3
"""Summarize a Unity Test Framework result file (NUnit 3 XML) and set an exit code.

Unity writes NUnit 3 XML from `unity test --output`, from batch mode `-testResults <file>`, and
from the Test Runner window. The root is <test-run> with totals; every test is a <test-case>
with result Passed | Failed | Skipped | Inconclusive, and a failure carries
<failure><message/><stack-trace/></failure>. Format reference:
https://docs.nunit.org/articles/nunit/technical-notes/usage/Test-Result-XML-Format.html

Usage:
  python parse_nunit.py results.xml
  python parse_nunit.py results.xml --json            # machine-readable summary on stdout
  python parse_nunit.py results.xml --list            # every test with its result
  python parse_nunit.py results.xml --min-tests 1     # a run that matched nothing is a failure

Exit codes:
  0  every executed test passed and at least --min-tests ran
  1  at least one test failed (Failed, or Inconclusive with --strict)
  2  file missing, unreadable or not NUnit 3 XML (no verdict: the run never finished)
  3  fewer than --min-tests tests ran (wrong --filter, wrong assembly, compile error)

Skipped tests (`[Ignore]`, platform excluded) never fail the run but are listed, because a test
that silently stopped running is not evidence (kit test policy).
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET


def text_of(node: ET.Element | None, tag: str) -> str:
    if node is None:
        return ""
    child = node.find(tag)
    return (child.text or "").strip() if child is not None else ""


def parse(path: str) -> dict:
    root = ET.parse(path).getroot()
    if root.tag != "test-run":
        raise ValueError(f"root element is <{root.tag}>, expected <test-run> (NUnit 3)")
    cases = []
    for tc in root.iter("test-case"):
        failure = tc.find("failure")
        reason = tc.find("reason")
        cases.append({
            "name": tc.get("fullname") or tc.get("name") or "?",
            "result": tc.get("result", "?"),
            "label": tc.get("label", ""),
            "duration": float(tc.get("duration", "0") or 0),
            "message": text_of(failure, "message") or text_of(reason, "message"),
            "stack": text_of(failure, "stack-trace"),
        })
    counts = {k: sum(1 for c in cases if c["result"] == k)
              for k in ("Passed", "Failed", "Skipped", "Inconclusive")}
    return {
        "file": path,
        "run_result": root.get("result", "?"),
        "total": len(cases),
        "counts": counts,
        "duration": float(root.get("duration", "0") or 0),
        "start": root.get("start-time", ""),
        "cases": cases,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xml", help="NUnit 3 result file")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON")
    ap.add_argument("--list", action="store_true", help="print every test, not only problems")
    ap.add_argument("--min-tests", type=int, default=1,
                    help="minimum executed (non-skipped) tests, default 1")
    ap.add_argument("--strict", action="store_true", help="Inconclusive counts as failed")
    a = ap.parse_args()

    try:
        s = parse(a.xml)
    except (OSError, ET.ParseError, ValueError) as e:
        print(f"NO VERDICT: cannot read {a.xml}: {e}", file=sys.stderr)
        return 2

    c = s["counts"]
    failed = c["Failed"] + (c["Inconclusive"] if a.strict else 0)
    executed = s["total"] - c["Skipped"]
    if failed:
        verdict, code = "FAILED", 1
    elif executed < a.min_tests:
        verdict, code = f"TOO FEW TESTS ({executed} < {a.min_tests})", 3
    else:
        verdict, code = "PASSED", 0
    s["verdict"] = verdict

    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return code

    print(f"{verdict}: {c['Passed']} passed, {c['Failed']} failed, {c['Skipped']} skipped, "
          f"{c['Inconclusive']} inconclusive, {s['total']} total, {s['duration']:.2f}s "
          f"({s['file']})")
    for case in s["cases"]:
        problem = case["result"] != "Passed"
        if not (problem or a.list):
            continue
        label = f" [{case['label']}]" if case["label"] else ""
        print(f"  {case['result']}{label}: {case['name']}")
        if problem and case["message"]:
            for line in case["message"].splitlines()[:6]:
                print(f"      {line}")
        if case["result"] == "Failed" and case["stack"]:
            for line in case["stack"].splitlines()[:3]:
                print(f"      {line.strip()}")
    return code


if __name__ == "__main__":
    sys.exit(main())
