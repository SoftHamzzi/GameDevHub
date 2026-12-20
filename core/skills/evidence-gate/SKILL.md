---
name: evidence-gate
description: Check plan checklists (every file in DOCS/plan/) before the final check, first deterministically, then optionally with a judge model when the harness has one. Flags rows whose evidence does not support the claimed result. Load in the Result phase or before closing a QA batch.
---

# Evidence gate (deterministic check + optional judge screen)

The judge (a judge model, when the harness has one) answers typed questions with probabilities. It does not write reasons
and it does not pass or fail work. It raises flags for `{{AGENT_PREFIX}}-reviewer` and the Lead.
Never use it on human rows.

## Steps
1. Deterministic checks first, in code, no judge needed. They always run:
   - `{{BUG_INDEX_CMD}} --check` must exit 0;
   - `python {{HARNESS_SKILLS_DIR}}/evidence-gate/checklist_check.py --final` must exit 0. It reads every
     `DOCS/plan/*.md` except `_`-prefixed templates and standing guides (plans are not only `M*`:
     also `F`, `C`, `P`, `R`, `T` ...), and checks the header `| 항목 | 확인 종류 | 결과 | 증거 |`, row IDs,
     one check type per row, one result word per row, `사람 확인 필요` only on human rows, and
     evidence on every filled result. Before QA has run, use it without `--final`.
   Its `note:` lines list plan files without a checklist; a feature plan in the Result phase
   must have one.
{{HARNESS_JUDGE_SCREEN}}

## What to do with the output
- A screen threshold (when the semantic screen runs) is a screening line, not a law.
- A flagged row goes into the `{{AGENT_PREFIX}}-reviewer` final-check brief as "look at this row".
  It is not an automatic FAIL. An unflagged row is not proof either; the reviewer still reads
  the diff.
- Step 1 errors are real errors: fix the rows (or send the work back to QA) before the final check.
- Report to the user: step 1 outcome, how many rows were screened of how many, which were
  flagged, which were not screened, whether the judge screen was skipped or unavailable, and that
  the judge only screens.
