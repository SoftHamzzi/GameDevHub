# omp harness blocks

Fills the `{{HARNESS_*}}` slots of `core/` and `templates/project/` for omp. Format: `engines/README.md` §3
(text between `<!-- NAME:BEGIN -->` and `<!-- NAME:END -->` goes in verbatim). Slot meanings and which may be empty:
`harness/README.md` §4. `harness/omp/install.py` and the BOOTSTRAP run blocks read this file.

## HARNESS_NAME

Harness name in running text.

<!-- HARNESS_NAME:BEGIN -->
omp
<!-- HARNESS_NAME:END -->

## HARNESS_LEAD_FILE

Path of the Lead instruction file (rendered from core/rules/lead.md).

<!-- HARNESS_LEAD_FILE:BEGIN -->
.omp/AGENTS.md
<!-- HARNESS_LEAD_FILE:END -->

## HARNESS_SHARED_RULES_FILE

Path of the shared rules file every agent receives (core/rules/shared.md).

<!-- HARNESS_SHARED_RULES_FILE:BEGIN -->
.omp/RULES.md
<!-- HARNESS_SHARED_RULES_FILE:END -->

## HARNESS_USER_PREFS_FILE

Path of the user-level preference file (core/rules/user.md section 2).

<!-- HARNESS_USER_PREFS_FILE:BEGIN -->
~/.omp/agent/AGENTS.md
<!-- HARNESS_USER_PREFS_FILE:END -->

## HARNESS_USER_PREFS_REACH

Line(s) after "Install to: ..." in the user preferences (core/rules/user.md): which sessions get that file.

<!-- HARNESS_USER_PREFS_REACH:BEGIN -->
Main sessions in EVERY project get this file; task subagents do not.
<!-- HARNESS_USER_PREFS_REACH:END -->

## HARNESS_SKILLS_DIR

Project skill folder, repo-relative.

<!-- HARNESS_SKILLS_DIR:BEGIN -->
.omp/skills
<!-- HARNESS_SKILLS_DIR:END -->

## HARNESS_AGENTS_DIR

Project agent folder, repo-relative.

<!-- HARNESS_AGENTS_DIR:BEGIN -->
.omp/agents
<!-- HARNESS_AGENTS_DIR:END -->

## HARNESS_LEAD_MESSAGE

Phrase after "Never" in shared.md: the way an agent messages the Lead mid-task.

<!-- HARNESS_LEAD_MESSAGE:BEGIN -->
`write agent://<id>` (including `?progress`)
<!-- HARNESS_LEAD_MESSAGE:END -->

## HARNESS_MESSAGE_AGENT

How the Lead sends a message to a running agent (inside backticks in core).

<!-- HARNESS_MESSAGE_AGENT:BEGIN -->
write agent://<id>
<!-- HARNESS_MESSAGE_AGENT:END -->

## HARNESS_GUARD_REF

Phrase after "Destructive-guard" in shared.md naming the installed guard.

<!-- HARNESS_GUARD_REF:BEGIN -->
extension (`.omp/extensions/destructive-guard.ts`)
<!-- HARNESS_GUARD_REF:END -->

## HARNESS_PACK_SKILL_READ

How blender-modeler reads a hidden Blender pack skill (inside backticks).

<!-- HARNESS_PACK_SKILL_READ:BEGIN -->
read skill://blender-<name>
<!-- HARNESS_PACK_SKILL_READ:END -->

## HARNESS_RULES_REF

Where the project rules live, for the user-level escalation role.

<!-- HARNESS_RULES_REF:BEGIN -->
RULES.md, rule:// files
<!-- HARNESS_RULES_REF:END -->

## HARNESS_MCP_RECONNECT

Command the Lead uses to reconnect MCP servers (inside backticks).

<!-- HARNESS_MCP_RECONNECT:BEGIN -->
/mcp reload
<!-- HARNESS_MCP_RECONNECT:END -->

## HARNESS_MCP_AFTER_RESTART

Lines appended to the Unreal Lead lifecycle line about `unreal-mcp`: what happens after an MCP server process
restarts (editor relaunch) and when to ask the user to reconnect. Indented two spaces (continues a list item).

