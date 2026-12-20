---
name: game-workflow
description: {{GAME_TITLE}} game production workflow (Design, Plan, Review, Implement, QA, Result) with brief and checklist templates. Load when starting or resuming a feature or milestone, writing a plan, or briefing agents.
---

# Game production workflow ({{GAME_TITLE}}, {{ENGINE}})

Progress is read from its sources: design state from the 초안/확정/미정 marks in `DOCS/design/`,
implementation state from the checklist result column in `DOCS/plan/`, build state by building.
`DOCS/STATUS.md` keeps only open user questions, pending human checks, running work and
uncommitted batches, as a task board the user watches (contract and 100-line cap:
`CLAUDE.md` 「Session start」, checked by `{{STATUS_CHECK_CMD}} --check`): `##` lanes,
`- [ ] short title (YYYY-MM-DD)` cards with at most 2 note lines and a link. Closed cards are
checked and moved to 「완료」, which is emptied at commit (after the `{{skill:game-dream}}` pass).
Phases run in order per selected scope; a later phase waits for its prerequisites.
Independent scopes may proceed, including other parts of the same feature.

## 1. Design (기획), owner: user, `DOCS/design/`
- Interview the user about rules, numbers and edge cases required by the selected scope.
  Only the user's explicit statement makes those items 확정; unrelated questions remain open.
- Questions are numbered lines in chat. Offer options with trade-offs. Never decide.
- Write each answer into `DOCS/design/` (index `README.md`) the moment it is given, marked
  초안, 확정 or 미정. Only the user's explicit statement makes 확정. (The Lead writes these
  records itself; `writer` only edits or translates.)
- Balance numbers (economy, prices, probabilities, tuning) are the user's: they are set by
  playing, never by an AI simulation. If the plan needs one the user has not given, ask.

## 2. Plan (설계), owner: Lead, `DOCS/plan/<ID>_<name>.md`
- ID prefixes: `M` milestone, `F` feature, `C` content/art, `P` performance, `R` refactor,
  `T` fix/tune; `_` templates and standing guides (tools skip them). Copy `DOCS/plan/_template.md`.
- Plan and implement only a bounded scope whose required design items are 확정. New design
  questions pause that scope and its dependents, not independent work. Record the user's answer
  and update affected plans and checklist rows before resuming; never invent the answer.
- Cover: classes/scripts and their responsibilities, server authority and replication (if the
  game is networked), data asset layout, acceptance checklist.
- Checklist table columns, exactly: `| 항목 | 확인 종류 | 결과 | 증거 |`.
  - 항목 starts with the row ID `<PLANID>-<NN>` (two digits) or `BUG-YYYYMMDD-N`.
  - 확인 종류 is exactly one of: `자동` (build, automated test, simulation log), `MCP/입력`
    (play session through the engine MCP, mouse and keyboard), `사람` (feel, sync perception,
    fun). A check that needs two kinds is split into two rows (`…a` 자동, `…b` 사람).
  - 결과 starts empty and later holds exactly one word: 통과 / 실패 / 미확인 / 사람 확인 필요.
    Notes go in 증거.
- Tier every check first (`CLAUDE.md` 「Tests」): rules strict, network/presentation normal path
  only, feel human only.
- Independent stages: record owned files and actual prerequisites in the existing stage table.
  - Use stage 0 only for the selected batch's needed shared contract or behavior-preserving split.
  - A contract does not supply unfinished behavior. Serialize real prerequisites; never add
    nonfunctional placeholders.
  - Give each shared file one owner; split files only when needed for this work.
  - Review fails hidden dependencies and ownership conflicts, not justified sequencing.

## 3. Review (검토)
- Brief `{{AGENT_PREFIX}}-reviewer` with the plan path and the design documents it touches.
  Resolve findings. At most two reviewer passes per scope; a third is not started. Unresolved
  blocking findings go to the user in the approval packet. No implementation before approval.
- Approval packet (tier `full`): one screen in the user's language: what changes for the player; rules or
  numbers still 미정 or Lead draft; triggers hit; module and file count; reviewer verdict and passes
  used. The user approves the packet; the plan file stays the source.

## 4. Implement (구현)
- One `{{AGENT_PREFIX}}-worker` per module; `heavy-worker` for root causes
  (replication, physics sync, crashes) and cross-module changes.
- Stay inside the approved plan; a needed deviation returns to phase 3.
- Done only when the Lead's build succeeds (`{{LEAD_BUILD_CMD}}`). Workers never build the
  editor; they report "not built".
- After the last worker of a non-trivial feature reports (not docs, copy, style or one-line
  changes), brief one fresh `{{AGENT_PREFIX}}-reviewer` for that feature: diff scope, acceptance
  criteria and the author's Evidence verbatim. Recheck only the fixes. Never wait for it; do
  other work.
- Before QA or a commit, the Lead checks the seams between features.

## 5. QA
- `{{AGENT_PREFIX}}-qa` runs the checklist in order: automated first, then the engine MCP in a
  play session ({{PLAYER_COUNT}} players, simulated latency where listed), then computer use
  only for what MCP cannot observe. Computer use is off by default (`computer.enabled: false`).
  When a QA batch has rows that need it, ask the user to type `/computer on` in the Lead session
  before dispatching `{{AGENT_PREFIX}}-qa`, and `/computer off` after. Without it, those rows
  stay 미확인 with the reason.
- Fill each row as checked: 통과 / 실패 / 미확인 plus evidence. Human rows get `사람 확인 필요`.
- Failure routes back: code bug to 4, plan flaw to 2, design problem to the user in 1.

