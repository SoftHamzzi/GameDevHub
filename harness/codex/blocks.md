# Codex CLI harness blocks

Fills the `{{HARNESS_*}}` slots of `core/` and `templates/project/` for Codex CLI. Format: `engines/README.md` §3
(text between `<!-- NAME:BEGIN -->` and `<!-- NAME:END -->` goes in verbatim). Slot meanings and which may be empty:
`harness/README.md` §4. `harness/codex/install.py` and the BOOTSTRAP run blocks read this file.

Codex facts behind these values (official docs, https://learn.chatgpt.com/docs/...; unverified ones are marked in
`README.md` 「알려진 차이」):
- Project instructions: root `AGENTS.md` (global `~/.codex/AGENTS.md` first). The adapter inlines the shared rules into it.
- Custom subagents: `.codex/agents/<name>.toml`. A subagent starts only when the user or an instruction asks for it.
- Skills: `.agents/skills/<name>/SKILL.md`. Hooks: `.codex/hooks.json`. Command rules: `.codex/rules/*.rules`.
- There is no `/mcp reload`, no judge model role, no per-agent tool list and no recursion limit setting.

## HARNESS_NAME

Harness name in running text.

<!-- HARNESS_NAME:BEGIN -->
Codex
<!-- HARNESS_NAME:END -->

## HARNESS_LEAD_FILE

Path of the Lead instruction file. The adapter writes the Lead rules into the root `AGENTS.md`.

<!-- HARNESS_LEAD_FILE:BEGIN -->
AGENTS.md
<!-- HARNESS_LEAD_FILE:END -->

## HARNESS_SHARED_RULES_FILE

Path of the shared rules file. The shared rules are the "Shared rules" section of the root `AGENTS.md`, and the same
text is inside every installed agent file (`developer_instructions`).

<!-- HARNESS_SHARED_RULES_FILE:BEGIN -->
AGENTS.md
<!-- HARNESS_SHARED_RULES_FILE:END -->

## HARNESS_USER_PREFS_REACH

Line(s) after "Install to: ..." in the user preferences (core/rules/user.md): which sessions get that file.

<!-- HARNESS_USER_PREFS_REACH:BEGIN -->
Every Codex session in every project reads this file first.
<!-- HARNESS_USER_PREFS_REACH:END -->

## HARNESS_USER_PREFS_FILE

Path of the user-level preference file (core/rules/user.md section 2).

<!-- HARNESS_USER_PREFS_FILE:BEGIN -->
~/.codex/AGENTS.md
<!-- HARNESS_USER_PREFS_FILE:END -->

## HARNESS_SKILLS_DIR

Project skill folder, repo-relative.

<!-- HARNESS_SKILLS_DIR:BEGIN -->
.agents/skills
<!-- HARNESS_SKILLS_DIR:END -->

## HARNESS_AGENTS_DIR

Project agent folder, repo-relative.

<!-- HARNESS_AGENTS_DIR:BEGIN -->
.codex/agents
<!-- HARNESS_AGENTS_DIR:END -->

## HARNESS_LEAD_MESSAGE

Phrase after "Never" in shared.md: the way an agent messages the Lead mid-task.

<!-- HARNESS_LEAD_MESSAGE:BEGIN -->
message the Lead through any channel
<!-- HARNESS_LEAD_MESSAGE:END -->

## HARNESS_MESSAGE_AGENT

How the Lead sends a message to a running agent (inside backticks in core).

<!-- HARNESS_MESSAGE_AGENT:BEGIN -->
send the message into that agent's thread
<!-- HARNESS_MESSAGE_AGENT:END -->

## HARNESS_GUARD_REF

Phrase after "Destructive-guard" in shared.md naming the installed guard.

<!-- HARNESS_GUARD_REF:BEGIN -->
hook (`.codex/hooks/destructive_guard.py`, a PreToolUse hook on shell commands) and git rules (`.codex/rules/GameDevHub.rules`)
<!-- HARNESS_GUARD_REF:END -->

## HARNESS_PACK_SKILL_READ

How blender-modeler reads a Blender pack skill (inside backticks). The pack is not in a Codex skill folder, so it is
read by path.

<!-- HARNESS_PACK_SKILL_READ:BEGIN -->
read {{BLENDER_SKILLS_DIR}}/blender-<name>/SKILL.md
<!-- HARNESS_PACK_SKILL_READ:END -->

## HARNESS_RULES_REF

Where the project rules live, for the user-level escalation role.

<!-- HARNESS_RULES_REF:BEGIN -->
the project's root AGENTS.md and the code rules under .codex/code-rules/
<!-- HARNESS_RULES_REF:END -->

