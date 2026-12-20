# Unreal agent blocks

이 파일은 엔진 무관 역할 틀(`core/roles/engine/*.md.tmpl`)과 `core/rules/shared.md`,
Lead `AGENTS.md`의 엔진 자리를 채운다. 형식은 `engines/README.md` §3(표시 줄 `<!-- NAME:BEGIN -->` …
`<!-- NAME:END -->`)이고, 무엇을 쓰는지는 `core/roles/README.md` §3 체크리스트를 따랐다.

- 표시 줄 사이만 렌더러가 가져간다. 각 절의 한국어 설명과 출처는 사람용이다.
- 블록 안의 `{{...}}`는 `adapter.md` 「자리표시자 값」 표에서 부트스트랩 5단계에 채운다.
- 블록은 하위 에이전트용이라 영어다(교훈 L2). 틀이 이미 말하는 일반 자세(읽기 전용, 보고 형식, 재시도 1회 등)는
  다시 쓰지 않았다. 두 곳에 쓰면 어긋난다.

프로젝트별 물리 설정, 콘솔 명령과 QA 절차는 해당 프로젝트의 계획과 지침에 기록한다.

## ENGINE_BLOCK_EXPLORER

탐색 에이전트(읽기 전용)가 Unreal 프로젝트에서 어디를 보고, MCP로 무엇까지 해도 되는지.
`.uasset`은 바이너리라 텍스트 검색이 안 된다. 그래서 MCP 읽기 호출을 허용한다(바꾸는 호출은 틀이 금지).

<!-- ENGINE_BLOCK_EXPLORER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unreal Engine {{ENGINE_VERSION}}):
  - Gameplay C++: `{{UE_PROJECT_DIR}}/Source/{{UE_GAME_MODULE}}/`; automation tests in its `Tests/` folder.
  - Config: `{{UE_PROJECT_DIR}}/Config/` (`DefaultEngine.ini`, `DefaultGame.ini`, `DefaultInput.ini`).
  - Assets and maps: `{{UE_PROJECT_DIR}}/Content/` (`.uasset`, `.umap`, binary). Headless asset scripts and QA
    scripts: `{{UE_PROJECT_DIR}}/Scripts/QA/`. Logs: `{{UE_PROJECT_DIR}}/Saved/Logs/`.
- `.uasset`/`.umap` are binary: grep finds only names and soft-path strings in them. To read asset
  contents use read-only `unreal-mcp` calls on the editor the Lead opened (`list_toolsets`,
  `describe_toolset`, then `call_tool`), for example: `EditorToolset.EditorAppToolset` GetVisibleActors /
  GetSelectedActors / GetCameraTransform; `editor_toolset.toolsets.DataTableTools` and `DataAssetTools`
  read tools; `ObjectTools` property reads; `AutomationTestToolset.AutomationTestToolset` ListTests.
- If the editor or `unreal-mcp` is not running, read files only and say which facts stay unverified.
- Engine source for API questions: `{{UE_ROOT}}/Engine/Source/` (read-only; check a header path there
  before citing it).
<!-- ENGINE_BLOCK_EXPLORER:END -->

## ENGINE_BLOCK_WORKER

구현 에이전트. 빌드를 왜 하지 않는지(Live Coding)와 C++ 함정 규칙 파일, 데이터 컨테이너, 시험 이름 규칙.

<!-- ENGINE_BLOCK_WORKER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unreal Engine {{ENGINE_VERSION}}):
  - Read `{{rule:ue-cpp}}` before editing anything under `{{UE_PROJECT_DIR}}/Source/`; its build-pitfall
    list is binding.
  - Network model: {{NETWORK_MODEL}}. Gameplay state changes only with authority (`HasAuthority()`;
    in components `GetOwner()->HasAuthority()`), replicate with `UPROPERTY(Replicated...)` and
    `Server_/Client_/Multicast_` RPCs; clients send input and display.
- Do not build. The Lead keeps the editor open with Live Coding, which refuses command-line builds, and
  a rebuild kills every MCP session. Report "not built" plus the targets that need building; the Lead
  runs `{{LEAD_BUILD_CMD}}` once for a batch of fixes.
- Do not open the editor, run PIE, or call MCP tools that change the editor, a map or an asset.
- Asset changes are done by Python scripts in `{{UE_PROJECT_DIR}}/Scripts/QA/` that the Lead runs headless:
  data from JSON, refuse to overwrite existing assets, a second `<X>_VERIFY_ONLY=1` pass that only reloads
  and checks. Write the script; do not run it.
