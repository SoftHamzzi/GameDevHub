# Godot agent blocks

이 파일은 엔진 무관 역할 틀(`core/roles/engine/*.md.tmpl`)과 `core/rules/shared.md`, Lead `AGENTS.md`의
엔진 자리를 Godot 4.x 내용으로 채운다. 형식은 `engines/README.md` §3(표시 줄 `<!-- NAME:BEGIN -->` …
`<!-- NAME:END -->`), 무엇을 쓰는지는 `core/roles/README.md` §3 체크리스트를 따랐다.

- 표시 줄 사이만 렌더러가 가져간다. 각 절의 한국어 설명과 출처는 사람용이다.
- 블록 안의 `{{...}}`는 `adapter.md` 「자리표시자 값」 표에서 부트스트랩 5단계에 채운다.
- 블록은 하위 에이전트용이라 영어다(교훈 L2). 틀이 이미 말하는 일반 자세는 다시 쓰지 않았다(교훈 L12).
- 이 어댑터는 실제 Godot 설치로 돌려 보지 않았다(조사 기반, `adapter.md` 「확인 상태」). 그래서 실제 설치에서
  확인하지 않은 사실은 블록 안에 `(unverified)`를 붙였다. 첫 프로젝트에서 확인되면 표시를 지운다.

Unreal 블록과 가장 크게 다른 점 세 가지와 이유:

1. **엔진 MCP가 없다.** 기본 설정은 MCP 없이 명령줄만 쓴다(이유: `mcp.md` §1). 그래서 탐색 에이전트는 파일만
   읽고, QA는 MCP 대신 `{{TOOLS_DIR}}/godot/*.py` 스크립트로 시험과 플레이 세션을 돌린다.
2. **"빌드"가 없고 "가져오기 새로 고침(refresh)"이 있다.** GDScript는 컴파일하지 않지만, 새 `class_name`, 새
   에셋, 바뀐 `.import` 설정은 에디터나 `--import`가 `.godot/` 캐시를 다시 만들어야 다른 스크립트와 시험이 본다.
   그 일은 Lead만 한다(`build.md`, `editor-lifecycle.md`). 하위 에이전트의 "not built"는 Godot에서 "needs refresh"다.
3. **하위 에이전트가 돌려도 되는 헤드리스 명령이 있다.** 문법 검사(`godot_check.py`)와 단위 시험(`run_tests.py`)은
   에디터를 열지도 가져오기를 하지도 않는 별도 프로세스라 수명 주기 규칙(교훈 L21)과 부딪히지 않는다.

## ENGINE_BLOCK_EXPLORER

탐색 에이전트(읽기 전용). `.tscn`/`.tres`는 텍스트라 grep으로 읽을 수 있다는 것이 Unreal과 다르다.

<!-- ENGINE_BLOCK_EXPLORER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Godot {{ENGINE_VERSION}}, {{ENGINE_LANGUAGE}}):
  - Godot project root: `{{GODOT_PROJECT_DIR}}/` (holds `project.godot`). Inside it: code `src/`, scenes `scenes/`,
    data resources `data/`, sounds `audio/`, translations `locale/`, tests `test/`, third-party addons `addons/`.
    `res://` in any file means `{{GODOT_PROJECT_DIR}}/`.
  - Outside it: design and plans `DOCS/`, source art `{{SOURCE_ART_DIR}}/`, raw sounds `{{SOURCE_AUDIO_DIR}}/`,
    tools `{{TOOLS_DIR}}/`.
- Scenes (`.tscn`), resources (`.tres`), `project.godot`, `*.import` and `export_presets.cfg` are text: grep and
  read them directly. In `.tscn`, `[ext_resource ... path="res://..." id="..."]` lines are dependencies,
  `[node name="X" type="Y" parent="Z"]` lines are the node tree, and `script = ExtResource("id")` attaches a
  script. Binary formats (`.scn`, `.res`, `.mesh`, `.glb`) can only be found by name.
- `.godot/` is a generated import cache: never cite it as a source of truth and never search it.
- No engine MCP: read files only. Behaviour that only a running game shows stays unverified; say so.
- Engine API questions: the class reference at https://docs.godotengine.org/en/stable/classes/ (match the
  version {{ENGINE_VERSION}}); do not guess method names from Godot 3 examples (many were renamed in 4.x).
<!-- ENGINE_BLOCK_EXPLORER:END -->

## ENGINE_BLOCK_WORKER

구현 에이전트. 규칙 파일, 서버 권한의 Godot 표현(`@rpc`, `multiplayer.is_server()`), 데이터 컨테이너(Resource),
에이전트가 직접 돌려도 되는 명령, 시험 이름 규칙.

