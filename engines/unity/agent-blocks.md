# Unity agent blocks

부트스트랩 4단계에서 `tools/render.py`가 이 파일의 블록을 역할 틀, `RULES.md`, Lead
`AGENTS.md`에 붙인다. 형식은 `engines/README.md` §3: 블록 내용은 `<!-- NAME:BEGIN -->`과 `<!-- NAME:END -->`
사이의 줄이다. 표시 줄 밖의 한국어 설명과 출처는 사람용이라 붙지 않는다.

공통 근거:
- 에디터 수명 주기는 Lead만(교훈 L21). Unity에서는 "빌드"가 열린 에디터의 재컴파일(도메인 다시 불러오기)이라,
  하위 에이전트가 `unity recompile`이나 `unity open/close`를 부르면 QA의 플레이 세션이나 사용자의 에디터 상태를
  끊는다. 그래서 Unreal과 같은 "not built" 보고 방식을 쓴다.
- Unity 사실은 실제 설치에서 확인하지 않았으므로 블록 안에도 `(unverified)`를 붙였다(역할 틀 README §2 규칙 8).
  출처: Unity CLI 문서 https://docs.unity.com/en-us/unity-cli/reference/editor-project-commands.md ,
  Unity skills 참조 https://github.com/Unity-Technologies/skills/tree/main/skills/unity-cli (미확인).
- 엔진 MCP는 기본으로 없다([mcp.md](mcp.md) 1절). 그래서 explorer는 파일만 읽고, 살아 있는 에디터는 Lead와 QA가
  bash의 `unity` CLI로 다룬다.

## ENGINE_BLOCK_EXPLORER

<!-- ENGINE_BLOCK_EXPLORER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}}):
- Unity project folder `{{UNITY_PROJECT_DIR}}`: gameplay code `Assets/Scripts/**/*.cs` (assemblies defined by
  `*.asmdef`), editor-only code `Assets/**/Editor/`, tests `Assets/Tests/EditMode/` and `Assets/Tests/PlayMode/`,
  scenes `Assets/Scenes/*.unity`, prefabs `Assets/Prefabs/`, data `Assets/Data/**/*.asset` (ScriptableObject),
  string tables `Assets/Localization/`, packages `Packages/manifest.json`, settings `ProjectSettings/`.
- No engine MCP is configured: read files only. You cannot query the live Editor; say "live state not checked".
- `.unity`, `.prefab`, `.asset` are YAML text (Force Text serialization). Objects are `--- !u!<classID> &<fileID>`
  documents; references are `{fileID: N, guid: G, type: T}`. Resolve a guid by grepping `guid: G` in `*.meta`
  files. A scene's YAML does not show values a prefab instance did not override.
- `Library/`, `Temp/`, `Logs/`, `obj/` are generated caches: never cite them as source.
- The Editor log (`%LOCALAPPDATA%/Unity/Editor/Editor.log`) and `{{UNITY_PROJECT_DIR}}/Logs/` hold compile errors and
  test/build logs when the brief asks about a failure.
<!-- ENGINE_BLOCK_EXPLORER:END -->

## ENGINE_BLOCK_WORKER

<!-- ENGINE_BLOCK_WORKER:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}}):
- Read `{{rule:unity-csharp}}` before editing any `.cs`; it is binding and holds the build-pitfall list.
- Network model: {{NETWORK_MODEL}}. With Netcode for GameObjects the server decides: gameplay state lives in
  server-written `NetworkVariable`s and server-side code; clients call `[Rpc(SendTo.Server)]` methods named
  `...Rpc` and only display. Never trust a value a client sends (validate on the server).
- Data containers: ScriptableObject assets (`.asset`) under `Assets/Data/`. Code reads them; it never writes to
  them at runtime (in the Editor that change is saved to disk).
- You do not compile. The open Editor recompiles C# itself and reloads the domain, which would break QA's or the
  user's session, so only the Lead runs `{{LEAD_BUILD_CMD}}`. Report "not built" and list the changed files.