## HARNESS_MCP_RECONNECT

Command the Lead uses to reconnect MCP servers (inside backticks). Codex documents no reload command.

<!-- HARNESS_MCP_RECONNECT:BEGIN -->
/exit, then codex resume
<!-- HARNESS_MCP_RECONNECT:END -->

## HARNESS_MCP_AFTER_RESTART

Lines appended to the Unreal Lead lifecycle line about `unreal-mcp`: what happens after an MCP server process
restarts (editor relaunch) and when to ask the user to reconnect. Indented two spaces (continues a list item).

<!-- HARNESS_MCP_AFTER_RESTART:BEGIN -->
  Codex has no `/mcp reload` and no documented automatic reconnect. After the editor restarts, make one
  `list_toolsets` call. If it fails, ask the user to quit Codex (`/exit`) and run `codex resume` in the project
  folder; a new Codex process starts the MCP servers again.
<!-- HARNESS_MCP_AFTER_RESTART:END -->

## HARNESS_TOOLS_LABEL

Tools whose inconveniences go to the tool issues log.

<!-- HARNESS_TOOLS_LABEL:BEGIN -->
Codex
<!-- HARNESS_TOOLS_LABEL:END -->

## HARNESS_NEW_SESSION

How the user starts a fresh session (inside parentheses).

<!-- HARNESS_NEW_SESSION:BEGIN -->
`/new`
<!-- HARNESS_NEW_SESSION:END -->

## HARNESS_SESSION_HANDOVER

Item 3 of `CLAUDE.md` 「Session start」: how work carries over between sessions (the `DOCS/HANDOVER.md` file).

