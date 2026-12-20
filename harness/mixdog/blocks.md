# Mixdog harness blocks

Fills the `{{HARNESS_*}}` slots of `core/` and `templates/project/` for Mixdog (Desktop app). Format:
`engines/README.md` §3 (text between `<!-- NAME:BEGIN -->` and `<!-- NAME:END -->` goes in verbatim). Slot meanings and
which may be empty: `harness/README.md` §5. `harness/mixdog/install.py` reads this file.

Mixdog facts behind the values (details and source lines: `harness/mixdog/README.md`, section "근거"):

- The Lead and every subagent receive the same active workflow text, so the shared rules and the lead rules live in
  one workflow body (`.hub/mixdog/workflow.md`); the Lead part is marked "Lead only".
- Agents, skills and workflows are installed machine-wide, so project agents carry the `{{AGENT_PREFIX}}-` prefix.
- Subagents have no `agent`, `ask_user`, `handoff_user` or `session` tool (`pre-dispatch-deny.mjs` WORKER_DENIED_TOOLS).

## HARNESS_NAME

Harness name in running text.

<!-- HARNESS_NAME:BEGIN -->
Mixdog
<!-- HARNESS_NAME:END -->

## HARNESS_LEAD_FILE

The Lead's rules. There is no separate Lead file: the workflow body holds them (source copy in the repository).

<!-- HARNESS_LEAD_FILE:BEGIN -->
.hub/mixdog/workflow.md
<!-- HARNESS_LEAD_FILE:END -->

## HARNESS_SHARED_RULES_FILE

The shared rules every agent receives (the same workflow body).

<!-- HARNESS_SHARED_RULES_FILE:BEGIN -->
.hub/mixdog/workflow.md
<!-- HARNESS_SHARED_RULES_FILE:END -->

## HARNESS_USER_PREFS_FILE

User-level preferences (`core/rules/user.md` section 2). Mixdog reads `~/.claude/CLAUDE.md` when the instruction-files
mode is `claude` or `all`.

<!-- HARNESS_USER_PREFS_FILE:BEGIN -->
~/.claude/CLAUDE.md
<!-- HARNESS_USER_PREFS_FILE:END -->

## HARNESS_USER_PREFS_REACH

Line(s) after "Install to: ..." in the user preferences (core/rules/user.md): which sessions get that file.

<!-- HARNESS_USER_PREFS_REACH:BEGIN -->
Every Mixdog conversation in EVERY project and every subagent gets this file (instruction-files mode `claude` or `all`).
<!-- HARNESS_USER_PREFS_REACH:END -->

## HARNESS_SKILLS_DIR