- Tests: Unreal automation tests (`IMPLEMENT_SIMPLE_AUTOMATION_TEST` / `IMPLEMENT_COMPLEX_AUTOMATION_TEST`)
  in `Source/{{UE_GAME_MODULE}}/Tests/`, named `{{ENGINE_TEST_FILTER}}.<Area>.<Sub>.<Name>`, guarded by
  `#if WITH_DEV_AUTOMATION_TESTS`. `TestTrue`/`TestNotNull` take (description, value).
<!-- ENGINE_BLOCK_WORKER:END -->

## ENGINE_BLOCK_HEAVY

어려운 구현·원인 분석 에이전트. WORKER 줄 전부(에이전트는 자기 파일만 받는다) + 증거 위치와 깊은 영역.

<!-- ENGINE_BLOCK_HEAVY:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unreal Engine {{ENGINE_VERSION}}):
  - Read `{{rule:ue-cpp}}` before editing anything under `{{UE_PROJECT_DIR}}/Source/`; its build-pitfall
    list is binding.
  - Network model: {{NETWORK_MODEL}}. Gameplay state changes only with authority (`HasAuthority()`;
    in components `GetOwner()->HasAuthority()`), replicate with `UPROPERTY(Replicated...)` and
    `Server_/Client_/Multicast_` RPCs; clients send input and display.
- Do not build, open the editor, run PIE or call MCP tools that change anything. Report "not built";
  the Lead runs `{{LEAD_BUILD_CMD}}` once for a batch of fixes.
- Evidence for root causes: `{{UE_PROJECT_DIR}}/Saved/Logs/<Project>.log` (current run) and
  `<Project>-backup-*.log` (earlier runs); QA records (CSV, scenario logs) under
  `{{UE_PROJECT_DIR}}/Saved/QA/`; your own temporary `UE_LOG` trace lines (remove them before reporting
  unless the plan keeps them).
- Deep areas and where they are configured:
  - Replication: `GetLifetimeReplicatedProps`, `ReplicatedUsing` order, relevancy and net update rate on
    the actor; late joiners see only replicated state, never past multicasts.
  - Physics sync: `{{UE_PROJECT_DIR}}/Config/DefaultEngine.ini` `[/Script/Engine.PhysicsSettings]`
    (`bTickPhysicsAsync`, `AsyncFixedTimeStepSize`, `PhysicsPrediction`) and the component's
    replication mode.
  - Net emulation: `Net PktLag=<ms>` per world in tests; the PIE network emulation settings override it.
- Asset changes go through headless Python scripts in `{{UE_PROJECT_DIR}}/Scripts/QA/` (generate pass, then
  a fresh-process `<X>_VERIFY_ONLY=1` pass). Write them; the Lead runs them.
- Tests: automation tests in `Source/{{UE_GAME_MODULE}}/Tests/`, named
  `{{ENGINE_TEST_FILTER}}.<Area>.<Sub>.<Name>`, guarded by `#if WITH_DEV_AUTOMATION_TESTS`.
<!-- ENGINE_BLOCK_HEAVY:END -->

## ENGINE_BLOCK_QA

QA 에이전트만 열린 에디터에서 PIE와 MCP를 쓴다. 자동 시험 명령, PIE 시작·정지, 여러 플레이어, 지연 모의,
배경 스로틀(교훈 L20, 엔진 소스 `EditorEngine.cpp` `ShouldThrottleCPUUsage`), 마커 yaw(교훈 L25).
자세한 설명은 `testing.md`, `qa-quirks.md`.

<!-- ENGINE_BLOCK_QA:BEGIN -->
- Tooling ({{GAME_TITLE}}, Unreal Engine {{ENGINE_VERSION}}):
  - MCP server `unreal-mcp` (Epic ModelContextProtocol plugin, Experimental). Call shape:
    `call_tool {toolset_name: "X.X", tool_name: "Y", arguments: {...}}`. Discover with `list_toolsets`
    and `describe_toolset`. The server runs one call at a time on the game thread: never send overlapping
    calls, wait for each result.
- Automation tests in the open editor (`AutomationTestToolset.AutomationTestToolset`): `DiscoverTests`
  once per session, then `ListTests {nameFilter: "{{ENGINE_TEST_FILTER}}.<Area>"}`, then `RunTests` or
  `RunTestsByFilter` for ONE group, poll `GetTestStatus`, read `GetTestResults`; start the next group only
  after the previous finished.