- Never run `unity open`, `unity close`, `unity recompile`, `unity test`, `unity build`, `unity run`,
  `unity pipeline ...` or any `unity command` that changes the Editor. You may read
  `unity status --project-path "{{UNITY_PROJECT_PATH}}" --format json` and
  `unity command console get -- --tail 50 --level error` (unverified) to see compile errors after the Lead's
  recompile.
- Every new asset or script gets a `.meta` from the Editor on import; never write, copy or delete `.meta` files by
  hand, and move or rename a file together with its `.meta`.
- Do not hand-edit `.unity` or `.prefab` YAML unless the brief says so; it bypasses the Editor's serialization
  and can break references. Prefer code, ScriptableObject data, or a brief for the Lead.
- Tests: Unity Test Framework (NUnit). EditMode tests in `Assets/Tests/EditMode/` for rules (no scene needed),
  PlayMode tests in `Assets/Tests/PlayMode/` for behaviour that needs frames. Namespace
  `{{ENGINE_TEST_FILTER}}.<Feature>`, class `<Feature>Tests`, method `<Unit>_<Condition>_<Outcome>`.
  QA runs them; you do not.
<!-- ENGINE_BLOCK_WORKER:END -->

## ENGINE_BLOCK_HEAVY

<!-- ENGINE_BLOCK_HEAVY:BEGIN -->
- Project essentials ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}}):
- Read `{{rule:unity-csharp}}` before editing any `.cs`; it is binding and holds the build-pitfall list.
- Network model: {{NETWORK_MODEL}}. With Netcode for GameObjects the server decides: gameplay state lives in
  server-written `NetworkVariable`s and server-side code; clients call `[Rpc(SendTo.Server)]` methods named
  `...Rpc` and only display. Never trust a value a client sends (validate on the server).
- Data containers: ScriptableObject assets (`.asset`) under `Assets/Data/`, never written at runtime.
- You do not compile, start, close or play the Editor; only the Lead runs `{{LEAD_BUILD_CMD}}`. Report "not built".
  Read-only exceptions: `unity status --project-path "{{UNITY_PROJECT_PATH}}" --format json` and
  `unity command console get -- --tail 50 --level error` (unverified).
- Never write, copy or delete `.meta` files by hand; move a file together with its `.meta`.
- Evidence for root causes: Editor log `%LOCALAPPDATA%/Unity/Editor/Editor.log`, test and build logs and NUnit XML in
  `{{UNITY_PROJECT_DIR}}/Logs/` (QA reports in `Logs/QA/`), Profiler captures the brief names.
- Deep-cause areas and where they are configured:
  - Domain reload: statics and event subscriptions survive Play mode only when "Enter Play Mode Options" disables
    domain reload (Project Settings > Editor); then statics must be reset in a
    `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]` method.
  - Script execution order: Project Settings > Script Execution Order, or `[DefaultExecutionOrder(n)]`.
  - Netcode: spawn and ownership (`NetworkObject`, `NetworkManager` prefab list), `NetworkVariable` write
    permission, RPC targets; tick rate in the `NetworkManager` component.
  - Physics sync: `Rigidbody` interpolation, `NetworkTransform`/`NetworkRigidbody` authority, Fixed Timestep in
    Project Settings > Time.
  - Scene loading: `NetworkManager.SceneManager` for networked loads; additive scenes and `DontDestroyOnLoad`.
- Tests follow `{{rule:unity-csharp}}` §6: EditMode for rules, PlayMode for frame behaviour,
  namespace `{{ENGINE_TEST_FILTER}}.<Feature>`.
<!-- ENGINE_BLOCK_HEAVY:END -->

## ENGINE_BLOCK_QA

QA는 열린 에디터를 다루는 유일한 하위 에이전트다. Unreal 블록의 "Use Less CPU when in Background" 끄기·되돌리기
(교훈 L20)에 해당하는 Unity 설정은 Pipeline의 `editor set_auto_tick`과 `editor.playmode set_run_in_background`이다
(출처: https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/playmode-verification-loop.md , 미확인).

