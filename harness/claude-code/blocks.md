# Claude Code harness blocks

Fills the `{{HARNESS_*}}` slots of `core/` and `templates/project/` for Claude Code. Format: `engines/README.md` §3
(text between `<!-- NAME:BEGIN -->` and `<!-- NAME:END -->` goes in verbatim). Slot meanings and which may be empty:
`harness/README.md` §5. `harness/claude-code/install.py` reads this file.

Claude Code facts behind the values (docs checked 2026-11-10, URLs in `README.md`): a custom subagent receives the
whole `CLAUDE.md` hierarchy and the `.claude/rules/*.md` files that have no `paths`; it does not receive the Lead's
conversation; a subagent sends its final message back and has no `SendMessage` unless its tool list gives it one.

## HARNESS_NAME

Harness name in running text.

<!-- HARNESS_NAME:BEGIN -->
Claude Code
<!-- HARNESS_NAME:END -->

## HARNESS_LEAD_FILE

Path of the Lead instruction file. `CLAUDE.md` is read by subagents too, so the Lead rules sit in its "Lead only" part.

<!-- HARNESS_LEAD_FILE:BEGIN -->
CLAUDE.md
<!-- HARNESS_LEAD_FILE:END -->

## HARNESS_SHARED_RULES_FILE

Path of the shared rules file every agent receives (core/rules/shared.md). A rules file without `paths` loads at launch.

<!-- HARNESS_SHARED_RULES_FILE:BEGIN -->
.claude/rules/shared.md
<!-- HARNESS_SHARED_RULES_FILE:END -->

## HARNESS_USER_PREFS_FILE

Path of the user-level preference file (core/rules/user.md section 2).

<!-- HARNESS_USER_PREFS_FILE:BEGIN -->
~/.claude/CLAUDE.md
<!-- HARNESS_USER_PREFS_FILE:END -->

## HARNESS_USER_PREFS_REACH

Line(s) after "Install to: ..." in the user preferences (core/rules/user.md): which sessions get that file.

<!-- HARNESS_USER_PREFS_REACH:BEGIN -->
Every Claude Code session in EVERY project gets this file, subagents included (the lines about talking with the user matter only to the Lead).
<!-- HARNESS_USER_PREFS_REACH:END -->

## HARNESS_SKILLS_DIR

Project skill folder, repo-relative.

<!-- HARNESS_SKILLS_DIR:BEGIN -->
.claude/skills
<!-- HARNESS_SKILLS_DIR:END -->

## HARNESS_AGENTS_DIR

Project agent folder, repo-relative.

<!-- HARNESS_AGENTS_DIR:BEGIN -->
.claude/agents
<!-- HARNESS_AGENTS_DIR:END -->

## HARNESS_LEAD_MESSAGE

Phrase after "Never" in shared.md: the way an agent messages the Lead mid-task.

<!-- HARNESS_LEAD_MESSAGE:BEGIN -->
message the Lead (`SendMessage`)
<!-- HARNESS_LEAD_MESSAGE:END -->

## HARNESS_MESSAGE_AGENT

How the Lead sends a message to a running or finished agent (inside backticks in core).

<!-- HARNESS_MESSAGE_AGENT:BEGIN -->
SendMessage to <agent id or name>
<!-- HARNESS_MESSAGE_AGENT:END -->

## HARNESS_GUARD_REF

Phrase after "Destructive-guard" in shared.md naming the installed guard.

<!-- HARNESS_GUARD_REF:BEGIN -->
PreToolUse hook (`.claude/hooks/destructive_guard.py`, registered in `.claude/settings.json` for the Bash and PowerShell tools)
<!-- HARNESS_GUARD_REF:END -->

## HARNESS_PACK_SKILL_READ

How blender-modeler reads a Blender pack skill (inside backticks).

<!-- HARNESS_PACK_SKILL_READ:BEGIN -->
read ~/.claude/skills/blender-<name>/SKILL.md
<!-- HARNESS_PACK_SKILL_READ:END -->