<!-- HARNESS_MCP_AFTER_RESTART:BEGIN -->
  The user does not need `/mcp reload`: omp reconnects on that call (checked against omp v18.18.2 source,
  `mcp/tool-bridge.ts`, `mcp/manager.ts`; recheck after an omp upgrade). Never make more than 5 calls in
  30 s while the editor is down (the reconnect circuit breaker). Ask the user for `/mcp reload` only when
  that call fails: omp was started while the editor was down (a refused startup connection is never
  retried) or the breaker tripped.
<!-- HARNESS_MCP_AFTER_RESTART:END -->

## HARNESS_TOOLS_LABEL

Tools whose inconveniences go to the tool issues log.

<!-- HARNESS_TOOLS_LABEL:BEGIN -->
Tern or omp
<!-- HARNESS_TOOLS_LABEL:END -->

## HARNESS_NEW_SESSION

How the user starts a fresh session (inside parentheses).

<!-- HARNESS_NEW_SESSION:BEGIN -->
`/new`, or `/handoff` to carry a summary
<!-- HARNESS_NEW_SESSION:END -->

## HARNESS_SESSION_HANDOVER

Item 3 of `CLAUDE.md` 「Session start」: how work carries over between sessions. omp has no handover file
(user decision 174, 2026-11-10): STATUS plus `/handoff`, which writes the handover from the conversation itself.

<!-- HARNESS_SESSION_HANDOVER:BEGIN -->
3. Carry-over: there is no handover file. Keep the `## 진행 중과 다음 빌드` card of `DOCS/STATUS.md` current while you work (where you stopped and the next step, with the plan link). When the session grows long or the topic changes, ask the user for `/handoff` (omp writes the handover from this conversation into the next context) or `/new`. A handover is a summary: facts come from the files; never mark a checklist row 통과 from it.
<!-- HARNESS_SESSION_HANDOVER:END -->

## HARNESS_GENERIC_AGENT

Bundled general-purpose agent name (inside backticks).

<!-- HARNESS_GENERIC_AGENT:BEGIN -->
task
<!-- HARNESS_GENERIC_AGENT:END -->

## HARNESS_SPAWN_HOW

How the Lead starts an agent (Agents section title).

<!-- HARNESS_SPAWN_HOW:BEGIN -->
task tool, `agent` field
<!-- HARNESS_SPAWN_HOW:END -->

## HARNESS_EXPLORER_NOTE

Note after the explorer row (inside parentheses).

<!-- HARNESS_EXPLORER_NOTE:BEGIN -->
cheap scout; `scout` is the bundled generic one
<!-- HARNESS_EXPLORER_NOTE:END -->

## HARNESS_ESCALATION_NOTE

Note after the escalation row (inside parentheses).

<!-- HARNESS_ESCALATION_NOTE:BEGIN -->
user level, `@slow` role with its fallback chain
<!-- HARNESS_ESCALATION_NOTE:END -->

## HARNESS_AGENT_STATUS_READ

What the Lead reads to tell the user what an agent is doing.

<!-- HARNESS_AGENT_STATUS_READ:BEGIN -->
`proc://<id>` (short) or `agent://<id>` / `history://<id>` (detail)
<!-- HARNESS_AGENT_STATUS_READ:END -->

## HARNESS_PARALLEL_BATCH

Sentence: how to start independent items together.

<!-- HARNESS_PARALLEL_BATCH:BEGIN -->
Use one `task` call with a `tasks[]` batch for independent items.
<!-- HARNESS_PARALLEL_BATCH:END -->

## HARNESS_SCRATCH

Prefix of the scratch location for the dream file.

<!-- HARNESS_SCRATCH:BEGIN -->
local://
<!-- HARNESS_SCRATCH:END -->

## HARNESS_AGENT_LIVENESS

Where to check whether an agent is still live (inside parentheses).

<!-- HARNESS_AGENT_LIVENESS:BEGIN -->
`proc://`, `history://`
<!-- HARNESS_AGENT_LIVENESS:END -->

## HARNESS_LEAD_RESEARCH

Lead file, Who you are: continues "plain web searches" with who does research, plus trivial-step exceptions.

