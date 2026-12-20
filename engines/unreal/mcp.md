# Unreal MCP (Epic `ModelContextProtocol` 플러그인)

에이전트가 열린 Unreal Editor를 보고(액터, 에셋, 설정), 자동 시험을 돌리고, PIE를 시작·정지하고, 화면을 찍는 통로다.
Epic이 엔진에 넣어 주는 공식 플러그인이고 **Experimental**이다. 버전마다 도구 이름이 바뀔 수 있으니 이 문서의 도구
이름은 "UE 5.8에서 2026-11-08에 `list_toolsets`로 확인한 것"으로 읽는다. 다른 버전에서는 §5로 다시 확인한다.

## 1. 사실 (확인한 것)

| 사실 | 근거 |
|---|---|
| 플러그인 위치 `Engine/Plugins/Experimental/ModelContextProtocol`, 도구 모음은 `Engine/Plugins/Experimental/Toolsets/*` | UE 5.8 설치 폴더 |
| 서버는 로컬 HTTP, 기본 `http://127.0.0.1:8000/mcp`, 인증 없음 | `ModelContextProtocolSettings.h`: `ServerPortNumber = 8000`, `ServerUrlPath` 기본 `/mcp` |
| 설정 클래스는 `config=EditorPerProjectUserSettings`(사람마다, `Saved/Config/` 아래, 저장소에 안 들어감). 항목 `bAutoStartServer`(기본 **false**), `ServerPortNumber`, `ServerUrlPath`, `bEnableToolSearch`(기본 true) | 같은 헤더 |
| 명령줄 `-ModelContextProtocolStartServer`가 설정보다 우선해 서버를 켠다. 포트는 `-ModelContextProtocolPort=<n>` | `ModelContextProtocolSettings.cpp:20,34` |
| 커맨들릿에서는 자동 시작을 건너뛴다(명령줄 플래그로만 켜짐) | 같은 파일 :53-56 |
| `bEnableToolSearch=true`면 `tools/list`에 메타 도구 셋만 보인다: `list_toolsets`, `describe_toolset`, `call_tool` | 같은 헤더 주석, 실제 연결에서 확인 |
| 도구 호출은 게임 스레드에서 **한 번에 하나씩** 실행된다. 겹쳐 보내지 않는다 | 예시 프로젝트에서 `DOCS/art/VFX_Niagara_파이프라인.md` §7.1(Epic 문서 인용), QA 경험(M4a 계획 :284) |
| 에디터를 닫거나 다시 빌드하면 MCP 세션이 끊긴다. 배경 에이전트는 다시 연결하지 못한다. Lead가 에디터가 뜬 뒤 첫 호출(`list_toolsets`)을 한다. 다시 붙는 방식은 하네스마다 다르다 | 교훈 L21, 하네스 README 「MCP 다시 붙이기」, 하네스 슬롯 `HARNESS_MCP_AFTER_RESTART` |

교훈 L22: 예시 프로젝트에서 처음에 프로젝트 설정에서 `bAutoStartServer`를 켜 두었는데, 헤드리스 커맨들릿·시험 실행이 사람별
설정 파일을 `bAutoStartServer` 없이 다시 써서 다음 시작에 서버가 뜨지 않았다. 그래서 `rebuild_editor.ps1`은 늘
`-ModelContextProtocolStartServer`를 붙인다. 손으로 에디터를 켤 때도 이 플래그를 붙이는 바로가기를 쓴다.

## 2. 프로젝트에 켜기 (설치 7단계, 처음 한 번)

1. 에디터를 닫는다(Lead).
2. `.uproject`의 `"Plugins"` 배열에 두 항목을 넣는다(이미 있으면 `"Enabled": true`인지만 본다):
   ```json
   { "Name": "ModelContextProtocol", "Enabled": true },
   { "Name": "AllToolsets", "Enabled": true }
   ```
   `AllToolsets`는 엔진의 모든 공식 도구 모음(`Toolsets/*`)을 한 번에 켜는 묶음 플러그인이다. 필요한 것만 켜고 싶으면
   `AllToolsets` 대신 `AutomationTestToolset`, `EditorToolset`, `ConfigSettingsToolset`, `SlateInspectorToolset`을
   따로 켠다. 최소 이 넷은 QA에 필요하다(`agent-blocks.md` `ENGINE_BLOCK_QA`). 플러그인 이름은 폴더 이름과 같다
   (UE 5.8의 `Toolsets/<이름>/<이름>.uplugin`과 `AllToolsets.uplugin`의 목록으로 확인).
