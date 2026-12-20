---
name: game-dream
description: Use at commit time (when the user asks for a commit) and on request to consolidate DOCS/STATUS.md against plans, design, git and recent sessions. Read-only; outputs a proposed STATUS and a corrections table. Optional rules-audit mode.
---

# Dream: STATUS consolidation (read-only)

A separate pass reads the sources of truth, compares them with the working notes
(`DOCS/STATUS.md`) and proposes a cleaned version. It never applies it. The idea follows
Anthropic's "dreaming" memory consolidation: working notes drift, a fresh reader fixes them.

## When

- The user asks for a commit: run the dream first, apply it, then commit (see `{{HARNESS_LEAD_FILE}}`, 「STATUS upkeep」).
- The user asks for it, or asks to clean up STATUS.
- Never in the middle of a feature; the Lead's STATUS edits are not the dream's job.

## Who runs it

A `{{HARNESS_GENERIC_AGENT}}` agent (worker tier, not `writer`). One agent, one pass. The brief is short:
"Run `{{skill:game-dream}}` on `DOCS/STATUS.md`. Output to `{{HARNESS_SCRATCH}}dream-<YYYYMMDD>.md`."
Add `rules-audit` to the brief only when the user asked for it. Work in English; text that goes
into the proposed STATUS is in {{DOC_LANGUAGE}}.

## Hard limits

- Read-only. Never edit `DOCS/STATUS.md`, `DOCS/design/**`, `DOCS/plan/**`, rules, agent files or code.
  The only file written is `{{HARNESS_SCRATCH}}dream-<YYYYMMDD>.md`.
- Never decide design. A closed question is recorded in design by the Lead, not by this pass.
  When design lacks the answer, the card stays open and the corrections table says so.
- Never mark a human row (feel, sync, fun) as passed.
- Never invent evidence. A claim with no source stays as the card says, marked `[미확인]` in the table.
- Read `DOCS/STATUS.md` once at the start and write down the time. The Lead may edit it while you
  work; the proposal is a diff against that snapshot, and the report names the snapshot time.

## Ground truth (in this order of trust)

1. Plan headers and checklists: `DOCS/plan/*.md` (`상태:` line, result columns).
2. Design: `DOCS/design/*.md` (`README.md` index; 초안 / 확정 / 미정). `DOCS/design/_history/` is
   archive: read it only to follow a pointer line.
3. Repo state: `git status --short`, `git log --oneline -30` (call git by full path if bare `git`
   fails), `{{BUG_INDEX_CMD}}`.
4. Files the cards name (they must exist: `{{STATUS_CHECK_CMD}} --check`).
5. Recent sessions when a card's claim cannot be settled from 1-4: eval `archive` prelude
   (read `xd://eval/archive` first; search the card's agent name or question number). A session
   transcript confirms what happened, not what is true now.

## Checks per card

| Check | Look at |
|---|---|
| Still open? | plan result column or `상태:`, `git log` for a commit that finished it |
| Facts correct? | numbers, file names, test names against the plan and the named file |
| Closed question recorded? | the answer is in `DOCS/design/` (grep the question number and topic); if not, say "not yet recorded" |
| Stale running claims | "running", "writing", "in review" lines naming an agent: is it still a live peer ({{HARNESS_AGENT_LIVENESS}})? A finished agent's card is stale |
| Stale details | versions, agent names, line numbers (`File:123`) that no longer match; commit hashes missing from `git log` |
| Duplicates | two cards on one topic; a card that restates the plan header; a note that repeats another card |
| Right lane? | question waiting for the user -> 질문; user must play or look -> 사람 확인; work or next build -> 진행; later or reference -> 나중·참고; uncommitted batch or unpushed commits -> 커밋 대기; finished this batch -> 완료 |
| Size | detail beyond one title and two short notes belongs in the plan or design; the card keeps a link |

Do not copy plan or design content into STATUS. State lives there; STATUS points to it.

## STATUS contract (the proposal must pass `{{STATUS_CHECK_CMD}} --check`)

`# STATUS`, one short header paragraph, then `##` lanes in this order:
`답을 기다리는 질문`, `사람 확인 (플레이 또는 렌더)`, `진행 중과 다음 빌드`, `나중·참고`, `커밋 대기`, `완료`.
A card is `- [ ] <short title> (YYYY-MM-DD)` (`- [x]` in 완료) with at most 2 indented note lines.
Cards in the first three lanes carry an existing repo path, plan or design reference. Whole file at
most 100 lines. 완료 is emptied at commit (the proposal for a commit has an empty 완료 lane).
Board viewers render `##` as lanes, `- [ ]` as cards, indented lines as notes: keep that syntax.
(If the project changed the lane names or limits in `status_check.json`, those are the contract.)

When more than 100 lines are needed, the surplus is not dropped silently: the corrections table
lists every removed card with where its detail lives (plan, design, or "nowhere: ask the Lead").

## Output

Write one file, `{{HARNESS_SCRATCH}}dream-<YYYYMMDD>.md`, in this order:

1. Header: snapshot time of STATUS, git HEAD, sources read.
2. `## Proposed STATUS`: one fenced ```markdown block holding the full file, starting `# STATUS`.
3. `## Corrections`: a table `| Card | Problem | Evidence | Fix |`. Evidence is a path (with line or
   section) or a git hash. One row per card changed, removed, moved or merged; rows for cards
   kept as-is are not needed.
4. `## Check`: the output of `{{STATUS_CHECK_CMD}} --check --fence <copy>`
   run on the dream file (copy it to a temp path first; the script cannot open `{{HARNESS_SCRATCH}}`).
   Zero violations is required. If a violation cannot be fixed without losing information, say which
   and why.
5. `## Open for the Lead`: cards that need the user, design gaps found, anything not verifiable.

The final message is two lines: the path of the file and the violation count.

## Rules-audit mode (only when the brief says `rules-audit`)

{{HARNESS_RULES_AUDIT_SOURCES}}
a list for the user with the file and line of each

- duplicate (same text, same reader: safe to merge; different readers: keep, say why),
- contradiction,
- stale line (a path, agent, version or file that no longer exists).

Never edit a rules file.