<!-- ENGINE_BLOCK_WORKER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Godot {{ENGINE_VERSION}}, {{ENGINE_LANGUAGE}}):
  - Read `{{rule:godot-gdscript}}` before editing anything under `{{GODOT_PROJECT_DIR}}/`; its pitfall list is
    binding.
  - Network model: {{NETWORK_MODEL}}. Gameplay state changes only where `multiplayer.is_server()` is true (or
    `is_multiplayer_authority()` for nodes the server owns). Clients call `@rpc("any_peer")` request functions;
    the server validates `multiplayer.get_remote_sender_id()` and the values, then changes state and
    replicates it (`MultiplayerSynchronizer` properties or `@rpc("authority")` calls). Clients send input and
    display.
  - Data lives in Resource (`.tres`) files under `{{GODOT_PROJECT_DIR}}/data/`, typed by a
    `class_name ... extends Resource` script with `@export` fields. Loaded resources are shared: never mutate
    one at runtime; `duplicate()` first.
- You do not open, close or restart the Godot editor and you do not run `--import`, `--build-solutions` or
  exports. When your change adds or renames a `class_name`, adds assets, or changes `.import` settings, report
  "needs refresh" (this is Godot's "not built"); the Lead runs `{{LEAD_BUILD_CMD}}` once for a batch.
- You may run these headless checks yourself (they neither import nor touch the editor):
  - Parse check of changed scripts:
    `python "{{TOOLS_DIR}}/godot/godot_check.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" <files>`
    (exit 0 = all parse, 1 = parse errors listed, 2 = setup; on 2 with ".godot/ import cache missing" report
    "needs refresh").
  - Unit tests: `python "{{TOOLS_DIR}}/godot/run_tests.py" run --godot "{{GODOT_EXE}}" --project
    "{{GODOT_PROJECT_DIR}}" --add {{ENGINE_TEST_FILTER}}/<area>` (RESULT=PASS/FAIL/INVALID; INVALID is not a pass).
- Do not edit files under `addons/` (third-party) or `.godot/` (generated). Keep `.tscn`/`.tres` edits minimal
  and keep their `[ext_resource]` ids consistent; prefer adding nodes in code or in a scene the brief names.
- Tests: gdUnit4 suites in `{{ENGINE_TEST_FILTER}}/<area>/<subject>_test.gd` (areas `rules`, `net`,
  `presentation`; `extends GdUnitTestSuite`, no `class_name`, functions `test_<expected_outcome>`). Assert with
  `assert_int(x).is_equal(y)`, `assert_float(x).is_equal_approx(y, tol)` (unverified: exact assert names per
  gdUnit4 version, check `addons/gdUnit4` in the project).
<!-- ENGINE_BLOCK_WORKER:END -->

## ENGINE_BLOCK_HEAVY

원인 분석 에이전트. WORKER 줄 전부(에이전트는 자기 파일만 받는다) + 증거 위치와 깊은 영역.

<!-- ENGINE_BLOCK_HEAVY:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Godot {{ENGINE_VERSION}}, {{ENGINE_LANGUAGE}}):
  - Read `{{rule:godot-gdscript}}` before editing anything under `{{GODOT_PROJECT_DIR}}/`; its pitfall list is
    binding.
  - Network model: {{NETWORK_MODEL}}. Gameplay state changes only on the server (`multiplayer.is_server()`);
    clients send `@rpc("any_peer")` requests that the server validates with
    `multiplayer.get_remote_sender_id()`; state reaches clients through `MultiplayerSynchronizer` or
    `@rpc("authority")` calls.
  - Loaded resources are shared: never mutate one without `duplicate()`.
- Do not open, close or restart the editor, run `--import`, `--build-solutions` or exports. Report "needs
  refresh" when a new `class_name`, asset or import setting must be picked up; the Lead runs
  `{{LEAD_BUILD_CMD}}`.
- Allowed headless checks: `python "{{TOOLS_DIR}}/godot/godot_check.py" ...` and
  `python "{{TOOLS_DIR}}/godot/run_tests.py" run ...` (same commands as the worker).
- Evidence for root causes:
  - Test and QA runs: `.qa/godot-tests/<stamp>/` (JUnit `report_N/results.xml`, `godot_stdout.log`) and
    `.qa/godot-instances/<stamp>/instance<i>_<role>.log` from multi-instance runs.
  - Game logs: `user://logs/godot.log` (Windows `%APPDATA%/Godot/app_userdata/<project name>/logs/`) when file
    logging is on (unverified: default on for desktop).
  - Your own temporary `print()`/`push_warning()` trace lines; remove them before reporting unless the plan
    keeps them.