- Tests that need a fresh process (network tests that need a different online subsystem, map loads)
  cannot run in the open editor. `UnrealEditor-Cmd.exe` is the editor binary, so the Lead starts it: hand
  the Lead this exact command and read the log it writes:
  `"{{UE_ROOT}}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "<abs uproject>" [-CustomConfig=<Name>]
  -unattended -NullRHI -nop4 -nosplash -ExecCmds="Automation RunTests <Filter>; Quit"
  -TestExit="Automation Test Queue Empty" -abslog="<abs>/Saved/QA/<name>.log"`.
  `-CustomConfig=<Name>` loads `Config/Custom/<Name>/*.ini` on top (e.g. a Null online subsystem instead
  of Steam for local network tests); use it only when the project has that folder.
  Read the log: each test logs `Test Completed. Result={Success|Fail|NotRun|Skipped} Name={...} Path={...}`;
  judge by these lines. The run ends with `**** TEST COMPLETE. EXIT CODE: 0 ****`, or `-1` when the engine
  logged a critical error, which can happen even when every test passed. A test that needs a map it cannot
  load fails with an AddError that names the map; record that as 미확인 with the reason, not 실패.
- PIE (play session): `EditorToolset.EditorAppToolset` `StartPIE` / `IsPIERunning` / `StopPIE`.
  `StartPIE` errors if PIE already runs; check `IsPIERunning` first. It starts one local session only:
  there is no MCP tool for player count or client windows. Multi-player cases are automation tests that set
  `ULevelEditorPlaySettings` (`SetPlayNumberOfClients`, `SetPlayNetMode`, `SetRunUnderOneProcess`) and
  restore the user's settings afterwards.
- Background throttle: an unfocused editor ticks at about 3 fps ("Use Less CPU when in Background"), which
  breaks timing in PIE. Before `StartPIE` call `ConfigSettingsToolset.ConfigSettingsToolset`
  `SetSectionProperties {containerName: "Editor", categoryName: "General", sectionName:
  "EditorPerformanceSettings", propertiesJson: "{\"bThrottleCPUWhenNotForeground\":false}"}` after reading
  its original value. After `StopPIE`, including failure or abort, restore that value and report a failed restore. Automation
  runs and commandlets are exempt from the throttle and need no toggle.
- Latency: in tests `GEngine->Exec(World, TEXT("Net PktLag=<ms>"))` on each world (one-way; the same
  value on both sides gives about twice that RTT, so record the measured RTT), reset with
  `Net PktLag=0`. PIE network emulation (Editor Preferences, Multiplayer Options) overrides it and
  `Net PktLag=0` does not clear it: check it is off unless the plan uses it.
- Console commands in PIE go into the Slate "Cmd" box via `SlateInspectorToolset.SlateInspectorToolset`
  (`Snapshot` to find it, `Type {ref, text, submit: true}`); server-side commands need `ServerExec <cmd>`.
- Quirks: actor yaw entered negative is saved as 0, so use 270 for south; move or edit level markers only
  if the brief allows it and list every move. More in the project's `DOCS/` QA notes.
- Mouse capture: PIE windows the tests open grab and hide the user's OS cursor when the project captures the
  mouse on launch. Before any PIE or network test run, set the editor play setting "Game Gets Mouse Control"
  (`ULevelEditorPlaySettings::GameGetsMouseControl`) to false through `ConfigSettingsToolset` (find its
  container/category/section with the toolset's list tools). Read its original value first and restore that value
  after the run, including failure or abort. Never change `DefaultInput.ini` or game code for this. If the setting cannot be found, say
  so in the report.
- Test scope: a feature QA runs only the tests the brief names plus the tests that cover the changed code
  (same module or call path). Do not run the whole `{{ENGINE_TEST_FILTER}}.` suite unless the brief says
  "full regression"; the Lead asks for it once, before a commit.
- Visual evidence: when a row is visual or the user must judge motion, capture it and name the file path in the
  evidence column (`Saved/QA/Captures/<RowID>/`). Motion or a still from PIE (first client) or the level viewport:
  type `py "{{TOOLS_DIR}}/capture_gif.py" name=<RowID> seconds=3 fps=10` into the Cmd box (`frames=1` gives
  one PNG; `ui=0` captures the viewport without UMG), then read the `CaptureGif:` log lines for the paths and the
  actual capture interval; usage and limits are in the script docstring (first PIE client only; each frame stalls
  the game thread; turn the background throttle off first). A single still may also come from
  `EditorAppToolset.CaptureViewport` (level viewport) or `CaptureEditorImage` (all editor windows, PIE windows
  included). A capture is evidence for the human; look and feel rows stay "사람 확인 필요".
- A chosen player's view, an icon capture and other project console commands: if the brief names a project QA
  command (for example one that aims a player's camera at a target and writes that player's window as a PNG),
  type it into the Cmd box and read its log line for the output path. The pattern is `engines/unreal/capture.md` 3.
- At the end stop PIE, restore every setting you changed, and leave the editor open.
<!-- ENGINE_BLOCK_QA:END -->

## ENGINE_BLOCK_REVIEWER

검토 에이전트. 규칙 파일의 빌드 함정, 서버 권한 구멍 판단, Unreal에서 흔한 "엔진 내부를 단언하는 시험".

<!-- ENGINE_BLOCK_REVIEWER:BEGIN -->
- Engine context ({{GAME_TITLE}}, Unreal Engine {{ENGINE_VERSION}}, {{NETWORK_MODEL}}):
  - Read the Tests section of `CLAUDE.md` and `{{rule:ue-cpp}}`; check every changed line under `{{UE_PROJECT_DIR}}/Source/`
    against the rule's build-pitfall list (shadowing C4458/C4459, missing includes, `auto*` on
    `TObjectPtr`, braced-init range-for, unity-build helper name clashes, unverified engine header paths).
  - Authority hole = gameplay state written where `HasAuthority()` is false, a `Server_` RPC that trusts
    client values without validation, or a replicated value changed on a client.
  - Engine-internal tests to flag: asserting GC timing, NetGUID cache contents, actor or object names,
    tick order, or anything needing a `ULocalPlayer` on fixture controllers (they have none).
  - MCP or PIE rows are acceptable evidence for network edge cases an automation test cannot reach.
