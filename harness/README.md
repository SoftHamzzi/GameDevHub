# harness/: the adapter contract

The kit has a harness-neutral core and one adapter per AI coding tool ("harness"). The core says *what* the
project's AI setup is (roles, rules, skills, the destructive-command guard, workflow docs). An adapter says
*how* one harness gets it (file names, frontmatter, model ids, hook form, setup steps).

| Harness | Folder | `HARNESS` value | State |
|---|---|---|---|
| omp (oh-my-pi) | [`omp/`](omp/README.md) | `omp` | working; the reference adapter |
| Claude Code | [`claude-code/`](claude-code/README.md) | `claude-code` | skeleton: target list, slots |
| Codex CLI | [`codex/`](codex/README.md) | `codex` | skeleton: target list, slots |
| Mixdog (Desktop app) | [`mixdog/`](mixdog/README.md) | `mixdog` | skeleton: target list, slots |

`BOOTSTRAP.md` step 0 routes the user to one adapter. Every adapter must follow this file. When this file and an
adapter disagree, this file wins; change it here first.

Language: this contract and every rendered agent/rule text are English. Adapter READMEs are setup docs for the
user and the Lead and are written in Korean like the rest of the kit's human docs; identifiers, file names and
commands stay as they are.

## 1. What the core provides

| Path | What | Adapter duty |
|---|---|---|
| `core/roles/*.md`, `core/roles/engine/*.md` | Role files: neutral header (§2) + English body | Render each to the harness's agent format (§2, §3) |
| `core/rules/shared.md` | Rules every agent gets on every turn | Deliver to every subagent (and the Lead) |
| `core/rules/lead.md` | The Lead's rules (who delegates, phases, briefs, models) | Deliver to the main session only |
| `core/rules/user.md` | User preferences (§1 values with defaults, §2 body with slots) | `install.py user` writes it to the user-level file (§7) |
| `core/rules/conditional/*.md` | Rules that fire on a trigger (header §4) | Native conditional rule, hook, or the fallback in §4 |
| `engines/<e>/rules/*.md` | Engine code rule (`description` + `globs` header) | File-scoped rule or always-on text (§4.2) |
| `core/skills/<name>/` | Skills (`SKILL.md` with `name` + `description`, helper `.py`) | Install where the harness finds skills |
| `core/guards/destructive.spec.json` | Destructive-command guard spec | Implement and pass every case (§8) |
| `templates/project/CLAUDE.md.tmpl`, `AGENTS.md.tmpl`, `root.mcp.json.tmpl` | Project files with slots | Render (values + harness blocks) |
| `templates/project/gitignore.append` | `.gitignore` lines | Provide `HARNESS_GITIGNORE_HEADER`, `HARNESS_GITIGNORE_SECRETS` |
| `core/workflow/`, `core/art/`, `core/audio/` | Human docs, harness-neutral | Nothing (they point to the harness README for harness steps) |
| `engines/<e>/adapter.md`, `agent-blocks.md`, `blender-export.md` | Engine values and blocks | Load as blocks before rendering |

Core text never names a harness, its folders, its commands or its URL schemes. Where a role, rule or skill
needs one, it uses a `{{HARNESS_*}}` slot (§5) or a reference token (§6). Check: §10.

## 2. Role header