<!-- HARNESS_LEAD_RESEARCH:BEGIN -->
and reading documentation (Tern, omp, {{ENGINE}}) go to `scout` or `task`. Research pinned to the
installed omp tag (`git show` / `git grep` in the source clone) goes to `task`, since `scout` has
no bash.
Exception: a trivial step with a few lines of output, such as `tern inspect` or one `tern ctl`
command that opens the board, you may run yourself. Anything whose output may be long goes to an
agent.
<!-- HARNESS_LEAD_RESEARCH:END -->

## HARNESS_LEAD_IMAGE_PREVIEW

Lead file bullet: how to show an image to the user beside the chat.

<!-- HARNESS_LEAD_IMAGE_PREVIEW:BEGIN -->
- When a report carries an image for the user to judge (a Blender compare/review sheet, a
  generated reference image, an engine screenshot), open it beside the chat:
  `tern.com open --preview <path>`. The tab has one preview block and each call replaces it,
  so open the one sheet to judge (the compare sheet when there is one) and list any other
  images as paths. Outside Tern (`TERN_PANE` unset) give the paths only.
<!-- HARNESS_LEAD_IMAGE_PREVIEW:END -->

## HARNESS_LEAD_ROW_GENERIC

Agents table row for non-engine work (bundled generic agent).

<!-- HARNESS_LEAD_ROW_GENERIC:BEGIN -->
| Non-engine scripts, tooling, web or UI pages | `heavy-worker`; brief only the relevant files and checks |
<!-- HARNESS_LEAD_ROW_GENERIC:END -->

## HARNESS_LEAD_ROW_SECURITY

Agents table row for security review; may be empty.

<!-- HARNESS_LEAD_ROW_SECURITY:BEGIN -->
| Security review | `security-reviewer` (bundled) |
<!-- HARNESS_LEAD_ROW_SECURITY:END -->

## HARNESS_LEAD_MODEL_NOTE

Paragraph under the Agents table on model families; may be empty.

<!-- HARNESS_LEAD_MODEL_NOTE:BEGIN -->
Codex (OpenAI) models do review only (`{{AGENT_PREFIX}}-reviewer`, `reviewer`, `security-reviewer`);
the one exception is the `escalation` fallback.
<!-- HARNESS_LEAD_MODEL_NOTE:END -->

## HARNESS_LEAD_SOURCE_RESEARCH

Delegation bullet on answering harness behavior questions from source; may be empty.

<!-- HARNESS_LEAD_SOURCE_RESEARCH:BEGIN -->
- omp behavior questions are answered from the local source clone `{{OMP_SOURCE_CLONE}}`, not
  from web pages. Briefs name that path. The agent reads the source at the tag matching
  `omp --version` with `git show v<version>:<path>` or `git grep <pattern> v<version>`, never by
  checking out. After an omp upgrade, `git -C {{OMP_SOURCE_CLONE}} fetch --tags` updates the
  clone. This research goes to `task`, not `scout`: `scout` has no bash, so it cannot run
  `git show` or `git grep`.
<!-- HARNESS_LEAD_SOURCE_RESEARCH:END -->

## HARNESS_LEAD_JUDGE

First line(s) of the Judge section: what the judge is in this harness.

<!-- HARNESS_LEAD_JUDGE:BEGIN -->
The `judge` model role is TypeSafe Jev. It returns choices and probabilities, not prose.
Jev needs TypeSafe credentials; without them the screen is skipped.
<!-- HARNESS_LEAD_JUDGE:END -->

## HARNESS_JUDGE_SCREEN

evidence-gate step 2-3 and the semantic screen section (judge probe and code).

<!-- HARNESS_JUDGE_SCREEN:BEGIN -->
2. The Jev screen below is OPTIONAL. Run `omp models --kind judge` in bash. If no
   `typesafe/...` model is listed, there are no credentials: skip ONLY step 3, write
   "Jev screen: skipped (no TypeSafe credentials)" in the output, and continue with step 1 and the
   independent `{{AGENT_PREFIX}}-reviewer` final check. If the screen starts but the judge fails
   at runtime (credit exhausted, request rejected, the batch raises), the screen is also
   "unavailable": print "Jev screen: unavailable (<error>)". Never read an unavailable screen as
   pass or as fail.
3. Run the semantic screen below.