<!-- HARNESS_SESSION_HANDOVER:BEGIN -->
3. Handover: at session start read `DOCS/HANDOVER.md` (the previous session's handover), move what it lists into the plan, `DOCS/STATUS.md` or design docs, then empty those sections (`없음`). At session end (the user ends the session, you stop mid-batch, or compaction is near) overwrite its 「인계」 sections as that file describes. Facts with evidence only; never mark a checklist row 통과 from it.
<!-- HARNESS_SESSION_HANDOVER:END -->

## HARNESS_GENERIC_AGENT

Built-in general-purpose agent name (inside backticks).

<!-- HARNESS_GENERIC_AGENT:BEGIN -->
default
<!-- HARNESS_GENERIC_AGENT:END -->

## HARNESS_SPAWN_HOW

How the Lead starts an agent (Agents section title).

<!-- HARNESS_SPAWN_HOW:BEGIN -->
ask Codex to spawn the agent by its exact name; Codex starts a subagent only when asked
<!-- HARNESS_SPAWN_HOW:END -->

## HARNESS_EXPLORER_NOTE

Note after the explorer row (inside parentheses).

<!-- HARNESS_EXPLORER_NOTE:BEGIN -->
cheap scout; the built-in `explorer` is the generic one
<!-- HARNESS_EXPLORER_NOTE:END -->

## HARNESS_ESCALATION_NOTE

Note after the escalation row (inside parentheses).

<!-- HARNESS_ESCALATION_NOTE:BEGIN -->
user level, `~/.codex/agents/escalation.toml`
<!-- HARNESS_ESCALATION_NOTE:END -->

## HARNESS_AGENT_STATUS_READ

What the Lead reads to tell the user what an agent is doing.

<!-- HARNESS_AGENT_STATUS_READ:BEGIN -->
that agent's thread (the user can open it with `/subagents`)
<!-- HARNESS_AGENT_STATUS_READ:END -->

## HARNESS_PARALLEL_BATCH

Sentence: how to start independent items together.

<!-- HARNESS_PARALLEL_BATCH:BEGIN -->
Ask Codex for all the independent agents in one request ("spawn one agent per scope").
<!-- HARNESS_PARALLEL_BATCH:END -->

## HARNESS_SCRATCH

Prefix of the scratch location for the dream file. `.hub/scratch/` is in the project but git-ignored.

<!-- HARNESS_SCRATCH:BEGIN -->
.hub/scratch/
<!-- HARNESS_SCRATCH:END -->

## HARNESS_AGENT_LIVENESS

Where to check whether an agent is still live (inside parentheses).

<!-- HARNESS_AGENT_LIVENESS:BEGIN -->
the agent threads `/subagents` lists
<!-- HARNESS_AGENT_LIVENESS:END -->

## HARNESS_LEAD_RESEARCH

Lead file, Who you are: continues "plain web searches" with who does research, plus trivial-step exceptions.

<!-- HARNESS_LEAD_RESEARCH:BEGIN -->
and reading documentation (Codex, {{ENGINE}}) go to a `default` agent.
Exception: a trivial step with a few lines of output, such as one `git status`, you may run yourself.
Anything whose output may be long goes to an agent.
<!-- HARNESS_LEAD_RESEARCH:END -->

## HARNESS_LEAD_IMAGE_PREVIEW

Lead file bullet: how to show an image to the user beside the chat.

<!-- HARNESS_LEAD_IMAGE_PREVIEW:BEGIN -->
- When a report carries an image for the user to judge (a Blender compare/review sheet, a
  generated reference image, an engine screenshot), give its path and ask the user to open it.
  Codex CLI has no preview pane. List every image as a path.
<!-- HARNESS_LEAD_IMAGE_PREVIEW:END -->

## HARNESS_LEAD_ROW_GENERIC

Agents table row for non-engine work (built-in generic agent).

<!-- HARNESS_LEAD_ROW_GENERIC:BEGIN -->
| Non-engine scripts, tooling, web or UI pages | `heavy-worker`; brief only the relevant files and checks |
<!-- HARNESS_LEAD_ROW_GENERIC:END -->

## HARNESS_LEAD_ROW_SECURITY

Agents table row for security review; may be empty. Codex has no built-in security reviewer.

<!-- HARNESS_LEAD_ROW_SECURITY:BEGIN -->
<!-- HARNESS_LEAD_ROW_SECURITY:END -->

## HARNESS_LEAD_MODEL_NOTE

Paragraph under the Agents table on model families; may be empty.

<!-- HARNESS_LEAD_MODEL_NOTE:BEGIN -->
Every Codex agent runs an OpenAI model, so `{{AGENT_PREFIX}}-reviewer` is not a different model family from the
authors. It still reviews in a fresh context at high effort; tell the user that the cross-family check is not available.
<!-- HARNESS_LEAD_MODEL_NOTE:END -->

## HARNESS_LEAD_SOURCE_RESEARCH

Delegation bullet on answering harness behavior questions from source; may be empty.

<!-- HARNESS_LEAD_SOURCE_RESEARCH:BEGIN -->
- Codex behavior questions are answered from the official docs (`https://learn.chatgpt.com/docs`), not from
  memory. A `default` agent reads the page and cites its URL in the report.
<!-- HARNESS_LEAD_SOURCE_RESEARCH:END -->

## HARNESS_LEAD_JUDGE

First line(s) of the Judge section: what the judge is in this harness.

<!-- HARNESS_LEAD_JUDGE:BEGIN -->
Codex has no judge model role. The judged rules are self-checks (see "Self-check before you send" below), and the
judge screen of `evidence-gate` is skipped and reported as skipped.
<!-- HARNESS_LEAD_JUDGE:END -->

## HARNESS_JUDGE_SCREEN

evidence-gate step 2-3 and the semantic screen section.

<!-- HARNESS_JUDGE_SCREEN:BEGIN -->
2. There is no judge model in Codex, so the judge screen does not run. Write "Judge screen: skipped (no judge in
   this harness)" in the output and continue with step 1 and the independent `{{AGENT_PREFIX}}-reviewer` final
   check. A skipped screen is never read as pass or as fail.
<!-- HARNESS_JUDGE_SCREEN:END -->

## HARNESS_RULES_AUDIT_SOURCES

game-dream rules audit: which instruction files to read and who reads what.

<!-- HARNESS_RULES_AUDIT_SOURCES:BEGIN -->
Read `AGENTS.md`, `.codex/agents/*`, `.codex/code-rules/*`, `.codex/hooks/*`, `.codex/rules/*`, `CLAUDE.md` and
`~/.codex/AGENTS.md`. Remember who reads what: `AGENTS.md` reaches the Lead (whether a subagent also gets it is
not verified, so the shared rules are copied into every agent file); an agent file reaches that agent;
`CLAUDE.md` is read by other tools, not by Codex (its text is inside `AGENTS.md`); the hooks and the command
rules act on tool calls, not on text. Append `## Rules audit` to the dream file:
<!-- HARNESS_RULES_AUDIT_SOURCES:END -->

## HARNESS_GITIGNORE_HEADER

First lines of the .gitignore secrets section.

<!-- HARNESS_GITIGNORE_HEADER:BEGIN -->
# --- GameDevHub: Codex secrets safety net ---
# Codex keeps the login in ~/.codex/auth.json or the OS credential store, outside the repo.
<!-- HARNESS_GITIGNORE_HEADER:END -->

## HARNESS_GITIGNORE_SECRETS

Harness secret and session paths to ignore.