3. 저장소 루트에 `.mcp.json`을 만든다(`adapter.md`의 `ENGINE_ROOT_MCP_JSON` 블록):
   ```json
   { "mcpServers": { "unreal-mcp": { "type": "http", "url": "http://127.0.0.1:8000/mcp" } } }
   ```
   Codex를 검토 모델로 쓰면 `.codex/config.toml`에도 같은 서버를 둔다.
4. Lead가 `{{LEAD_BUILD_CMD}}`로 빌드하고 에디터를 연다(플러그인을 켜면 다시 빌드가 필요하다). 끝 줄
   `EDITOR READY ... mcp=127.0.0.1:8000`이 나와야 한다.
5. Lead가 첫 `list_toolsets` 호출로 연결한다. 그 호출이 실패할 때만 MCP 다시 붙이기(하네스 README)를 한다.
6. 확인(§5의 1, 2번).

실패 처리:

| 증상 | 원인 | 처리 |
|---|---|---|
| `rebuild_editor.ps1`이 `MCP PORT 8000 NOT OPEN` | 플러그인이 꺼짐, 포트를 다른 프로그램이 씀, 첫 시작의 셰이더 컴파일이 420초를 넘음 | `Saved/Logs/<Project>.log`에서 `LogModelContextProtocol` 줄을 찾는다. 줄이 없으면 플러그인이 꺼진 것(2번). `bind` 실패면 `netstat -ano | findstr :8000`로 주인을 찾고 `-McpPort`·`.mcp.json` 포트를 같이 바꾼다. 셰이더면 `-StartTimeout 900`으로 다시 |
| MCP 다시 붙이기 뒤 `unreal-mcp`가 없음 | `.mcp.json`이 저장소 루트에 없음, JSON 오류 | `python -m json.tool .mcp.json`으로 확인 |
| 도구 호출이 "session not found"류로 거부 | 에디터가 재시작돼 세션이 끊김 | 하위 에이전트는 멈추고 보고한다. Lead가 첫 `list_toolsets` 호출로 다시 붙고, 실패하면 MCP 다시 붙이기 |

## 3. 호출 모양

```text
call_tool {
  toolset_name: "EditorToolset.EditorAppToolset",   # "<모듈>.<클래스>" 형식, list_toolsets가 주는 그대로
  tool_name: "IsPIERunning",
  arguments: {}
}
```

`describe_toolset {toolset_name: "..."}`가 도구마다 인자 스키마를 준다. 모르는 도구는 먼저 이걸 부른다.

## 4. 자주 쓰는 도구 (UE 5.8, 2026-11-08 확인)