## Semantic screen (eval tool, Python)
Set `PLANS` to the plan files to screen (default: all of them). Rows are read by the same
parser as step 1, so both see the same rows.

```python
import pathlib, sys
sys.path.insert(0, ".omp/skills/evidence-gate")
from checklist_check import parse_plan, check_type
PLANS = sorted(p for p in pathlib.Path("DOCS/plan").glob("*.md") if not p.name.startswith("_"))
rows = {}
for plan in PLANS:
    for lineno, cells in parse_plan(plan):
        if cells is None or len(cells) != 4:
            continue  # header marker, or a malformed row (step 1 reports it)
        item, kind, result, evidence = cells
        if result not in ("통과", "실패") or check_type(kind) == "사람":
            continue  # only claimed results; human rows are never judged
        # key = file and source line: unique even when two items share a prefix
        rows[f"{plan.as_posix()}:L{lineno}"] = {"item": item, "type": kind, "result": result, "evidence": evidence}

questions = {
    "supports": {
        "type": "bool",
        "instructions": "Does the evidence name a concrete artifact (log path, test name, record file, evaluator line or an observed value) that directly supports the claimed result for this item?",
        "criteria": {"true": "a concrete artifact or value is named", "false": "vague, missing, or unrelated to the item"},
    },
    "bug_test": {
        "type": "bool",
        "instructions": "If the item starts with BUG-, does the evidence name a regression test? Answer yes when the item is not a BUG row.",
    },
}
try:
    batch = judge_batch(rows, questions, intent="checklist evidence screening")  # synchronous: no await
    settled = {}  # drain() returns only items settled since the last drain, so accumulate
    idle = 0
    while len(settled) < batch.total and idle < 2:
        got = await batch.drain(timeout=30)  # drain itself is awaited
        idle = idle + 1 if not got else 0
        for key, item in got:
            settled[key] = item
except Exception as exc:  # whole-run failure: credit exhausted, rejection, no credentials
    print(f"Jev screen: unavailable ({exc})")
else:
    flags, errors = [], []
    for key, item in settled.items():
        if item.error:
            errors.append(key)
            continue
        a = item.answers
        if a["supports"]["bool"] < 0.7 or a["bug_test"]["bool"] < 0.7:
            flags.append((key, round(a["supports"]["bool"], 2), round(a["bug_test"]["bool"], 2)))
    missing = [k for k in rows if k not in settled]  # rows = every parsed row, keyed by file and line
    print("screened", len(settled) - len(errors), "of", len(rows), "parsed rows (judge batch total", batch.total, ")")
    print("flags", flags)
    print("judge errors (unscreened)", errors, "never settled", missing)
```

Report coverage with the flags. A row in "judge errors" or "never settled" was NOT screened.
Do not count it as clean. (`status()` is synchronous and returns `done`, `total`, `failed`.)
0.7 is the same threshold omp's own judged rules use.
<!-- HARNESS_JUDGE_SCREEN:END -->

## HARNESS_RULES_AUDIT_SOURCES

game-dream rules audit: which instruction files to read and who reads what.

<!-- HARNESS_RULES_AUDIT_SOURCES:BEGIN -->
Read `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/rules/*`, `.omp/agents/*`, `CLAUDE.md` and
`~/.omp/agent/AGENTS.md`. Remember who reads what: RULES.md reaches subagents and the Lead;
`CLAUDE.md` reaches the Lead and other tools; `.omp/AGENTS.md` and the global file reach the Lead
only; an agent file reaches that agent plus RULES.md. Append `## Rules audit` to the dream file:
<!-- HARNESS_RULES_AUDIT_SOURCES:END -->

## HARNESS_GITIGNORE_HEADER

First lines of the .gitignore secrets section.

<!-- HARNESS_GITIGNORE_HEADER:BEGIN -->
# --- GameDevHub: omp secrets safety net ---
# omp keeps keys in ~/.omp/agent (agent.db) or in environment variables, outside the repo.
<!-- HARNESS_GITIGNORE_HEADER:END -->

## HARNESS_GITIGNORE_SECRETS

Harness secret and session paths to ignore.