- Deep areas and where they are configured:
  - RPC: every `@rpc` function must exist with the same signature on server and client in the same node path,
    or calls fail with a checksum/"node not found" error. `call_local` decides whether the caller also runs it.
  - Replication: `MultiplayerSpawner` (spawn list, spawn path) and `MultiplayerSynchronizer` (replication
    config, visibility, `replication_interval`); late joiners get the spawner/synchronizer state, never past
    RPC calls.
  - Physics: `project.godot` `[physics]` (`common/physics_ticks_per_second`, engine choice Godot Physics vs
    Jolt); `_physics_process` runs at that rate, `_process` per frame.
  - Latency: Godot has no built-in latency simulation; QA uses an OS-level tool (unverified).
- Tests: gdUnit4 suites in `{{ENGINE_TEST_FILTER}}/<area>/<subject>_test.gd` (areas `rules`, `net`,
  `presentation`).
<!-- ENGINE_BLOCK_HEAVY:END -->

## ENGINE_BLOCK_QA

QA는 MCP 대신 스크립트로 시험·플레이 세션을 돌린다. 이 스크립트들은 에디터가 아니라 게임 프로세스나 헤드리스
시험 프로세스를 띄운다. 그래서 역할 틀의 "에디터가 없으면 blocked"는 Godot에서 "가져오기 캐시(`.godot/`)가 없거나
낡았으면 blocked"로 읽는다(블록 마지막 줄). 자세한 설명은 `testing.md`, `qa-quirks.md`.

<!-- ENGINE_BLOCK_QA:BEGIN -->
- Tooling ({{GAME_TITLE}}, Godot {{ENGINE_VERSION}}):
  - No engine MCP. Play sessions and tests are separate processes started by `{{TOOLS_DIR}}/godot/*.py`. They
    never open the editor and never run `--import`; the editor the Lead may have open is left alone.
- Automated tests (gdUnit4, headless):
  `python "{{TOOLS_DIR}}/godot/run_tests.py" run --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}"
  --add {{ENGINE_TEST_FILTER}}/<area>`. Judge only by the summary line `RESULT=PASS|FAIL|INVALID tests=N failures=N
  errors=N skipped=N report=<xml>` and the `FAILED <suite>::<test> | <message>` lines. Exit 0 PASS, 1 FAIL,
  2 INVALID. INVALID (no XML, zero test cases, timeout, crash after passing) is 미확인 with the reason, never
  통과. Skipped tests are listed in the evidence; a skipped tier-1 rule test is 미확인.
- Re-judge a saved report without rerunning: `python "{{TOOLS_DIR}}/godot/run_tests.py" parse <results.xml>`.
- Multi-player play session (1 server + N-1 clients, windows tiled, one log per instance):
  `python "{{TOOLS_DIR}}/godot/run_instances.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}"
  --count {{PLAYER_COUNT}} --duration <s> --scenario <Name> [--headless-server] [--expect-running]`.
  Each instance receives `--instance=<i> --role=server|client --count=N --scenario=<Name>
  --record-dir=<dir>` (read in game with `OS.get_cmdline_user_args()`); scenario scripts write their records
  into `--record-dir`. The script prints `INSTANCE <i> exit=<code|running> error_lines=<n> OK|FAIL` and
  `RESULT=PASS|FAIL`. It stops only its own processes at `--duration`.
- Background throttle: Godot games keep running when unfocused (no editor throttle involved). The editor's
  own "Low Processor Mode" does not affect separate game processes (unverified).
- Latency: no built-in simulation. Use an OS tool only if the plan names one (Windows: clumsy; Linux:
  `tc qdisc add dev lo root netem delay <ms>ms`), record the measured round trip, and remove it after the run
  (unverified).
- Screenshots: windowed instances only (headless has no renderer). Either the scenario saves
  `get_viewport().get_texture().get_image().save_png(<record-dir>/<name>.png)` at the planned moment, or a run
  adds `--write-movie <dir>/frame.png --fixed-fps 60 --quit-after <frames>` for a frame sequence. For a motion
  row turn that sequence into a GIF with the shared tool (not yet run in a real project, 미확인; check the real
  frame file names first): `python "{{TOOLS_DIR}}/frames_to_gif.py" <dir> <dir>/<name>.gif --rate 60 --fps 15
  --pattern "frame%08d.png"`. Name the file path in the evidence column; look and feel rows stay "사람 확인 필요".
- Quirks: read `DOCS/` QA notes and the engine quirk list; record a new quirk there when you hit one.
- If `.godot/` is missing, or the run reports a class/resource that "could not be found" because of a new
  `class_name` or asset, stop and report blocked "needs refresh"; the Lead refreshes.