<!-- HARNESS_GITIGNORE_SECRETS:BEGIN -->
.codex/auth.json
.codex/*.local.*
.codex/log/
.hub/scratch/
<!-- HARNESS_GITIGNORE_SECRETS:END -->

## HARNESS_UNITY_SKILLS_INSTALL

Steps that install Unity's official skills into the project's `.agents/skills/`, next to the kit skills (`engines/unity/official-skills.md`).

<!-- HARNESS_UNITY_SKILLS_INSTALL:BEGIN -->
  1. (AI) 설치기를 돌린다. 먼저 사용자에게 한 줄로 알린다:

     ```text
     python "$KIT/engines/unity/tools/install_official_skills.py" --harness codex
     ```

     기대: 끝 줄 `official-skills OK (N skills, commit fb5e63e2f3, ...)`. 안 되면: `error: download failed`는 인터넷과 프록시(`HTTPS_PROXY`)를 보고 한 번만 다시 한다.
     같은 오류가 또 나면 blocked로 보고한다. `exists and is not from this installer`는 같은 이름의 다른 폴더가 있다는 뜻이다: 사용자에게 묻고, 허락할 때만 `--force`.
  2. 확인 방법: 같은 명령에 `--verify`를 붙인다(`official-skills OK`). 그리고 **새 Codex 세션**에서 `/skills`에 `unity-cli` 등이 보이고 `$unity-cli`로 부를 수 있다.
     Codex는 프로젝트 `.agents/skills/`를 읽는다. 이 키트는 실제로 돌려 보지 않았다 `미확인`.
  3. 스킬은 프로젝트 `.agents/skills/`에만 깔리고 사용자 폴더에는 아무것도 생기지 않는다. 설치기가 `.agents/skills/.gitignore`를 써서 Unity 스킬은 커밋되지 않는다: `git status`에는 `.agents/skills/.gitignore`만 보여야 한다(키트 스킬은 원래 있던 파일).
  4. 대안(자동 갱신, 커밋 고정 없음 `미확인`): `codex plugin marketplace add Unity-Technologies/unity-agent-plugin`, `codex plugin add unity@unity-agent-plugin`.
     확인 `codex plugin list`에 `unity@unity-agent-plugin  installed, enabled`. 1번과 같이 쓰지 않는다.
<!-- HARNESS_UNITY_SKILLS_INSTALL:END -->

## HARNESS_UNREAL_EPIC_PLUGIN

Optional Epic Unreal plugin on Codex (`engines/unreal/epic-skills.md`).

<!-- HARNESS_UNREAL_EPIC_PLUGIN:BEGIN -->
  - Codex에서는 설치하지 않는다. 이 플러그인은 Claude Code 전용이다(플러그인 형식, 마켓, 훅).
  - 글만 쓰고 싶으면 `skills/unreal-mcp/`(MIT)를 `.agents/skills/`로 복사한다. 키트는 자동화하지 않았고 `SKILL.md` 머리말을 Codex가 받는지 확인하지 못했다 `미확인`.
  - `.hub/codex/lead-mcp.toml`의 `unreal-mcp` 설정은 위임하지 않는 Lead 세션에서만 쓴다.
<!-- HARNESS_UNREAL_EPIC_PLUGIN:END -->

## HARNESS_COMMUNITY_SKILLS

Optional community skill pack on Codex (`docs/install/README.md`, section 선택 스킬 팩).

<!-- HARNESS_COMMUNITY_SKILLS:BEGIN -->
- 필요한 것: Node.js 22.20 이상(`node --version`). 없으면 `winget install -e --id OpenJS.NodeJS.LTS`(사용자 UAC).
- 설치(전부 깔지 않는다. 먼저 `--list`로 목록을 본다):

  ```text
  npx skills add gamedev-skills/awesome-gamedev-agent-skills --list
  npx skills add gamedev-skills/awesome-gamedev-agent-skills -a codex --skill router --skill <엔진 스킬 이름>
  ```

  `-a codex`는 `.agents/skills/`에 쓴다. 엔진 스킬 이름은 `{{ENGINE_ID}}-`로 시작하는 것이다(`--list`). 어떤 스킬은 깔지 않는지는 `docs/install/README.md` 「선택 스킬 팩」의 표를 따른다.
- 확인 방법: `npx skills list`에 고른 이름이 있고, 새 세션 `/skills`에 보인다(`$router`로 부른다). `미확인`.
- 끄기: `npx skills remove <이름>`. 고정 버전은 이 도구가 지원하는지 확인하지 못했다 `미확인`.
<!-- HARNESS_COMMUNITY_SKILLS:END -->