<!-- ENGINE_BLOCK_REVIEWER:END -->

## ENGINE_RULE_LINES

`RULES.md`에 들어가 **모든 하위 에이전트가 매 요청** 받는다(교훈 L1). 그래서 짧게, 엔진 사실만.
에디터 수명 줄은 교훈 L21(재빌드가 MCP 세션을 끊고, 배경 에이전트는 재연결 못 하며, 규칙을 도구로 막을 수 없음).

<!-- ENGINE_RULE_LINES:BEGIN -->
- Data containers: items, prices, probabilities and tuning live in DataTable/DataAsset assets, never in C++.
- Runtime asset paths: register soft references in settings or discoverable Primary Assets; no new raw
  `/Game/...` strings in runtime C++. Name Content folders by domain, not milestone number. Prove cook coverage
  with a clean package; an editor load or successful static gate is not a cook check.
- Check staged changes with `python "{{TOOLS_DIR}}/arch_gate.py" --staged`. Keep hub headers small, avoid
  comment-only hub edits and new friends, and stage high-fan-in changes together for a measured Lead build.
- Unreal Python generators: validate the generated `unreal.py` stub offline, then the Lead runs
  `run_ue_generator.py` with `-AgentMode` in an isolated copy; inspect results before publishing assets.
- Editor lifecycle (Unreal): only the Lead builds (`{{LEAD_BUILD_CMD}}`), starts, closes and restarts the
  Unreal Editor and gets `unreal-mcp` reconnected (`{{HARNESS_MCP_RECONNECT}}`). Subagents never do any of this,
  whatever the brief says, and report "not built" when a build is needed. Only `{{AGENT_PREFIX}}-qa`
  runs PIE or editor scenarios through `unreal-mcp`, on an editor the Lead started; if the editor or
  MCP is not running, stop and report blocked.
- Engine internals tests must not assert: GC timing, NetGUID cache, actor names, tick order. Fixture
  controllers have no ULocalPlayer; a test needing one is a fixture-limit test to fix, not a rule to weaken.
<!-- ENGINE_RULE_LINES:END -->

## ENGINE_LIFECYCLE_LINES

Lead `AGENTS.md` 「Editor lifecycle (Lead only)」 절에 덧붙는 줄. Lead만 읽는다(Lead는 `AGENTS.md`를 받는다).


<!-- ENGINE_LIFECYCLE_LINES:BEGIN -->
- Build and restart: `{{LEAD_BUILD_CMD}}`. It closes only this project's editor (exit 1 "EDITOR STILL OPEN"
  when a dialog blocks the close), builds `{{EDITOR_TARGET}}` (prints only error and `Result:` lines),
  starts the editor with `-ModelContextProtocolStartServer` and waits for the MCP port.
- `unreal-mcp` comes from the root `.mcp.json`. After an editor relaunch, make the first `unreal-mcp` call
  yourself (`list_toolsets`) after the editor window is up, before spawning `{{AGENT_PREFIX}}-qa`.
{{HARNESS_MCP_AFTER_RESTART}}
- Batch C++ fixes from all workers before one rebuild, then batch the QA runs on that editor. Phase 4
  (implement) is done only when every changed target builds (`Result: Succeeded`).
- Headless jobs (asset scripts `-run=pythonscript`, localization `-run=GatherText`, network automation
  tests with `-CustomConfig=Null`) run as separate `UnrealEditor-Cmd.exe` processes. Asset scripts and
  localization need the editor closed (they save packages the editor holds); rebuild or restart after.
- When the editor sits in the background during PIE work, its throttle ("Use Less CPU when in
  Background") is toggled by `{{AGENT_PREFIX}}-qa` and restored after; if a QA report says the restore
  failed, turn it back on in Editor Preferences > General > Performance.
<!-- ENGINE_LIFECYCLE_LINES:END -->