<!-- ENGINE_BLOCK_QA:BEGIN -->
- Tooling ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}}):
- Always pass `--project-path "{{UNITY_PROJECT_PATH}}"` to `unity` calls (written `--project-path P`
  below). Put Editor-side parameters after a `--` fence. All Unity CLI usage here is (unverified).
- You work only on an Editor the Lead already opened (the CLI/`unity command` backend). Before any `unity command`:
  `unity status --project-path P --format json` must show `state: ready`, and
  `unity command editor status --project-path P` must show `playMode: stopped`. Any other play state is the
  user's session: read only, report blocked. No ready Editor: report blocked (the Lead opens it).
- Automated tests: `unity command test run --detach --project-path P` with the mode and filter parameters
  listed by `unity command --detail full --format json`, then `unity job wait <id> --timeout 1800`; summarize the
  result file with `python "{{TOOLS_DIR}}/parse_nunit.py" <file>` (unverified parameter names). Never close the
  Editor to test.
- Closed-Editor batch tests (`unity_test.py`, which starts its own batch Editor) are the Lead's, not yours: if the
  brief needs them while no Editor is open, report blocked and name the command the Lead should run.
- Play session: `unity command editor set_auto_tick --project-path P` and
  `unity command editor.playmode set_run_in_background --project-path P` (an unfocused Editor otherwise throttles
  and Play mode freezes), then `unity command editor.playmode start --project-path P`, then
  `unity status --until-ready --project-path P` (the listener drops for ~8 s during the reload), then
  `unity command job wait --project-path P -- --condition '{"member":"UnityEngine.Time.frameCount","op":"changed"}' --timeout 10`.
- Observe: `unity command console get --project-path P -- --tail 50 --level error`;
  `unity command script eval "<C# returning a value>" --project-path P` for state checks;
  `unity command capture game_view --project-path P -- --source camera --output-path Logs/QA/<name>.png`
  (`--source screen` gives a blank image on a locked desktop). For a motion row capture a numbered series
  (`Logs/QA/<name>/frame_0000.png`, ...) and encode it with the shared tool (not yet run in a real project,
  미확인): `python "{{TOOLS_DIR}}/frames_to_gif.py" Logs/QA/<name> Logs/QA/<name>/<name>.gif --rate <measured fps>`.
  Name the file path in the evidence column; look and feel rows stay "사람 확인 필요".
- Stop: `unity command editor.playmode stop --project-path P`, then revert run-in-background and auto-tick
  to their previous values. Record both changes in your report.
- Several players: Multiplayer Play Mode (Window > Multiplayer > Multiplayer Play Mode), up to 4 Editor players
  (main + 3 clones). Address one with `--instance "Player 2"`. Clones cannot edit GameObjects.
- Latency: Multiplayer Tools Network Simulator (`com.unity.multiplayer.tools`) on the NetworkManager object, or the
  Unity Transport debug simulator settings; use the preset or delay/jitter/loss the plan names.
- Modal dialog blocking a command (exit 18): list it with `unity command editor dialog --project-path P` and
  report it; answer it only when the plan says which button.
- Performance (`{{PERF_TARGET}}`): measure in a Development build with the Profiler attached, not in the Editor.
- Engine QA quirks: see `engines/unity/qa-quirks.md` in the kit (none recorded yet); add new ones to your report.
<!-- ENGINE_BLOCK_QA:END -->

## ENGINE_BLOCK_REVIEWER

<!-- ENGINE_BLOCK_REVIEWER:BEGIN -->
- Engine context ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}}):
- Check changed `.cs` lines against `{{rule:unity-csharp}}`, including its build-pitfall list (§7).
- Server authority: a hole is any gameplay state a client can change directly: a `NetworkVariable` with
  owner write permission for gameplay values, an `[Rpc(SendTo.Server)]` that applies client values without
  validation, gameplay decided in client-only code (`if (!IsServer)` paths that change state), or UI that
  writes game state.
