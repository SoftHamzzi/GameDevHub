---
name: playtest-bug
description: How a {{GAME_TITLE}} playtest bug is recorded and closed (plan checklist row, regression test, BUG tag, bug_index.py). Load when the user reports a bug from playtesting or when closing a BUG row.
---

# Playtest bugs

1. Every playtest bug becomes a row in the current plan's acceptance checklist (any file in
   `DOCS/plan/`). The item text starts with `BUG-YYYYMMDD-N` (date the user reported it, N counts
   from 1 that day), then the symptom. Check type, result and evidence columns like any row
   (`항목 | 확인 종류 | 결과 | 증거`).
2. The result may be `통과` only if the evidence names a regression test. Not reproduced: `미확인`.
3. The test carries one line right above its registration or definition:
   `{{COMMENT_PREFIX}} BUG: BUG-YYYYMMDD-N | symptom | root cause | YYYY-MM-DD`
   A second test for the same bug may use `{{COMMENT_PREFIX}} BUG: BUG-YYYYMMDD-N | (same bug, other path)`.
4. `{{BUG_INDEX_CMD}}` lists the tags. `--check` exits non-zero if a `통과` row has no tagged
   test, a tag has no plan row, one id sits on two rows, or two tags with one id describe
   different symptoms. Run it before closing a step.
5. Lead flow: write the row, brief `heavy-worker` (cause) or
   `{{AGENT_PREFIX}}-worker` (fix plus regression test), build once (Lead), `{{AGENT_PREFIX}}-qa`
   runs the test, `{{AGENT_PREFIX}}-reviewer` checks the row. File names stay English.