<!-- HARNESS_GITIGNORE_SECRETS:BEGIN -->
.omp/*.local.*
.omp/agent.db*
.omp/auth*
.omp/models.yml
.omp/models.yaml
.omp/sessions/
.omp/logs/
<!-- HARNESS_GITIGNORE_SECRETS:END -->

## HARNESS_UNITY_SKILLS_INSTALL

Steps that install Unity's official skills into the project's `.omp/skills/` (`engines/unity/official-skills.md`).

<!-- HARNESS_UNITY_SKILLS_INSTALL:BEGIN -->
  1. (AI) 설치기를 돌린다. 먼저 사용자에게 한 줄로 알린다:

     ```text
     python "$KIT/engines/unity/tools/install_official_skills.py" --harness omp
     ```

     기대: 끝 줄 `official-skills OK (N skills, commit fb5e63e2f3, ...)`. 안 되면: `error: download failed`는 인터넷과 프록시(`HTTPS_PROXY`)를 보고 한 번만 다시 한다.
     같은 오류가 또 나면 blocked로 보고한다. `exists and is not from this installer`는 같은 이름의 다른 폴더가 있다는 뜻이다: 사용자에게 묻고, 허락할 때만 `--force`.
  2. 확인 방법: 같은 명령에 `--verify`를 붙인다(`official-skills OK`). 그리고 **새 omp 세션**에서 `read skill://unity-cli`가 스킬 본문을 돌려준다.
     omp는 프로젝트 `.omp/skills/`를 읽는다. 이 키트는 실제로 돌려 보지 않았다 `미확인`.
  3. 스킬은 프로젝트 `.omp/skills/`에만 깔리고 사용자 폴더에는 아무것도 생기지 않는다. 설치기가 `.omp/skills/.gitignore`를 써서 Unity 스킬은 커밋되지 않는다: `git status`에는 `.omp/skills/.gitignore`만 보여야 한다.
<!-- HARNESS_UNITY_SKILLS_INSTALL:END -->

## HARNESS_UNREAL_EPIC_PLUGIN

Optional Epic Unreal plugin on omp (`engines/unreal/epic-skills.md`).

<!-- HARNESS_UNREAL_EPIC_PLUGIN:BEGIN -->
  - omp에서는 설치하지 않는다. 이 플러그인은 Claude Code 전용이다(플러그인 형식, 마켓, 훅).
  - 글만 쓰고 싶으면 `skills/unreal-mcp/`(MIT)를 `.omp/skills/`로 복사한다. 키트는 자동화하지 않았고 `SKILL.md` 머리말을 omp가 받는지 확인하지 못했다 `미확인`.
  - 어느 쪽이든 `.mcp.json`은 키트 것을 그대로 쓴다(`GenerateClientConfig`를 돌리지 않는다).
<!-- HARNESS_UNREAL_EPIC_PLUGIN:END -->

## HARNESS_COMMUNITY_SKILLS

Optional community skill pack on omp (`docs/install/README.md`, section 선택 스킬 팩).

<!-- HARNESS_COMMUNITY_SKILLS:BEGIN -->
- 필요한 것: Node.js 22.20 이상(`node --version`). 없으면 `winget install -e --id OpenJS.NodeJS.LTS`(사용자 UAC).
- 설치(전부 깔지 않는다. 먼저 `--list`로 목록을 본다):

  ```text
  npx skills add gamedev-skills/awesome-gamedev-agent-skills --list
  npx skills add gamedev-skills/awesome-gamedev-agent-skills -a codex --skill router --skill <엔진 스킬 이름>
  ```

  `-a codex`는 공유 폴더 `.agents/skills/`에 쓴다. omp는 이 폴더를 읽는다(팩 문서). 엔진 스킬 이름은 `{{ENGINE_ID}}-`로 시작하는 것이다(`--list`).
  어떤 스킬은 깔지 않는지는 `docs/install/README.md` 「선택 스킬 팩」의 표를 따른다.
- 확인 방법: `npx skills list`에 고른 이름이 있고, 새 세션에서 `read skill://router`가 된다. `미확인`(실제로 돌려 보지 않았다).
- 끄기: `npx skills remove <이름>`. 고정 버전은 이 도구가 지원하는지 확인하지 못했다 `미확인`.
<!-- HARNESS_COMMUNITY_SKILLS:END -->