## HARNESS_RULES_REF

Where the project rules live, for the user-level escalation role.

<!-- HARNESS_RULES_REF:BEGIN -->
CLAUDE.md, .claude/rules/*.md
<!-- HARNESS_RULES_REF:END -->

## HARNESS_MCP_RECONNECT

Command the user uses to reconnect MCP servers (inside backticks).

<!-- HARNESS_MCP_RECONNECT:BEGIN -->
/mcp
<!-- HARNESS_MCP_RECONNECT:END -->

## HARNESS_TOOLS_LABEL

Tools whose inconveniences go to the tool issues log.

<!-- HARNESS_TOOLS_LABEL:BEGIN -->
Claude Code
<!-- HARNESS_TOOLS_LABEL:END -->

## HARNESS_NEW_SESSION

How the user starts a fresh session (inside parentheses).

<!-- HARNESS_NEW_SESSION:BEGIN -->
`/clear`, or `/compact` to carry a summary
<!-- HARNESS_NEW_SESSION:END -->

## HARNESS_SESSION_HANDOVER

Item 3 of `CLAUDE.md` 「Session start」: how work carries over between sessions (the `DOCS/HANDOVER.md` file).

<!-- HARNESS_SESSION_HANDOVER:BEGIN -->
3. Handover: at session start read `DOCS/HANDOVER.md` (the previous session's handover), move what it lists into the plan, `DOCS/STATUS.md` or design docs, then empty those sections (`없음`). At session end (the user ends the session, you stop mid-batch, or compaction is near) overwrite its 「인계」 sections as that file describes. Facts with evidence only; never mark a checklist row 통과 from it.
<!-- HARNESS_SESSION_HANDOVER:END -->

## HARNESS_GENERIC_AGENT

Bundled general-purpose agent name (inside backticks).

<!-- HARNESS_GENERIC_AGENT:BEGIN -->
general-purpose
<!-- HARNESS_GENERIC_AGENT:END -->

## HARNESS_SPAWN_HOW

How the Lead starts an agent (Agents section title).

<!-- HARNESS_SPAWN_HOW:BEGIN -->
Agent tool, `subagent_type` field
<!-- HARNESS_SPAWN_HOW:END -->

## HARNESS_EXPLORER_NOTE

Note after the explorer row (inside parentheses).

<!-- HARNESS_EXPLORER_NOTE:BEGIN -->
cheap scout; the bundled `Explore` is the generic one and starts without `CLAUDE.md`
<!-- HARNESS_EXPLORER_NOTE:END -->

## HARNESS_ESCALATION_NOTE

Note after the escalation row (inside parentheses).

<!-- HARNESS_ESCALATION_NOTE:BEGIN -->
user level, `~/.claude/agents/escalation.md`, `opus` at high effort
<!-- HARNESS_ESCALATION_NOTE:END -->

## HARNESS_AGENT_STATUS_READ

What the Lead reads to tell the user what an agent is doing.

<!-- HARNESS_AGENT_STATUS_READ:BEGIN -->
the `/tasks` list (running agents, their model and effort)
<!-- HARNESS_AGENT_STATUS_READ:END -->

## HARNESS_PARALLEL_BATCH

Sentence: how to start independent items together.

<!-- HARNESS_PARALLEL_BATCH:BEGIN -->
Put several Agent tool calls in one message for independent items.
<!-- HARNESS_PARALLEL_BATCH:END -->

## HARNESS_SCRATCH

Prefix of the scratch location for the dream file (`.hub/scratch/` is git-ignored; `.claude/` paths are protected paths that prompt on write).

<!-- HARNESS_SCRATCH:BEGIN -->
.hub/scratch/
<!-- HARNESS_SCRATCH:END -->

## HARNESS_AGENT_LIVENESS

Where to check whether an agent is still live (inside parentheses).

<!-- HARNESS_AGENT_LIVENESS:BEGIN -->
the `/tasks` list
<!-- HARNESS_AGENT_LIVENESS:END -->

## HARNESS_LEAD_RESEARCH

Lead file, Who you are: continues "plain web searches" with who does research, plus trivial-step exceptions.

<!-- HARNESS_LEAD_RESEARCH:BEGIN -->
and reading documentation ({{ENGINE}}, Claude Code) go to `Explore` (read-only) or `general-purpose`.
Claude Code behaviour questions are answered from the official documentation, not from memory.
Exception: a trivial step with a few lines of output, such as one status command, you may run
yourself. Anything whose output may be long goes to an agent.
<!-- HARNESS_LEAD_RESEARCH:END -->

## HARNESS_LEAD_IMAGE_PREVIEW

Lead file bullet: how to show an image to the user beside the chat.

<!-- HARNESS_LEAD_IMAGE_PREVIEW:BEGIN -->
- When a report carries an image for the user to judge (a Blender compare/review sheet, a
  generated reference image, an engine screenshot), give the user its path and ask them to open
  it (Windows: `start <path>` in the terminal). Open one sheet at a time: the compare sheet when
  there is one, and list any other images as paths.
<!-- HARNESS_LEAD_IMAGE_PREVIEW:END -->

## HARNESS_LEAD_ROW_GENERIC

Agents table row for non-engine work (bundled generic agent).

<!-- HARNESS_LEAD_ROW_GENERIC:BEGIN -->
| Non-engine scripts, tooling, web or UI pages | `heavy-worker`; brief only the relevant files and checks |
<!-- HARNESS_LEAD_ROW_GENERIC:END -->

## HARNESS_LEAD_ROW_SECURITY

Agents table row for security review; empty: Claude Code bundles no security-review agent.

<!-- HARNESS_LEAD_ROW_SECURITY:BEGIN -->
<!-- HARNESS_LEAD_ROW_SECURITY:END -->

## HARNESS_LEAD_MODEL_NOTE

Paragraph under the Agents table on model families.

<!-- HARNESS_LEAD_MODEL_NOTE:BEGIN -->
Every role runs on a Claude model here (`haiku`, `sonnet`, `opus` or the `MODEL_*` id, by class), so
`{{AGENT_PREFIX}}-reviewer` is the same model family as the author. When the user wants a second
opinion from another vendor, ask them to run it in that vendor's tool; this kit does not wire it in.
<!-- HARNESS_LEAD_MODEL_NOTE:END -->

## HARNESS_LEAD_SOURCE_RESEARCH

Delegation bullet on answering harness behavior questions from source.

<!-- HARNESS_LEAD_SOURCE_RESEARCH:BEGIN -->
- Claude Code behaviour questions are answered from the official documentation
  (`https://code.claude.com/docs/llms.txt` is the page index), not from memory. Briefs name the
  page and ask for `claude --version` first, because behaviour changes between versions. This
  research goes to `general-purpose`.
<!-- HARNESS_LEAD_SOURCE_RESEARCH:END -->

## HARNESS_LEAD_JUDGE

First line(s) of the Judge section: what the judge is in this harness.

<!-- HARNESS_LEAD_JUDGE:BEGIN -->
There is no judge model in {{HARNESS_NAME}}. The judged rules are self-checks (the "Self-check before
you send" lists in `.claude/rules/shared.md` and in this file), and the model screen of the evidence
gate is skipped.
<!-- HARNESS_LEAD_JUDGE:END -->

## HARNESS_JUDGE_SCREEN

evidence-gate steps 2-3 and the semantic screen section.

<!-- HARNESS_JUDGE_SCREEN:BEGIN -->
2. There is no judge model in {{HARNESS_NAME}}: the semantic screen is skipped. Write "Judge screen:
   skipped (no judge model in Claude Code)" in the output. Skipped is never read as pass or fail.
3. Name the claimed `통과`/`실패` rows in the `{{AGENT_PREFIX}}-reviewer` final-check brief with
   the instruction to compare each row's evidence with the item: a concrete artifact (log path,
   test name, record file, observed value) that directly supports the claimed result; for a
   `BUG-` row, a regression test name. Human rows are never judged.
<!-- HARNESS_JUDGE_SCREEN:END -->

## HARNESS_RULES_AUDIT_SOURCES

game-dream rules audit: which instruction files to read and who reads what.

<!-- HARNESS_RULES_AUDIT_SOURCES:BEGIN -->
Read `CLAUDE.md`, `.claude/rules/*.md`, `.claude/agents/*.md`, `.claude/settings.json` and
`~/.claude/CLAUDE.md`. Remember who reads what: a custom subagent receives `CLAUDE.md` (its
"Lead only" part is marked as not for it), `~/.claude/CLAUDE.md`, the rules files without `paths`
and its own agent file; the built-in `Explore` receives none of the instruction files. Append
`## Rules audit` to the dream file:
<!-- HARNESS_RULES_AUDIT_SOURCES:END -->

## HARNESS_GITIGNORE_HEADER

First lines of the .gitignore secrets section.

<!-- HARNESS_GITIGNORE_HEADER:BEGIN -->
# --- GameDevHub: Claude Code secrets safety net ---
# Claude Code keeps its login in ~/.claude (outside the repo) and keys in environment variables.
<!-- HARNESS_GITIGNORE_HEADER:END -->

## HARNESS_GITIGNORE_SECRETS

Harness secret and personal paths to ignore (`.claude/settings.local.json` is already in the template).

<!-- HARNESS_GITIGNORE_SECRETS:BEGIN -->
CLAUDE.local.md
.hub/scratch/
<!-- HARNESS_GITIGNORE_SECRETS:END -->

## HARNESS_MCP_AFTER_RESTART

Lines appended to the Unreal Lead lifecycle line about `unreal-mcp`: what happens after an MCP server process
restarts (editor relaunch) and when to ask the user to reconnect. Indented two spaces (continues a list item).
Source: https://code.claude.com/docs/en/mcp.md "Automatic reconnection" (checked 2026-11-10; recheck after an upgrade).

<!-- HARNESS_MCP_AFTER_RESTART:BEGIN -->
  Claude Code reconnects a dropped HTTP server by itself: five tries with doubling delay (1 s up to 16 s),
  then it marks the server failed. After the editor is back, make the first call (`list_toolsets`) within
  that window. If the call fails, ask the user for `/mcp`, select `unreal-mcp` and choose Reconnect.
<!-- HARNESS_MCP_AFTER_RESTART:END -->

## HARNESS_UNITY_SKILLS_INSTALL

Steps that install Unity's official skills into the project's `.claude/skills/` (`engines/unity/official-skills.md`).

<!-- HARNESS_UNITY_SKILLS_INSTALL:BEGIN -->
  1. (AI) 설치기를 돌린다. 먼저 사용자에게 한 줄로 알린다:

     ```text
     python "$KIT/engines/unity/tools/install_official_skills.py" --harness claude-code
     ```

     기대: 끝 줄 `official-skills OK (N skills, commit fb5e63e2f3, ...)`. 안 되면: `error: download failed`는 인터넷과 프록시(`HTTPS_PROXY`)를 보고 한 번만 다시 한다.
     같은 오류가 또 나면 blocked로 보고한다. `exists and is not from this installer`는 같은 이름의 다른 폴더가 있다는 뜻이다: 사용자에게 묻고, 허락할 때만 `--force`.
  2. 확인 방법: 같은 명령에 `--verify`를 붙인다(`official-skills OK`). 그리고 **새 Claude Code 세션**에서 `/skills`에 `unity-cli`, `ui`, `new-unity-project` 등이 보인다.
     Claude Code는 프로젝트 `.claude/skills/`를 읽는다. 이 키트는 실제로 돌려 보지 않았다 `미확인`.
  3. 스킬은 프로젝트 `.claude/skills/`에만 깔리고 사용자 폴더에는 아무것도 생기지 않는다. 설치기가 `.claude/skills/.gitignore`를 써서 Unity 스킬은 커밋되지 않는다: `git status`에는 `.claude/skills/.gitignore`만 보여야 한다.
  4. 대안(자동 갱신, 커밋 고정 없음 `미확인`): Claude Code 안에서 `/plugin marketplace add Unity-Technologies/unity-agent-plugin`, `/plugin install unity@unity-agent-plugin`
     (확인 `/unity:`와 `/plugin`). 1번과 같이 쓰지 않는다. 범위는 기본이 user이고 `--scope local`이면 이 저장소에만 쓴다(`.claude/settings.local.json`).
     `--scope project`는 `.claude/settings.json`을 고쳐서 어댑터의 `--check`가 `differs`를 낸다.
<!-- HARNESS_UNITY_SKILLS_INSTALL:END -->

## HARNESS_UNREAL_EPIC_PLUGIN

Optional Epic Unreal plugin on Claude Code (`engines/unreal/epic-skills.md`).

<!-- HARNESS_UNREAL_EPIC_PLUGIN:BEGIN -->
  1. (AI, 사용자가 원할 때만) Claude Code 안에서:

     ```text
     /plugin install unreal-engine-skills-for-claude-code@claude-plugins-official
     ```

     마켓이 없다고 하면 먼저 `/plugin marketplace add anthropics/claude-plugins-official`. 범위는 사용자가 정한다(user, project, local). `project`는 `.claude/settings.json`을 고쳐 어댑터의 `--check`가 `differs`를 낸다.
  2. 확인 방법: `/plugin`의 Installed 탭에 `unreal-engine-skills-for-claude-code`가 enabled다. `/mcp`에 키트의 `unreal-mcp`가 그대로 있다. `미확인`(설치해 보지 않았다).
  3. 키트 `.mcp.json`을 그대로 쓴다. 에디터 콘솔 `ModelContextProtocol.GenerateClientConfig`를 돌리지 않는다(`agent-audio` 항목이 사라진다).
  4. `where bash`가 없으면 SessionStart 훅만 안 돈다. 그대로 둔다.
<!-- HARNESS_UNREAL_EPIC_PLUGIN:END -->

## HARNESS_COMMUNITY_SKILLS

Optional community skill pack on Claude Code (`docs/install/README.md`, section 선택 스킬 팩).

<!-- HARNESS_COMMUNITY_SKILLS:BEGIN -->
- 설치(플러그인 묶음. 전부(`gamedev`)나 `disciplines`, `genres`, `workflows` 묶음은 깔지 않는다):

  ```text
  claude plugin marketplace add gamedev-skills/awesome-gamedev-agent-skills
  claude plugin install router@awesome-gamedev-agent-skills
  claude plugin install {{ENGINE_ID}}@awesome-gamedev-agent-skills
  ```

  묶음 이름이 엔진 이름과 같다는 것은 팩 문서의 예(`godot | unity | unreal ...`)로 읽었다. 범위는 기본 user이고, 이 저장소에만 쓰려면 `--scope local`.
  어떤 스킬이 부딪히는지는 `docs/install/README.md` 「선택 스킬 팩」의 표를 따른다.
- 확인 방법: `claude plugin list`에 두 묶음이 있고, 새 세션 `/skills`에 `router`와 엔진 스킬이 보인다. 직접 부를 때는 `/<묶음>:<스킬>`. `미확인`.
- 끄기: `claude plugin uninstall <묶음>@awesome-gamedev-agent-skills`. 고정 버전은 확인하지 못했다 `미확인`.
<!-- HARNESS_COMMUNITY_SKILLS:END -->