Each role file starts with a YAML-like header between `---` lines. One `key: value` per line; a value may
continue on indented lines (the raw text is kept, e.g. the reviewer's schema). Values may contain
`{{NAME}}` placeholders (filled after the header is converted).

| Key | Required | Value |
|---|---|---|
| `role` | yes | Agent name after values, e.g. `{{AGENT_PREFIX}}-explorer`, `writer`. File name = role + `.md` (or the harness's extension) |
| `description` | yes | One line: when the Lead picks this role. Kept raw |
| `tool-class` | yes | One of the tool classes below |
| `tool-extras` | no | List `[a, b]` of extra tools from the extras below |
| `model-class` | yes | One of the model classes below |
| `effort-class` | yes | `low`, `medium` or `high` (reasoning effort) |
| `preload-skills` | no | List of skills loaded at agent start (`[blender-core]`) |
| `requires` | no | Optional section the role belongs to (`art`): install only when that section is on |
| `install-scope` | no | `user`: installed in the user layer (all projects), not the project. Default project |
| `output-schema` | no | Structured final output (raw YAML schema). Harness without structured output: append the schema to the body as "End with exactly this structure" |

Tool classes (what the agent may do):

| Class | Meaning |
|---|---|
| `read-only` | Read, search and list files. No shell, no edits |
| `read-shell` | `read-only` plus the shell (to run checks). No file edit tools |
| `edit-docs` | Read, search, edit and write files. No shell |
| `edit` | Read, search, edit, write and the shell |
| `all` | Every tool the harness has |

Tool extras: `ast-edit` (syntax-aware rewrite), `eval` (code cell / REPL), `debug` (debugger), `web-search`,
`image-generation`. A harness without the tool drops the extra and the adapter README says so.
A harness without a matching permission set may also map `read-shell`, `edit-docs` and `preload-skills` to the
nearest thing it has, or drop `tool-extras` entirely; the adapter README lists each case in 「알려진 차이」.

Model classes (which model tier; the user's accounts decide the actual model):

| Class | Used for | omp |
|---|---|---|
| `light` | Doc writing, simple edits | `@light` |
| `worker` | Exploration, QA, routine work | `@worker` |
| `heavy` | Implementation, root-cause work | `@heavy` |
| `heavy-high` | The hardest implementation (engine heavy-worker, Blender modeling) | `@heavy_high` |
| `review` | Final review, ideally another vendor's model | `@review` |
| `security` | Security review | `@security` |
| `escalation` | A problem that failed twice | `@slow` |

## 3. Class mappings per harness

Each adapter fills its column in its own README ("역할과 모델" section) and in its renderer. The omp column is
the reference (`harness/omp/install.py`).

| Class | omp | Claude Code | Codex CLI | Mixdog |
|---|---|---|---|---|
| tool `read-only` | `tools: read, find, grep, glob` | (adapter) | (adapter) | (adapter) |
| tool `read-shell` | `+ bash` | (adapter) | (adapter) | (adapter) |
| tool `edit-docs` | `read, edit, write, grep, find, glob` | (adapter) | (adapter) | (adapter) |
| tool `edit` | `read, edit, write, bash, grep, find, glob` | (adapter) | (adapter) | (adapter) |
| tool `all` | no `tools` line | (adapter) | (adapter) | (adapter) |
| models | `model: "@<role>"` + project `modelRoles` | (adapter) | (adapter) | (adapter) |
| model value keys | `MODEL_*` | `MODEL_*` when it is an `anthropic/<id>` value, else the alias `haiku` / `sonnet` / `opus` | `CODEX_MODEL_<CLASS>` (optional; defaults in `harness/codex/install.py`) | none: `model-class` goes into the agent header and the setup prompt routes it with `list_models` |
| effort | `thinking-level: <effort>` | (adapter) | (adapter) | (adapter) |

Model ids never go into core files. They live in the adapter's settings template or renderer, filled from the
adapter's model value keys above (`PLACEHOLDERS.md` 1.6), so a user changes them in one place. `MODEL_*` are
omp's keys; another harness reads them only where its row says so.

## 4. Rules

### 4.1 Conditional rule header (`core/rules/conditional/*.md`)

| Key | Value |
|---|---|
| `description` | One line: what the rule guards |
| `kind` | `judged` (a model judges the text against `question`) or `pattern` (a regex on `match`) |
| `applies-to` | `all` (every agent) or `lead` (main session only) |
| `match-on` | `text` (the agent's own message), `tool-call` (a tool call's arguments, e.g. written file text), `file-path` (a touched file path) |
| `trigger` | Plain words: when the rule should fire |
| `match` | Regex that pre-filters (judged) or decides (pattern). Raw, may hold `{{NAME}}` values |
| `question` | Judged only: the yes/no question for the judge |
| `files` | Optional glob list limiting `tool-call` rules to files (`[{{GAME_TEXT_GLOBS}}]`) |

The body is the reminder text injected when the rule fires.

Delivery, in order of preference:
1. The harness has conditional rules of the same kind: render to them (omp: TTSR rules in `.omp/rules/`).
2. `pattern` rules on `tool-call` / `file-path`: a pre-tool hook that matches `match` (and `files`) and
   returns the body as the denial reason or an added message.
3. Fallback: append the rule body to the always-on rule text (shared rules for `all`, lead rules for `lead`)
   under "Self-check before you send", with the `trigger` as its first line. The adapter README lists which
   rules took the fallback.

### 4.2 Engine code rules (`engines/<e>/rules/*.md`)

Header `description` + `globs` (file-scoped). Render to the harness's path-scoped rule if it has one;
otherwise reference the file from the shared rules ("Read `<path>` before editing `<globs>`") and install it
at the path the adapter README names.

### 4.3 Shared and lead rules

`core/rules/shared.md` must reach every subagent on every turn (the harness's always-on project instructions
for subagents). `core/rules/lead.md` goes into the Lead's instruction file only; the omp template
`harness/omp/templates/AGENTS.md.tmpl` puts it under the project header via the `{{KIT_LEAD_RULES}}` block.
If a harness gives subagents the same instruction file as the Lead, the adapter puts the lead rules in a part
only the Lead reads (or prefixes it "Lead only") and says so in its README.

## 5. Harness blocks (`harness/<name>/blocks.md`)

Each adapter has a `blocks.md` in the engine block format (`<!-- NAME:BEGIN -->` ... `<!-- NAME:END -->`,
`engines/README.md` §3). Every name below must be present; a block may be empty only where marked. Inline
slots sit inside a sentence: one line, no trailing period. Line slots stand alone on their line; an empty
block deletes the line.

| Slot | Form | Used in | Meaning (omp value) |
|---|---|---|---|
| `HARNESS_NAME` | inline | shared, lead, evidence-gate, `CLAUDE.md`, `AGENTS.md` | Harness name in prose (`omp`) |
| `HARNESS_LEAD_FILE` | inline path | shared, game-dream, user | The Lead's instruction file (`.omp/AGENTS.md`) |
| `HARNESS_SHARED_RULES_FILE` | inline path | writer, lead, `CLAUDE.md`, `AGENTS.md` | The installed shared rules (`.omp/RULES.md`) |
| `HARNESS_USER_PREFS_FILE` | inline path | lead, user, `CLAUDE.md` | User-level preferences file (`~/.omp/agent/AGENTS.md`) |
| `HARNESS_USER_PREFS_REACH` | lines | user | Which sessions get the user preferences file (omp: Lead sessions only, not task subagents) |
| `HARNESS_SKILLS_DIR` | inline path | evidence-gate | Installed skills folder (`.omp/skills`) |
| `HARNESS_AGENTS_DIR` | inline path | blender-modeler-ref | Installed agents folder (`.omp/agents`) |
| `HARNESS_RULES_REF` | inline | escalation | How a user-level agent names the project rules (`RULES.md, rule:// files`) |
| `HARNESS_LEAD_MESSAGE` | inline, own formatting | shared | How an agent messages the Lead (`` `write agent://<id>` (including `?progress`) ``) |
| `HARNESS_MESSAGE_AGENT` | inline | lead | How the Lead messages a running agent (`write agent://<id>`) |
| `HARNESS_GUARD_REF` | inline, own formatting | shared | Where the guard lives (extension path) |
| `HARNESS_MCP_RECONNECT` | inline | qa, Unreal rule lines | User action that reconnects MCP servers (`/mcp reload`) |
| `HARNESS_MCP_AFTER_RESTART` | lines (two-space indent) | Unreal lead lifecycle lines | What happens after an MCP server restarts and when to ask for a reconnect |
| `HARNESS_GENERIC_AGENT` | inline | lead, game-dream | The bundled general-purpose agent (`task`) |
| `HARNESS_SPAWN_HOW` | inline | lead | How the Lead starts an agent (`task tool, `agent` field`) |
| `HARNESS_PARALLEL_BATCH` | inline sentence | lead | How to start independent agents in parallel |
| `HARNESS_AGENT_STATUS_READ` | inline, own formatting | lead | How the Lead reads a running agent's progress |
| `HARNESS_AGENT_LIVENESS` | inline, own formatting | game-dream | Where a dream run checks agent liveness |
| `HARNESS_NEW_SESSION` | inline, own formatting | lead | Commands for a fresh session / handoff |
| `HARNESS_SESSION_HANDOVER` | lines | `CLAUDE.md` | Item 3 of 「Session start」: how work carries over between sessions (omp: STATUS card plus `/handoff`, no file; others: `DOCS/HANDOVER.md`) |
| `HARNESS_TOOLS_LABEL` | inline | lead | Tool names in "questions about <tools>" (`Tern or omp`) |
| `HARNESS_EXPLORER_NOTE` | inline | lead | Parenthesis after the explorer row |
| `HARNESS_ESCALATION_NOTE` | inline | lead | Parenthesis after the escalation row |
| `HARNESS_SCRATCH` | inline prefix | game-dream | Scratch artifact prefix (`local://`), then `dream-<YYYYMMDD>.md` |
| `HARNESS_PACK_SKILL_READ` | inline | blender-modeler | How to read a hidden pack skill (`read skill://blender-<name>`) |
| `HARNESS_LEAD_RESEARCH` | inline continuation | lead | Continues "...plain web searches" with who does research |
| `HARNESS_LEAD_IMAGE_PREVIEW` | lines | lead | How the Lead shows an image to the user |
| `HARNESS_LEAD_ROW_GENERIC` | table row, may be empty | lead | Delegation row for the generic agent |
| `HARNESS_LEAD_ROW_SECURITY` | table row, may be empty | lead | Delegation row for a bundled security reviewer |
| `HARNESS_LEAD_MODEL_NOTE` | lines, may be empty | lead | Which vendor's models do what |
| `HARNESS_LEAD_SOURCE_RESEARCH` | lines, may be empty | lead | Where harness behaviour questions are answered |
| `HARNESS_LEAD_JUDGE` | lines | lead | The judge model for judged rules, or "no judge: self-check" |
| `HARNESS_JUDGE_SCREEN` | lines | evidence-gate | Steps 2-3 and the semantic screen of the gate |
| `HARNESS_RULES_AUDIT_SOURCES` | lines | game-dream | Which installed files the rules audit reads |
| `HARNESS_GITIGNORE_HEADER` | lines | `gitignore.append` | Comment header of the secrets block |
| `HARNESS_GITIGNORE_SECRETS` | lines, may be empty | `gitignore.append` | Harness secret/cache paths to ignore |
| `HARNESS_UNITY_SKILLS_INSTALL` | lines (two-space indent) | Unity `ENGINE_EXTERNAL_SKILLS` | Steps that install Unity's official skills for this harness, with the check |
| `HARNESS_UNREAL_EPIC_PLUGIN` | lines | Unreal `ENGINE_EXTERNAL_SKILLS` | Whether and how the optional Epic Unreal plugin is installed, with the check |
| `HARNESS_COMMUNITY_SKILLS` | lines | `templates/project/external-skills.md.tmpl` | How to install the optional community skill pack for this harness, with the check |

`harness/omp/blocks.md` is the worked example. A new slot is added here first, then to every adapter.

### 5.1 Engine MCP and LSP blocks

Engines give MCP and LSP servers as JSON members that the adapter places in its own settings files:

- `ENGINE_MCP_BLOCK`: members of an `mcpServers`-style object, `"<name>": { ... }`, each ending in a comma.
  Keys: `type` (`stdio` / `http`), `command`, `args`, `cwd`, `env`, `url`, `timeout`, `enabled`. An adapter whose
  format differs converts the members (parse `{` + block + `"_": {}}` as JSON).
- `ENGINE_ROOT_MCP_JSON`: the whole root `.mcp.json` (same member shape), written as is.
- `LSP_BLOCK`: members of a `servers` object, `"<name>": { "command", "args", "fileTypes"?, "rootMarkers"? }`,
  comma-separated, no trailing comma. A member without `fileTypes`/`rootMarkers` means the well-known defaults of
  that server name, listed in the engine's `lsp*.md` (Unity `omnisharp`: `.cs`/`.csx`, `*.sln`, `*.csproj`).
  `$PID` in `args` stands for the LSP client's process id; an adapter whose client does not substitute it must say
  what it uses. The idle shutdown time belongs to the adapter's template, not to the block. A harness without an
  LSP client skips the block and says so in 「알려진 차이」. A registry without `fileTypes` / `rootMarkers` fields
  (Mixdog `.mixdog/lsp.json`, keyed by language id) maps the server to its language ids and drops the rest; a server
  with no language id there is skipped with a warning (README 「LSP」).

### 5.2 Words engine docs use for harness things

Engine docs (`engines/<e>/*.md`) are harness-neutral too. They use these Korean terms; every adapter README maps
them in its 「엔진 문서 용어」 section:

| Term in engine docs | Meaning | omp |
|---|---|---|
| 하네스 MCP 설정 | Project MCP settings file that holds `ENGINE_MCP_BLOCK` and `agent-audio` | `.omp/mcp.json` |
| 하네스 LSP 설정 (틀) | Project LSP settings file (template) that holds `LSP_BLOCK` | `.omp/lsp.json` (`harness/omp/templates/lsp.json.tmpl`) |
| 설치된 규칙 폴더 | Where conditional and engine rules are installed | `.omp/rules/` |
| 공통 규칙 | The installed shared rules (`HARNESS_SHARED_RULES_FILE`) | `.omp/RULES.md` |
| 설치된 (QA) 에이전트 파일 | The rendered agent file of a role | `.omp/agents/<name>.md` |
| MCP 다시 붙이기 | Reconnecting MCP servers after a server restart (README 「MCP 다시 붙이기」) | `/mcp reload` |
| MCP 목록 | Where the user sees connected MCP servers and their tools | `/mcp` |
| LSP 상태 확인 / LSP 진단 / LSP 다시 시작 | The LSP client's status, diagnostics and restart | `lsp` tool `status` / `diagnostics` / `reload` |
| 한 번 실행 | A non-interactive one-prompt run for checks | `omp -p --no-session --tools=<tools> "<prompt>"` |
| 패턴 규칙 | A conditional rule with `match-on: text` or `tool-call` (§4.1) | TTSR rule |
| 작업 트리 격리 | Per-subagent worktree copies (`TASK_ISOLATION_ENABLED`) | `task.isolation.enabled` |
| AI 도구의 셸 | The shell the agents' shell tool runs | Git Bash (`shellPath`) |

## 6. Reference tokens

Core text names skills and rules with tokens; the adapter renders them last (after values):

| Token | omp | Other harnesses |
|---|---|---|
| `{{skill:NAME}}` | `skill://NAME` | The installed path in backticks-free form (e.g. `.claude/skills/NAME/SKILL.md`) or the harness's skill reference |
| `{{rule:NAME}}` | `rule://NAME` | The installed rule path |

The form in the "Other harnesses" column is the adapter's choice (e.g. a plain skill name, or a rule path such as
`.hub/mixdog/rules/NAME.md`); the adapter README states it.

Tokens are lowercase so the placeholder checks (`{{[A-Z0-9_]+}}`) do not count them. Values may hold tokens
(`ENGINE_CODE_RULE` = `` `{{rule:ue-cpp}}` ``). `tools/render.py` provides `render_tokens(text, form)`.

## 7. Adapter CLI and outputs

Every adapter ships `harness/<name>/install.py` (Python 3.11+, stdlib, imports `tools/render.py`):

```text
python harness/<name>/install.py project --project <dir> [--values <dir>/.hub/values.json] [--off <sections>] [--check]
python harness/<name>/install.py user --home <home> --values <file> [--git-bash <path>] [--address <text>] [--answer-language <text>] [--check]
```

- `ENGINE_ID` and `AGENT_PREFIX` come from the values file; `--off` is the `OFF` list (`art,audio,lfs,multi-account`).
- Rendering is in memory, in this order: blocks (engine `adapter.md`, `agent-blocks.md`, `blender-export.md`
  when art is on, `harness/<name>/blocks.md`) with `render.fill_all`; then the role/rule header conversion;
  then `render.fill_values` (optional sections, values); then `render.render_tokens`.
- `project` writes nothing and exits 1 when a `{{NAME}}` or token or section marker is left, a required block
  is missing, or any target file exists (it lists them). Otherwise it writes all files and prints
  `wrote <path>` per file and `<name> project OK (...)`.
- `user` never overwrites: an existing file prints `EXISTS <path>: ...` and is skipped (exit 0). It writes the user
  preferences from `core/rules/user.md` §2 (blocks first, then values) to `HARNESS_USER_PREFS_FILE`. Values: the
  §1 table of `core/rules/user.md`, overlaid by the §1 table of `personal/USER.md` when that file exists (the owner's
  private copy only, never in the zip), then `--address` / `--answer-language`, then `DOC_LANGUAGE` from `--values`.
  It also writes the `escalation` role and the harness's user settings.
- `--check` writes nothing; prints `same` / `differs` / `missing` per file and `check OK: every file matches`
  or `check FAIL: ...`; exit 0 only when all match. BOOTSTRAP 9.1 runs it.

What `project` must produce (the adapter README lists the exact paths, "설치되는 파일"). A harness whose agents
or skills live outside the project (machine-wide) may install items 1-6 through a generated setup prompt that its
AI follows; the adapter README lists what the prompt creates and where it stops for the human:

1. One agent per role (engine roles with the prefix; `blender-modeler` only with art; `escalation` goes to `user`).
2. The shared rules where every subagent reads them, the lead rules where only the Lead reads them.
3. Conditional and engine rules (§4).
4. Skills: `game-workflow`, `evidence-gate`, `playtest-bug`, `game-dream`; with art also `meshy-handoff`,
   `blender-modeler-ref`. Every `*.md` and `*.py` at depth 1.
5. The guard (§8), on for every session in the project.
6. MCP settings: `agent-audio` (enabled per `AGENT_AUDIO_ENABLED`), the engine MCP block, ElevenLabs as an
   optional disabled entry when the harness can hold one. LSP settings when the harness has an LSP client.
7. `CLAUDE.md`, root `AGENTS.md`, root `.mcp.json` (only when the engine block is non-empty). A harness whose
   own instruction file is root `AGENTS.md` (Codex) merges the Lead rules into it; its README says how. A harness
   whose only project MCP file is the root `.mcp.json` always writes it (it holds agent-audio). A harness that
   cannot read a project `.mcp.json` skips it and says so in 「알려진 차이」.
8. Harness settings (models from the adapter's model value keys, §3; recursion limits, judge, etc.).

A setting that is global in the harness (e.g. Mixdog's active workflow, which applies to every project) is never
changed silently: the adapter or its setup prompt asks the user first.

The adapter owns these files. `BOOTSTRAP.md` owns `DOCS/`, `.gitignore`, `.gitattributes`, the art skeleton and
`TOOLS_DIR`. `.hub/kit-env.sh` and `.hub/values.json` hold the answers (`HARNESS` is in `kit-env.sh`).

Each adapter README has these sections (Korean): 처음부터 (zero state to signed-in harness), 준비물, 사용자 층,
설치되는 파일, 역할과 모델, 로그인, MCP (incl. agent-audio and optional ElevenLabs), MCP 다시 붙이기, LSP, 엔진 문서 용어
(§5.2), 가드, 확인 (the harness part of BOOTSTRAP 9.1/9.2), 알려진 차이 (features the harness lacks and the fallback used).

## 8. Destructive-command guard

The spec is `core/guards/destructive.spec.json` (format: `core/guards/README.md`): block message, patterns,
parsing rules, the temp-dir exception and 153 test cases. omp implements it as an extension
(`harness/omp/extensions/destructive-guard.ts`, 140 bun tests; it also passes every spec case).

Claude Code, Codex CLI and Mixdog share one Python hook guard, `core/guards/destructive.py` (tests
`core/guards/test_destructive.py`). Its contract:

- Invocation: the harness runs it as a pre-tool hook for the shell tool, `python <guard>.py`, with one JSON
  object on stdin.
- Input: the command is `tool_input.command` (Claude Code and Codex hook payloads), else top-level
  `command`. The working directory is `tool_input.cwd`, else top-level `cwd`, else the process cwd. Any other
  payload (not a shell call, no command) is allowed: exit 0, no output.
- Allow: exit 0 with no output.
- Block: exit code 2 with the spec `message` on stderr, and on stdout the JSON
  `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "<message>"}}`.
  A harness that reads only one of the two still blocks.
- Never `ask`: the rule is "report blocked and ask the Lead", not "ask the user to approve".
- Tests: a `unittest` file that loads `destructive.spec.json`, fills the case tokens and runs every case
  through the same function the hook uses, plus the junction case.
- Path convention: the adapter copies `core/guards/destructive.py` unchanged into its own guard folder (Claude
  Code `.claude/hooks/destructive_guard.py`, Codex `.codex/hooks/destructive_guard.py`, Mixdog the plugin's
  `guards/destructive.py`) and points the hook at that copy;
  each adapter README names the exact path.
- Mixdog: register it with `add_hook_rule` (data-dir hooks) or ship it in a plugin `hooks/hooks.json`, not in a
  project `.mixdog/hooks.json` (needs `trustedProjects`, which has no setup action). See `mixdog/README.md`.

## 9. `docs/install/` and placeholders in install docs

`docs/install/` holds the zero-state install pages (Korean): a fresh Windows PC, the human installs one
harness and signs in, the AI installs the rest. Index: [`docs/install/README.md`](../docs/install/README.md).

Conventions for every install page and adapter README "처음부터":

- Each step is a row or block with: what, command (or the exact UI path), expected output, failure handling,
  and who does it (`AI` or `사람`). Human steps are only clicks the AI cannot do: installer UAC prompts,
  sign-in, licence or terms acceptance, OAuth "Connect", raising a permission to `allow`, passwords, CAPTCHA, 2FA.
- Machine-specific values use the `{{NAME}}` placeholders of `PLACEHOLDERS.md` (e.g. `{{GIT_BASH}}`,
  `{{BLENDER_EXE}}`); a new name is added to `PLACEHOLDERS.md` §2 first.
- Secrets are never written; pages name the env var or sign-in command only (`ELEVENLABS_API_KEY`,
  `HF_TOKEN` via `hf auth login`).
- Unrun steps are marked `미확인` with what would confirm them; open research is marked
  `<!-- slot: <topic> -->` so the next writer finds it.
- The kit is obtained by unzipping the release zip. No page tells a user to clone a repository or to create a
  GitHub account to get the kit.

## 10. Release zip

Strangers receive the kit as a zip; the git repository is for the owner only. `tools/make_release_zip.py`
(Python 3.11+, stdlib) builds it from the working tree:

```text
python tools/make_release_zip.py [--root <kit dir>] [--out-dir <dir>] [--date YYYYMMDD] [--dry-run] [--strict-links]
```

| Flag | Meaning |
|---|---|
| `--root` | Kit folder (default: the folder above `tools/`) |
| `--out-dir` | Where the zip goes (default: the folder above `--root`) |
| `--date` | `YYYYMMDD` in the file name (default: today) |
| `--dry-run` | List what would be packed and excluded; write no zip |
| `--strict-links` | A broken link in the entry docs is an error (exit 1) |

- Output: `GameDevHub-<YYYYMMDD>.zip` with one top folder `GameDevHub/`.
- Excluded folders: `.git/`, `_work/`, `personal/` (the owner's values; the neutral user preferences are
  `core/rules/user.md`), caches (`__pycache__`, `.pytest_cache`,
  `.mypy_cache`, `.ruff_cache`), virtual environments (`.venv`, `venv`), `node_modules`. `examples/sample-project/README.md` is packed
  (user decision 167, 2026-11-10); it holds only project-relative paths and no private data.
- Excluded files: `*.pyc`, `.env`, `.env.*`, `*.local.*`, `agent.db*`, OS junk, earlier `GameDevHub-*.zip`, every glob
  in `tools/release-exclude` (one per line, `#` comments), and anything that looks secret by name (`*.pem`, `*.key`,
  `id_rsa*`, `credentials*.json`, ...) or by content (provider token shapes, private-key headers; text files up to 1 MB).
  The excluded list is printed at the end.
- Link check: every relative markdown link in `README.md`, `BOOTSTRAP.md`, `CHANGELOG.md` and `docs/install/*.md`
  must resolve inside the zip. So these files never link into `personal/` or `_work/`.

Check before shipping (writes nothing):

```bash
python tools/make_release_zip.py --dry-run --strict-links
```

## 11. Checks every adapter must keep green

1. Core and engine neutrality: `LC_ALL=C.UTF-8 grep -rnP '\.omp|(?<![A-Za-z0-9_-])omp(?![A-Za-z0-9_])|skill://|rule://|agent://|TTSR|ttsr|thinking-level|autoloadSkills|modelRoles' core engines`
   prints nothing (`docs/lessons.md` is kit history and lives outside `core/`). Use the lookarounds, not `\b`:
   with a UTF-8 locale `\b` sees no boundary in `omp는`, so Korean particles hide hits.
2. `python harness/<name>/install.py project ... --check` after a fresh install: `check OK`.
3. The guard implementation passes every case of `core/guards/destructive.spec.json`.
4. `PLACEHOLDERS.md` §6 check: no name used but not defined.
5. omp: rendering the three engines with all sections on and all off gives the same files as before the
   restructure except the differences listed in `CHANGELOG.md`.