<!-- ENGINE_BLOCK_QA:END -->

## ENGINE_BLOCK_REVIEWER

검토 에이전트. 규칙 파일 함정, Godot에서의 서버 권한 구멍, Godot에서 흔한 "엔진 내부를 단언하는 시험".

<!-- ENGINE_BLOCK_REVIEWER:BEGIN -->
- Engine context ({{GAME_TITLE}}, Godot {{ENGINE_VERSION}}, {{NETWORK_MODEL}}):
  - Read the Tests section of `CLAUDE.md` and `{{rule:godot-gdscript}}`; check every changed line under `{{GODOT_PROJECT_DIR}}/` against
    the rule's pitfall list (untyped variables where the rule wants static types, `@onready` order, signals
    connected twice, mutated shared Resources, `await` across a freed node, Godot 3 API names).
  - Authority hole = gameplay state written outside `multiplayer.is_server()` / authority checks, an
    `@rpc("any_peer")` function that trusts the caller's values or id without validation, `call_local` on a
    request function so a client changes its own state, or a client-side change to a synchronized property.
  - RPC mismatch = an `@rpc` function added, renamed or changed on one side only (server and client share a
    script in Godot, so look for `if multiplayer.is_server()` branches that define different behaviour).
  - Engine-internal tests to flag: asserting node names generated by the engine (`@Node@123`), child order,
    frame counts or `_process` call counts, signal connection order, `get_instance_id()` values, or timing of
    `queue_free()`. Tests needing a real window, input device or GPU in a headless run are fixture-limit tests.
<!-- ENGINE_BLOCK_REVIEWER:END -->

## ENGINE_RULE_LINES

`RULES.md`에 들어가 **모든 하위 에이전트가 매 요청** 받는다(교훈 L1). 짧게, 엔진 사실만. 수명 주기 줄은 교훈
L21(에디터 수명은 도구로 막을 수 없으니 규칙으로)과 `editor-lifecycle.md`의 이유(같은 `.godot/` 캐시에 두 프로세스가
가져오기를 하면 경합한다).

<!-- ENGINE_RULE_LINES:BEGIN -->
- Data containers: items, prices, probabilities and tuning live in Godot Resource (`.tres`) files, never in
  GDScript or C# constants.
- Editor lifecycle (Godot): only the Lead opens, closes and restarts the Godot editor, runs the import refresh
  (`{{LEAD_BUILD_CMD}}`), C# `--build-solutions`, exports, and reloads the GDScript language server. Subagents
  never do any of this, whatever the brief says, and report "needs refresh" (Godot's "not built") when a new
  `class_name`, asset or import setting must be picked up. Subagents may run the headless checks
  `godot_check.py` and `run_tests.py`; only `{{AGENT_PREFIX}}-qa` runs play sessions (`run_instances.py`).
  If `.godot/` is missing or stale, stop and report blocked.
- Engine internals tests must not assert: engine-generated node names, child order, frame or `_process` call
  counts, signal connection order, instance ids, `queue_free()` timing. A test that needs a window, GPU or
  input device under `--headless` is a fixture-limit test to fix, not a rule to weaken.
<!-- ENGINE_RULE_LINES:END -->

## ENGINE_LIFECYCLE_LINES

Lead `AGENTS.md` 「Editor lifecycle (Lead only)」 절에 덧붙는 줄. Lead만 읽는다. 절차 전체는
`editor-lifecycle.md`, `build.md`.

<!-- ENGINE_LIFECYCLE_LINES:BEGIN -->
- Refresh (Godot's build): `{{LEAD_BUILD_CMD}}`. It closes only the editor this script started (exit 1 when an
  unsaved-changes dialog blocks the close, or when an editor the user opened holds the language-server port),
  runs `--headless --import` (and `--build-solutions` for C#), prints `ERROR:` lines and `REFRESH_OK`, and with
  `--reopen` starts the editor again and waits for `READY ... LSP=127.0.0.1:6005`. No MCP to reconnect; after
  a reopen run the `lsp` tool `reload` if GDScript diagnostics stopped.
- Batch worker reports of "needs refresh" into one refresh, then batch QA runs. Phase 4 (implement) is done
  only when `godot_check.py` passes on all changed scripts and the last refresh printed `REFRESH_OK`.
- Exports (`--export-release "{{GODOT_EXPORT_PRESET}}" <path>`) also import; run them with the editor closed.
- Never run two editors (or an editor and `--import`) on the same project at once: they share the `.godot/`
  cache. If the user has the project open, ask them to save and close it first.
<!-- ENGINE_LIFECYCLE_LINES:END -->
