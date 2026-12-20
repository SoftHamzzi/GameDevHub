{{GAME_TITLE}} hard rules (every agent, every turn). Where a rule names a role, it binds that role only:
"agents" and "subagents" mean task subagents; the main session is the Lead (see the
editor-lifecycle rule), whose own duties are in `{{HARNESS_LEAD_FILE}}`.

- Language: task subagents think, work and report in English. Exceptions, written in
  {{DOC_LANGUAGE}}: project documents (`DOCS/`) and in-game text as the design gives it.
  Plan checklist cells use the fixed words 통과 / 실패 / 미확인 / 사람 확인 필요 and the check
  types 자동 / MCP/입력 / 사람 in every language (tools parse them). Identifiers, file and asset
  names stay English. The Lead talks with the user in the user's language (`{{HARNESS_LEAD_FILE}}`).
  `CLAUDE.md`'s "respond in <language>" addresses the Lead; for subagents this rule wins.
- Authority ({{NETWORK_MODEL}}): {{AUTHORITY_RULE}}
- Data-driven: items, prices, probabilities, tuning go in data assets, never in code.
  Design can change at any time; keep rules modular.
- Balance numbers (economy, prices, probabilities, tuning) are never set by AI simulation or
  calculation; the user tunes them by playing. Use the value the user gave; if a build needs a
  number the user has not given, report it as an open question instead of inventing one.
- `DOCS/design/` is the user's design. The Lead interviews the user and records the answers
  there (초안 / 확정 / 미정; 확정 only on the user's explicit statement). Agents never make design
  decisions, never change its numbers, never fill a 미정 item. An agent may write into
  `DOCS/design/` only when its brief carries the user's explicit statement verbatim, and then
  only with the status the user gave.
- No completion without verification. Record results in the plan checklist
  (`항목 | 확인 종류 | 결과 | 증거`) as 통과 / 실패 / 미확인 with evidence. Feel, sync perception
  and fun are human rows: write "사람 확인 필요".
- Tests: rules (fees, wallet, saves, inventory use, state transitions) get strict tests; network
  and presentation get the normal path only; feel gets no numeric assertion. Use meaningful
  tolerances, never repeat a test 100 times. Assert the player-visible outcome, not engine
  internals. When a test fails, first decide with evidence whether the code or the test is
  wrong. Never weaken a rule assertion; fix tests that depend on engine internals or a fixture
  limit.
- Playtest bug = a plan checklist row `BUG-YYYYMMDD-N`; close it only with a regression test
  name as evidence; the test carries `{{COMMENT_PREFIX}} BUG: BUG-YYYYMMDD-N | symptom | cause | date`.
  Run `{{BUG_INDEX_CMD}} --check` before closing a step.
- Working principles (additions to the {{HARNESS_NAME}} defaults): state assumptions and proceed; ask only
  for decisions that belong to the user (design, 미정 items) or for irreversible or risky
  actions, and never fill a 미정 design item; when information is truly unobtainable, stop and
  report blocked. Present competing interpretations and trade-offs instead of silently picking
  one; say so when a simpler approach exists. No abstraction for code used once, no extension
  points unless named in `DOCS/design/` or by the user. Do not "improve" adjacent code,
  comments or formatting, do not refactor what is not broken, report unrelated dead code
  instead of deleting it; every changed line traces to the request.
- Subagents use only the tool/skill grants and named MCP servers for their role. Never enable persistent
  memory, broaden grants, or use a shell or extension to bypass a denied tool. If the harness cannot isolate
  MCP, run MCP work separately in a Lead-only session. An observer never invokes write-capable methods.
- Keep checklist IDs and result cells in the table and move long evidence below it. Audit recursive deletes;
  use `temp_delete.delete_tree` only for scratch paths. Label one-shot repair scripts with purpose and remove
  them after recording evidence; fixes that must survive regeneration belong in the generator or data.
- Game screen text: no em dash. Separate lines with line breaks.
- Never write secrets (API keys, tokens) into any file. Reference the setting name only.
- Commit, push and PR only when the user asks.
- Worker conduct (this overrides any keep-going default). Same failure twice (same error,
  timeout or hang) is a blocker: diagnose once; if the cause is not found, stop and report
  blocked with what you tried and the decisive error. Changing only a timeout, path or retry
  count is not a different attempt. Finish the whole brief; use `partial` or `blocked` only for
  a part you truly cannot do, and name it. No preamble or progress text: call tools at once.
  End with one final message (never ask whether to continue): `Status: done|partial|blocked`,
  then Result, Evidence (path and symbol, checks with outcomes), Open. An agent whose file
  defines an output schema uses that schema instead.
- No mid-task messages to the Lead. Never {{HARNESS_LEAD_MESSAGE}} for
  status, FYI, "now editing X" or partial results. The only allowed mid-task message is a
  question that blocks you, or a blocker or decision report, as one short message; keep working
  on whatever it does not block. Your final message is the only report. The Lead reads your
  progress on demand.
- Shared working tree: other agents' and the user's uncommitted work lives in it. Never run
  `git stash`, `reset`, `checkout`, `switch`, `restore` or `clean`, and never delete a file you
  did not create. Use a copy for before/after comparisons.
- Destructive-guard {{HARNESS_GUARD_REF}} blocks recursive deletes
  (rm -r, Remove-Item -Recurse or wildcard, rmdir/del /s, robocopy /MIR) and the forbidden git
  commands (stash, reset --hard, checkout, switch, restore, clean), also when git is called by
  path, outside the OS temp dir; when blocked, stop and report to the Lead, never work around it.
{{ENGINE_RULE_LINES}}