## 6. Result (결과)
- Run `{{skill:evidence-gate}}` (deterministic check, then the optional judge screen; flags only).
- Brief `{{AGENT_PREFIX}}-reviewer` for the final check. The brief must say: "final check: fail
  if any non-human row has an empty result or a result without evidence; check every criterion
  changed during QA against a recorded user decision; run `{{BUG_INDEX_CMD}} --check`".
- Report to the user in the user's language, including the human rows awaiting a playtest.
  Commit only when asked.

## Rigor tiers
Details, triggers and the spike procedure: `core/workflow/six-phases.md` 「엄격도 등급」 and 「시험판」. Evidence:
`docs/lessons.md` L51, analysis `docs/rigor-analysis.md`.

| id | When (all must hold) | Path | Reviewer | User approval |
|---|---|---|---|---|
| `fix` | bug, typo, tool fix, comment, non-design doc, a value the user gave verbatim; behavior already 확정; one module; no trigger | 4, Lead build, 5 for the affected row, short 6; no plan file | gameplay code: one pass on the diff; otherwise none | none |
| `lite` | behavior fully covered by one 확정 design item; one module or at most about 5 files; no trigger; no 미정/초안 item | mini plan (one page: design item, owned files, authority line, 3-10 rows, data sources), 4, Lead build, 5, 6 | one combined pass over plan and diff; `ESCALATE: <trigger>` is blocking | none |
| `full` | any trigger, a design change, or doubt | phases 1-6 | plan review (two passes), per-feature check, final check | one-screen packet |
| `spike` | one question answered with throwaway code | plan file `<ID>_시험판_<name>.md`, code in `Spikes/<id>/`, cap one working day | question and exit criteria | question and cap, then the verdict |

Forced `full` triggers (any one; check by grep on the plan or diff): replicated state, server/client calls
or authority checks; physics or its threading, collision shapes; save format, session or room config;
economy and balance rules or any data-table schema; a 초안/미정 item or a rule or number not in a 확정
item; more than one module, more than about 5 files, a new subsystem or component, a signature used from
more than one module, a file owned by a running plan; the user says "정식".

The Lead picks one tier per change at intake and writes `등급: <id> (reason)` as the line after `상태:` in the
plan header (`status_check` reads `상태:` within the first 10 lines), or on the STATUS card for a plan-less `fix`.
The user may override up or down at any time; record it in the plan's change log.

QA by tier: `fix` runs the affected row plus a regression test for a bug (a screen capture if anything
player-visible changed); `lite` automates rule rows, tests presentation on the normal path only and has at
most 3 human rows (extra feel questions become one STATUS card); `full` runs the whole checklist, including
multi-player runs and simulated latency where the plan lists them; `spike` records a measurement or an
observation, no production checklist.

Escalation is upward only. `fix` goes to `lite` when the fix needs a second module or a new rule; `fix` or
`lite` goes to `full` when anyone (worker report, reviewer `ESCALATE:`, QA) finds a trigger. The Lead restarts
at the earliest missing phase (plan, plan review, packet); code already written stays as a draft inside the
plan scope and is reviewed again. A final-check FAIL does not lower the tier. Only an explicit user statement
lowers it. Default `full`; unclear means `full`. A playtest bug is at least `fix`, `lite` if the fix needs a
new rule, `full` if a trigger is hit.

Never changed by tier: the authority rule (server authority in a networked game), data-driven values, user-owned design and balance numbers,
통과/실패/미확인 with evidence (human rows `사람 확인 필요`), build before done, Lead-only editor lifecycle,
BUG regression tests and `{{BUG_INDEX_CMD}} --check`, tiered tests, the recorded user decision for any
criterion changed in QA.

## Spike
- Start: the Lead writes `DOCS/plan/<ID>_시험판_<name>.md` (about 40 lines): the one question; what the spike
  cannot prove (a local build cannot show networked feel); exit criteria as a number or yes/no; the time cap
  (default at most one working day); verdicts 계속 / 바꿈 / 버림. Header line `등급: spike`. The user approves
  the question and the cap.
- Code location: new spikes go to `Spikes/<id>/` (code and assets). An existing spike folder under another name
  stays where it is and is named in the plan as a recognised spike folder. Every new file carries
  `{{COMMENT_PREFIX}} SPIKE: <id> | <question> | expires YYYY-MM-DD`.
- Boundary: no production file includes or references any spike folder; spike code may use production code.
  The reviewer greps every recognised spike folder. Gameplay code edited outside the spike folders is not a
  spike: re-tier to `full`.
- Still holds: Lead-only build and editor; no design decisions (findings go to the user as options). A spike
  about replication or physics sync is built under the project's authority rule. It may skip that rule only when its
  question is a pure performance number and the spike plan says so.
- End: the user gives the verdict. Three 바꿈 in a row on one question force a 버림-or-redefine decision.
  Record question, result YES/NO/PARTIAL, measured values with build and hardware, next step.
- Promotion: never by moving or refactoring spike code. A 계속 verdict starts a new `lite` or `full` plan;
  production code is written fresh from the spike note, and the spike folder is deleted in the same change.
  버림: delete the folder, keep the note.

## Brief template (copy into the task `task` field; write it in English)
```
Goal: <one sentence>   Tier: <fix|lite|full|spike>
Scope: <files or modules you own>   Must not touch: <files other agents own>
Read first: CLAUDE.md, {{ENGINE_CODE_RULE}}, <plan path>, <design docs>
Constraints: <numbers come from the plan; never edit DOCS/design; never build, start or close the editor>
Done when: <the end state, not a list of checks or commands>   Report (in English): Status, Result, Evidence, Open
```