| 도구 모음 (`toolset_name`) | 도구 | 쓰임 | 누가 |
|---|---|---|---|
| `AutomationTestToolset.AutomationTestToolset` | `DiscoverTests`(세션마다 먼저 한 번), `ListTests{nameFilter, tagFilter, limit=200}`, `RunTests{testNames[]}`, `RunTestsByFilter{filterExpression}`, `GetTestStatus`, `GetTestResults`, `StopTests` | 열린 에디터에서 자동 시험. 필터 식: `StartsWith:X`, `^Foo`, `Bar$`, 부분 문자열, `Group:Smoke`, `+`로 묶음 | qa(실행), explorer(목록만) |
| `EditorToolset.EditorAppToolset` | `StartPIE{options}`, `StopPIE`, `IsPIERunning`, `CaptureViewport`, `CaptureEditorImage`, `CaptureAssetImage`, `GetVisibleActors`, `SelectActors`, `GetSelectedActors`, `FocusOnActors`(PIE 중 안 됨), `Get/SetCameraTransform`, `SearchCVars`, `OpenEditorForAsset`, `WorldPosToScreenCoords` | PIE, 화면 찍기, 액터 보기 | qa. explorer는 읽기만(`Get*`, `Search*`) |
| `ConfigSettingsToolset.ConfigSettingsToolset` | `GetSectionPropertyValues`, `SetSectionProperties`, `SaveSection`, `ListSections`, `GetSectionSchema` | 에디터 설정 읽기·바꾸기(배경 스로틀) | qa(바꾸면 되돌림) |
| `SlateInspectorToolset.SlateInspectorToolset` | `Windows`, `Snapshot{ref, maxDepth}`, `Type{ref, text, submit}`, `Click`, `PressKey`, `WaitFor{text, textGone}` | 에디터 UI 조작. PIE 중 콘솔 "Cmd" 칸에 명령 입력 | qa |
| `EditorToolset.LogsToolset` | (스키마는 `describe_toolset`) | 출력 로그 읽기 | qa, explorer |
| `editor_toolset.toolsets.*` (Python) | `ActorTools`, `AssetTools`, `DataTableTools`, `DataAssetTools`, `ObjectTools`, `MaterialTools`, `StaticMeshTools`, `TextureTools`, `ProgrammaticToolset` 등 | 에셋·데이터 읽기(쓰기 도구도 있음) | explorer는 읽기만. 쓰기는 Lead 승인 범위에서만 |
| `NiagaraToolsets.*` | `_Info`, `_Component`, `_Blueprint`, `_System`, `_Assets` | Niagara 시스템 읽기·편집(`vfx-niagara.md`) | VFX 지시서가 정한 한 에이전트 |
| 그 밖 | `PhysicsToolsets`, `GameplayTagsToolset`, `PCGToolset`, `UMGToolSet`, `StateTreeTools`, 애니메이션·시퀀서 | 필요할 때 `describe_toolset` | |

`StartPIE`의 한계: 한 세션만 연다(플레이어 수·클라이언트 창 인자 없음). 이미 PIE 중이면 오류다. 창 밖(out-of-process)
모드는 뷰포트 안 모드로 바뀐다. 여러 플레이어는 `testing.md` §4.

`LiveCodingToolset`도 엔진 폴더에 있다. Live Coding 컴파일을 MCP로 부를 수 있는지는 `미확인`이다. 쓰더라도 빌드는
Lead 몫이라는 규칙(교훈 L21)은 그대로다.

## 5. 확인 절차 (설치 9단계, 버전이 바뀔 때마다)

1. Lead: `list_toolsets` → 목록에 `AutomationTestToolset.AutomationTestToolset`, `EditorToolset.EditorAppToolset`,
   `ConfigSettingsToolset.ConfigSettingsToolset`, `SlateInspectorToolset.SlateInspectorToolset`이 있어야 한다.
2. `call_tool EditorToolset.EditorAppToolset IsPIERunning {}` → `false`류 응답.
3. 이름이 다르면 이 문서 §4와 `agent-blocks.md` `ENGINE_BLOCK_QA`, `qa-quirks.md`의 이름을 새 이름으로 고친다
   (프로젝트 쪽 설치된 `ue-qa` 에이전트 파일도). 키트 쪽 수정은 `예시 프로젝트에서`처럼 예시 프로젝트 경험이 쌓일 때 한다.

## 6. 도구를 늘리기 (필요할 때만)

공식 도구로 안 되는 일(예: 지정 시간 VFX 캡처)이 있을 때만 만든다. 만들기 전에 Lead가 사용자에게 묻는다(과설계 금지).

- Python: 플러그인의 `Content/Python/` 아래에 `UToolsetDefinition`을 상속한 클래스와 `@toolset_registry.tool_call`
  함수를 둔다. 에디터 콘솔 `ModelContextProtocol.RefreshTools`로 다시 읽는다(재시작 불필요).
- C++: `UFUNCTION(meta=(AICallable))`. 새 C++ 도구는 빌드와 에디터 재시작이 필요하다(Lead).


## 7. 하지 않는 것

- 하위 에이전트가 MCP를 다시 연결하거나 에디터를 시작하는 것(교훈 L21). 세션이 끊기면 멈추고 보고한다.
- 호출을 겹쳐 보내는 것(병렬 `call_tool`). 한 에디터를 쓰는 에이전트는 한 번에 하나다.
- 에이전트 파일의 도구 목록으로 MCP를 에이전트별로 막을 수 있다고 믿는 것. MCP 도구는 항상 붙는다
  (하네스 제한 기록). 그래서 "어떤 호출을 해도 되나"는 에이전트 블록 문장으로 정한다.