- Data-driven: tuning in code instead of ScriptableObject assets, or code that writes a ScriptableObject at runtime.
- Engine-internal tests to flag: asserting `GameObject.name` or hierarchy paths, `GetInstanceID()`,
  `NetworkObjectId` values, frame counts or `Update` order across scripts, `Object.Destroy` timing within a frame,
  GC or `Resources.UnloadUnusedAssets` timing, exact float equality on physics results.
- `.meta` files: a new or moved asset without its `.meta` in the change, or a `.meta` regenerated with a new guid
  (breaks references).
<!-- ENGINE_BLOCK_REVIEWER:END -->

## ENGINE_RULE_LINES

`RULES.md`에 들어가 모든 하위 에이전트가 매 요청 받는다(교훈 L1). 그래서 짧게 쓴다.

<!-- ENGINE_RULE_LINES:BEGIN -->
- Editor lifecycle (Unity): the Lead alone compiles (`{{LEAD_BUILD_CMD}}`, which runs `unity recompile` in the open
  Editor), opens, closes and restarts the Editor, installs packages (`unity pipeline install`) and builds players.
  Subagents never run `unity open|close|recompile|test|build|run|pipeline` or a changing `unity command`, whatever
  the brief says: a recompile reloads the domain and ends any Play mode session. A subagent that needs a compile
  reports "not built". Only `{{AGENT_PREFIX}}-qa` runs tests and Play mode on an Editor the Lead already opened;
  if `unity status` shows no ready Editor, stop and report blocked. Closed-Editor batch tests (`unity_test.py`)
  start an Editor, so only the Lead runs them. Never close the user's Editor.
- Data containers: ScriptableObject assets (`.asset`); never written by code at runtime.
- Engine-internal examples for the test rule: GameObject names, instance IDs, `NetworkObjectId` values,
  `Update` order, `Destroy` timing, GC timing. Fixture limit: EditMode tests have no running player loop or
  networked session; test such behaviour in PlayMode or mark it 미확인.
- `.meta` files are created by the Editor; never write or delete them by hand; move a file with its `.meta`.
<!-- ENGINE_RULE_LINES:END -->

## ENGINE_LIFECYCLE_LINES

Lead `AGENTS.md` 「Editor lifecycle (Lead only)」 절에 붙는다. Lead가 실제로 하는 순서와 함정이다.
근거는 [editor-lifecycle.md](editor-lifecycle.md).

<!-- ENGINE_LIFECYCLE_LINES:BEGIN -->
- Compile after a worker batch: `{{LEAD_BUILD_CMD}}` (exit 0 ok, 1 compile errors with file:line, 3 no ready
  Editor). Pass the error lines to the worker; do not fix code yourself.
- Open the Editor: `{{LEAD_BUILD_CMD}} --open` (runs `unity open`, then `unity status --until-ready`). Restart only
  for package or project-setting changes: `{{LEAD_BUILD_CMD}} --mode restart --save`. `unity close` alone exits
  without saving; ask the user first when the Editor holds their unsaved work.
- Never compile while `{{AGENT_PREFIX}}-qa` is in Play mode (`unity command editor status` shows `playMode`);
  wait for its report.
- "Enter Safe Mode?" at open (compile errors at boot) is the user's dialog: tell them the errors, ask them to
  choose Quit, have a worker fix the code, then open again. Modal dialogs: `unity command editor dialog`.
- `com.unity.pipeline` must be installed before the first open (`unity pipeline install --project-path ...`);
  installed into an open Editor it loads only after the user focuses the Editor window once.
- Delete `Library/` (full reimport) only with the Editor closed and only when the user agrees; it takes long.
- Tests with the Editor closed (before the first open, or when QA reports blocked for lack of an Editor):
  `python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode EditMode
  --filter "{{ENGINE_TEST_FILTER}}"`, then `--mode PlayMode` (exit 0 passed, 1 failed, 2 no verdict, 3 too few
  tests; cite the printed NUnit XML path). It starts a batch Editor, so it is yours alone.
<!-- ENGINE_LIFECYCLE_LINES:END -->