Project skill folder, repo-relative (the plugin's `skills` folder; the plugin is registered in place).

<!-- HARNESS_SKILLS_DIR:BEGIN -->
.hub/mixdog/plugin/skills
<!-- HARNESS_SKILLS_DIR:END -->

## HARNESS_AGENTS_DIR

Folder with the rendered agent sources. The setup prompt creates each agent from its file.

<!-- HARNESS_AGENTS_DIR:BEGIN -->
.hub/mixdog/agents
<!-- HARNESS_AGENTS_DIR:END -->

## HARNESS_RULES_REF

Where the project rules live, for the escalation role.

<!-- HARNESS_RULES_REF:BEGIN -->
the active workflow text, source file .hub/mixdog/workflow.md
<!-- HARNESS_RULES_REF:END -->

## HARNESS_LEAD_MESSAGE

Phrase after "Never" in shared.md. Mixdog workers have no tool to reach the Lead.

<!-- HARNESS_LEAD_MESSAGE:BEGIN -->
`ask_user`, `handoff_user` or `session` (Lead-only tools you do not have; a blocker goes into your final message as `Status: blocked`)
<!-- HARNESS_LEAD_MESSAGE:END -->

## HARNESS_MESSAGE_AGENT

How the Lead sends a message to a running agent (inside backticks in core).

<!-- HARNESS_MESSAGE_AGENT:BEGIN -->
agent {type: "send", tag, message}
<!-- HARNESS_MESSAGE_AGENT:END -->

## HARNESS_GUARD_REF

Phrase after "Destructive-guard" in shared.md naming the installed guard.

<!-- HARNESS_GUARD_REF:BEGIN -->
plugin hook (`.hub/mixdog/plugin/guards/destructive.py`, PreToolUse on `shell`)
<!-- HARNESS_GUARD_REF:END -->

## HARNESS_PACK_SKILL_READ

How blender-modeler reads a Blender pack skill (inside backticks). The pack is a folder on disk, not a Mixdog skill.

<!-- HARNESS_PACK_SKILL_READ:BEGIN -->
read {{BLENDER_SKILLS_DIR}}/blender-<name>/SKILL.md
<!-- HARNESS_PACK_SKILL_READ:END -->

## HARNESS_MCP_RECONNECT

What the Lead does to reconnect MCP servers (inside backticks).

<!-- HARNESS_MCP_RECONNECT:BEGIN -->
setup {action: "reconnect_mcp"}
<!-- HARNESS_MCP_RECONNECT:END -->

## HARNESS_MCP_AFTER_RESTART

Lines (two-space indent) for the Unreal lead lifecycle list: what happens to MCP after a server restart.

<!-- HARNESS_MCP_AFTER_RESTART:BEGIN -->
  If the first call after the relaunch fails, run `setup {action: "reconnect_mcp", name: "unreal-mcp"}` yourself,
  then call again. A subagent cannot reconnect (`setup` changes are Lead-only), so it reports `Status: blocked`.
<!-- HARNESS_MCP_AFTER_RESTART:END -->

## HARNESS_TOOLS_LABEL

Tools whose inconveniences go to the tool issues log.

<!-- HARNESS_TOOLS_LABEL:BEGIN -->
Mixdog
<!-- HARNESS_TOOLS_LABEL:END -->

## HARNESS_NEW_SESSION

How the user starts a fresh session (inside parentheses).

<!-- HARNESS_NEW_SESSION:BEGIN -->
a new conversation in the Mixdog app, after you have written `DOCS/HANDOVER.md`
<!-- HARNESS_NEW_SESSION:END -->

## HARNESS_SESSION_HANDOVER

Item 3 of `CLAUDE.md` 「Session start」: how work carries over between sessions (the `DOCS/HANDOVER.md` file).

<!-- HARNESS_SESSION_HANDOVER:BEGIN -->
3. Handover: at session start read `DOCS/HANDOVER.md` (the previous session's handover), move what it lists into the plan, `DOCS/STATUS.md` or design docs, then empty those sections (`없음`). At session end (the user ends the session, you stop mid-batch, or compaction is near) overwrite its 「인계」 sections as that file describes. Facts with evidence only; never mark a checklist row 통과 from it.
<!-- HARNESS_SESSION_HANDOVER:END -->

## HARNESS_GENERIC_AGENT

Bundled general-purpose agent name (inside backticks).

<!-- HARNESS_GENERIC_AGENT:BEGIN -->
worker
<!-- HARNESS_GENERIC_AGENT:END -->

## HARNESS_SPAWN_HOW

How the Lead starts an agent (Agents section title).

<!-- HARNESS_SPAWN_HOW:BEGIN -->
`agent` tool, `type: "spawn"`, `agent` field
<!-- HARNESS_SPAWN_HOW:END -->

## HARNESS_EXPLORER_NOTE

Note after the explorer row (inside parentheses).

<!-- HARNESS_EXPLORER_NOTE:BEGIN -->
read-only; the bundled `explore` agent is the generic one
<!-- HARNESS_EXPLORER_NOTE:END -->

## HARNESS_ESCALATION_NOTE

Note after the escalation row (inside parentheses).

<!-- HARNESS_ESCALATION_NOTE:BEGIN -->
installed once for every project, routed to the escalation model
<!-- HARNESS_ESCALATION_NOTE:END -->

## HARNESS_AGENT_STATUS_READ

What the Lead reads to tell the user what an agent is doing.

<!-- HARNESS_AGENT_STATUS_READ:BEGIN -->
`agent {type: "status", tag}` (short) or `agent {type: "read", tag}` (detail)
<!-- HARNESS_AGENT_STATUS_READ:END -->

## HARNESS_PARALLEL_BATCH

Sentence: how to start independent items together.

<!-- HARNESS_PARALLEL_BATCH:BEGIN -->
Call the `agent` tool with `type: "spawn"` once per independent scope in the same turn; each call returns a task id at once and each report arrives later as a `<task-notification>`.
<!-- HARNESS_PARALLEL_BATCH:END -->

## HARNESS_SCRATCH

Prefix of the scratch location for the dream file (an ordinary path a script can open).

<!-- HARNESS_SCRATCH:BEGIN -->
.hub/scratch/
<!-- HARNESS_SCRATCH:END -->

## HARNESS_AGENT_LIVENESS

Where to check whether an agent is still live (inside parentheses).

<!-- HARNESS_AGENT_LIVENESS:BEGIN -->
`agent {type: "list"}`
<!-- HARNESS_AGENT_LIVENESS:END -->

## HARNESS_LEAD_RESEARCH

Lead rules, Who you are: continues "plain web searches" with who does research, plus the trivial-step exception.

<!-- HARNESS_LEAD_RESEARCH:BEGIN -->
and reading documentation ({{ENGINE}}) go to `{{AGENT_PREFIX}}-explorer` or `worker`.
Exception: a trivial step with a few lines of output, such as one `setup` status read, you may
run yourself. Anything whose output may be long goes to an agent.
<!-- HARNESS_LEAD_RESEARCH:END -->

## HARNESS_LEAD_IMAGE_PREVIEW

Lead rules bullet: how to show an image to the user.

<!-- HARNESS_LEAD_IMAGE_PREVIEW:BEGIN -->
- When a report carries an image for the user to judge (a Blender compare/review sheet, a
  generated reference image, an engine screenshot), give its path, name the one sheet to judge
  first (the compare sheet when there is one) and list any other images as paths.
<!-- HARNESS_LEAD_IMAGE_PREVIEW:END -->

## HARNESS_LEAD_ROW_GENERIC

Agents table row for non-engine work (bundled agents).

<!-- HARNESS_LEAD_ROW_GENERIC:BEGIN -->
| Non-engine scripts, tooling, web or UI pages | `worker` (bundled); `front-worker` (bundled) for UI; `heavy-worker` (bundled) for root causes or cross-module changes |
<!-- HARNESS_LEAD_ROW_GENERIC:END -->

## HARNESS_LEAD_ROW_SECURITY

Agents table row for security review.

<!-- HARNESS_LEAD_ROW_SECURITY:BEGIN -->
| Security review | `security` (bundled) |
<!-- HARNESS_LEAD_ROW_SECURITY:END -->

## HARNESS_LEAD_MODEL_NOTE

Paragraph under the Agents table: names and models.

<!-- HARNESS_LEAD_MODEL_NOTE:BEGIN -->
Mixdog agents are installed for the whole machine, so engine roles carry the `{{AGENT_PREFIX}}-` prefix.
`worker`, `heavy-worker`, `front-worker`, `security` and `writer` are Mixdog's bundled agents: they keep
Mixdog's own models and receive this workflow like every agent. The review agent
`{{AGENT_PREFIX}}-reviewer` should run on another vendor's model than the one that writes the code.
<!-- HARNESS_LEAD_MODEL_NOTE:END -->

## HARNESS_LEAD_SOURCE_RESEARCH

Delegation bullet on answering harness behavior questions from source. Empty: the zip user has no Mixdog source clone.

<!-- HARNESS_LEAD_SOURCE_RESEARCH:BEGIN -->
<!-- HARNESS_LEAD_SOURCE_RESEARCH:END -->

## HARNESS_LEAD_JUDGE

First lines of the Judge section: what the judge is in this harness.

<!-- HARNESS_LEAD_JUDGE:BEGIN -->
Mixdog has no judge model role: no judged rule runs by itself, and the semantic screen below is a self-check
you run from your own reading of each row. It returns no probabilities.
<!-- HARNESS_LEAD_JUDGE:END -->

## HARNESS_JUDGE_SCREEN

evidence-gate steps 2-3 and the semantic screen. Mixdog has no judge: a self-check.

<!-- HARNESS_JUDGE_SCREEN:BEGIN -->
2. The semantic screen is a self-check (Mixdog has no judge model). For every row whose result is
   `통과` or `실패` and whose check type is not a human row, read the evidence cell and answer two
   questions in writing: does it name a concrete artifact (log path, test name, record file,
   evaluator line or an observed value) that directly supports the claimed result? If the item
   starts with `BUG-`, does it name a regression test? Write "Judge screen: self-check, no model".
3. Flag a row when an answer is no. A flag is a question for `{{AGENT_PREFIX}}-reviewer`, never a
   verdict. Report how many rows you screened of how many exist. Human rows are never screened.
<!-- HARNESS_JUDGE_SCREEN:END -->

## HARNESS_RULES_AUDIT_SOURCES

game-dream rules audit: which instruction files to read and who reads what.

<!-- HARNESS_RULES_AUDIT_SOURCES:BEGIN -->
Read `.hub/mixdog/workflow.md`, `.hub/mixdog/agents/*`, `CLAUDE.md` and `~/.claude/CLAUDE.md`. Remember who
reads what: the workflow text and the instruction files (`CLAUDE.md`, the global file) reach the Lead and every
subagent; an agent file reaches that agent plus the workflow text. The Lead-only sections of the workflow are
marked "Lead only" but subagents do see them. Append `## Rules audit` to the dream file:
<!-- HARNESS_RULES_AUDIT_SOURCES:END -->

## HARNESS_GITIGNORE_HEADER

First lines of the .gitignore secrets section.

<!-- HARNESS_GITIGNORE_HEADER:BEGIN -->
# --- GameDevHub: Mixdog secrets safety net ---
# Mixdog keeps keys in its own app data folder or in environment variables, outside the repo.
<!-- HARNESS_GITIGNORE_HEADER:END -->

## HARNESS_GITIGNORE_SECRETS

Harness secret and session paths to ignore.

<!-- HARNESS_GITIGNORE_SECRETS:BEGIN -->
.mixdog/*.local.*
.hub/scratch/
<!-- HARNESS_GITIGNORE_SECRETS:END -->

## HARNESS_UNITY_SKILLS_INSTALL

Steps that install Unity's official skills as a Mixdog plugin (`engines/unity/official-skills.md`).

<!-- HARNESS_UNITY_SKILLS_INSTALL:BEGIN -->
  1. (AI) 설치기를 돌린다. 먼저 사용자에게 한 줄로 알린다. 폴더 `~/.GameDevHub/unity-official-skills/`가 Mixdog 플러그인이 된다(`plugin.json`과 `skills/`):

     ```text
     python "$KIT/engines/unity/tools/install_official_skills.py" --harness mixdog
     ```

     기대: 끝 줄 `official-skills OK (N skills, commit fb5e63e2f3, ...)`. 안 되면: `error: download failed`는 인터넷과 프록시(`HTTPS_PROXY`)를 보고 한 번만 다시 한다.
     같은 오류가 또 나면 blocked로 보고한다.
  2. Mixdog에 등록한다(설정 프롬프트 「Group 5b」가 한다, 설정 동작 `setup`): `status plugins`에 `unity-official-skills`가 없으면
     `add_plugin {source:"<사용자 폴더>/.GameDevHub/unity-official-skills"}`, 이어서 `set_extension_scope {kind:"plugins", name:<status plugins가 보여 준 id>, projects:[<이 프로젝트 폴더>]}`.
     사용자 폴더의 실제 경로는 파이썬으로 `python -c "import pathlib;print(pathlib.Path.home().as_posix())"`. 폴더를 옮기거나 지우지 않는다(플러그인은 그 자리에서 읽힌다).
  3. 확인 방법: `--verify`가 `official-skills OK`, `status skills`에 `unity-cli` 등이 보인다. 이 키트는 실제로 돌려 보지 않았고, `add_plugin`이 이 매니페스트를 받는지도
     확인하지 못했다 `미확인`. 받지 않으면 사용자에게 오류 문장을 알리고, Mixdog의 Extensions 화면에서 폴더를 직접 추가하게 한다.
<!-- HARNESS_UNITY_SKILLS_INSTALL:END -->

## HARNESS_UNREAL_EPIC_PLUGIN

Optional Epic Unreal plugin on Mixdog (`engines/unreal/epic-skills.md`).

<!-- HARNESS_UNREAL_EPIC_PLUGIN:BEGIN -->
  - Mixdog에서는 설치하지 않는다. 이 플러그인은 Claude Code 전용이다(플러그인 형식, 마켓, 훅).
  - 글만 쓰고 싶으면 `skills/unreal-mcp/`(MIT)를 Mixdog 플러그인의 `skills/`로 복사하는 길이 있으나, 키트는 확인하지 못했다 `미확인`.
  - 어느 쪽이든 설정 프롬프트 2.1에서 넣은 `unreal-mcp`를 그대로 쓴다.
<!-- HARNESS_UNREAL_EPIC_PLUGIN:END -->

## HARNESS_COMMUNITY_SKILLS

Optional community skill pack on Mixdog (`docs/install/README.md`, section 선택 스킬 팩).

<!-- HARNESS_COMMUNITY_SKILLS:BEGIN -->
- Mixdog가 `npx skills`가 쓰는 폴더를 읽는지 키트는 확인하지 못했다 `미확인`. 그래서 설치기 방식과 같은 길을 쓴다: 팩의 `skills/<분류>/<이름>/` 폴더 가운데 고른 것과 `router/`를
  `~/.GameDevHub/community-skills/skills/`로 복사하고(복사만, 링크 아님), 그 위에 `plugin.json`(`{"name":"community-skills","version":"1.0.0","skills":"./skills/"}`)을 두고
  `add_plugin`한다. 팩은 `https://github.com/gamedev-skills/awesome-gamedev-agent-skills`(Apache-2.0)에서 받는다.
- 어떤 스킬은 깔지 않는지는 `docs/install/README.md` 「선택 스킬 팩」의 표를 따른다. 엔진 스킬 이름은 `{{ENGINE_ID}}-`로 시작한다.
- 확인 방법: `status skills`에 `router`와 고른 스킬이 보인다. `미확인`. 끄기: `set_plugin_enabled {name:<id>, enabled:false}`.
<!-- HARNESS_COMMUNITY_SKILLS:END -->
