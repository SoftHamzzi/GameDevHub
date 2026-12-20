# Unreal Editor 수명 주기 (Lead 전용)

에디터를 빌드·시작·종료·재시작하고 MCP를 다시 연결하는 일은 **Lead(메인 세션)만** 한다. 하위 에이전트는 지시서가
뭐라 하든 하지 않는다. 이 문서는 Lead의 절차와, 그 규칙이 왜 있는지다.

## 1. 왜 Lead만인가 (교훈 L21)

| 이유 | 무슨 일이 있었나 / 근거 |
|---|---|
| 재빌드가 MCP 세션을 끊는다 | 에디터 프로세스가 바뀌면 `unreal-mcp` 세션이 사라진다. MCP 다시 붙이기는 Lead 세션(또는 사람)의 일이라 배경 에이전트는 다시 연결할 수 없다 |
| Live Coding이 명령줄 빌드를 거부한다 | 에디터가 Live Coding으로 열려 있으면 `Build.bat`이 실패한다. 에이전트가 빌드하려면 에디터를 닫아야 하고, 그러면 다른 에이전트의 QA가 끊긴다 |
| 에디터는 공유 자원이다 | 여러 에이전트가 같은 에디터를 쓴다(MCP 호출은 한 번에 하나). 한 에이전트가 닫으면 모두 멈춘다 |
| 규칙을 도구로 강제할 수 없다 | 하네스는 MCP·셸을 에이전트별로 막지 못한다(예시 프로젝트에서 확인, 하네스 제한 기록). 그래서 공통 규칙(모든 하위 에이전트가 매번 받음)과 에이전트 블록 문장으로 막는다(교훈 L1) |
| 저장하지 않은 사용자 작업 | 에디터에 사람이 고치던 것이 있을 수 있다. 닫을 때 저장 대화 상자가 뜨면 사람이 판단해야 한다 |

그래서 하위 에이전트는 빌드가 필요하면 "not built"와 빌드가 필요한 대상을 보고하고, 에디터·MCP가 없으면 blocked로
멈춘다(`agent-blocks.md` `ENGINE_RULE_LINES`).

## 2. 정상 순서 (구현 단계 하나가 끝났을 때)

1. 이번 묶음의 C++ 수정을 모은다. 작업자 여럿이 "not built"를 보고했으면 **모두 끝난 뒤 한 번** 빌드한다. 빌드마다
   에디터가 재시작되고 세션이 끊기므로, 한 번에 모으는 것이 시간과 QA 재시작을 줄인다.
2. 에디터에서 사람이 작업 중인지 사용자에게 묻는다(저장하지 않은 변경이 있으면 먼저 저장).
3. Lead가 저장소 루트에서 빌드 명령을 돌린다:
   ```bash
   {{LEAD_BUILD_CMD}}
   ```
   예: `powershell -NoProfile -ExecutionPolicy Bypass -File tools/rebuild_editor.ps1 -Uproject MyGame/MyGame.uproject -QaDir MyGame/Saved/QA`
4. 스크립트가 하는 일(`tools/rebuild_editor.ps1`):
   1. 이 `.uproject`를 연 `UnrealEditor.exe`만 찾아 창 닫기를 요청하고 180초 기다린다. 다른 프로젝트의 에디터는 건드리지 않는다.
   2. `Build.bat <EditorTarget> Win64 Development -Project=<uproject> -WaitMutex`. 출력에서 ` error `와 `Result:` 줄만
      30줄까지 보여 준다.
   3. `UnrealEditor.exe "<uproject>" -ModelContextProtocolStartServer`로 시작한다(교훈 L22: 커맨들릿이 사람별 MCP
      설정을 다시 써서 자동 시작이 꺼질 수 있으므로 늘 플래그로 켠다).
   4. MCP 포트(기본 8000)가 TCP 연결을 받을 때까지 2초마다 확인한다(최대 420초). 창 제목으로 확인하지 않는 이유:
      창 제목은 에디터 언어에 따라 바뀐다(예: 한국어 UI는 `언리얼 에디터`. 예시 프로젝트에서 옛 스크립트가 이 제목을 찾았다).
   5. `-QaDir`가 있으면 `Saved/Logs/<Project>.log`의 현재 길이(바이트)를 `<QaDir>/log_offset.txt`에 쓴다. QA 스크립트가
      "이번 실행에서 새로 생긴 로그"만 읽을 때 쓴다(`testing.md` §6).
5. 기대 출력(성공):
   ```text
   Result: Succeeded
   EDITOR READY pid=12345 mcp=127.0.0.1:8000. Now make a first unreal-mcp call (list_toolsets) in the Lead session; reconnect MCP only if it fails.
   ```
   종료 코드 0.
6. Lead가 첫 `unreal-mcp` 호출(`list_toolsets`)을 한다. 그 뒤는 하네스마다 다르다(하네스 README 「MCP 다시 붙이기」, Lead 규칙의 Editor lifecycle 줄). 다시 붙지 않으면 MCP 다시 붙이기를 한다. 확인: `list_toolsets`가 응답한다(`mcp.md` §5).
7. 모아 둔 QA를 이 에디터에서 한 번에 돌린다(`{{AGENT_PREFIX}}-qa`에게 지시).
8. 구현 단계(phase 4)의 완료 조건: 바뀐 모든 대상이 빌드됨(`Result: Succeeded`). 빌드 안 된 코드로 QA를 시작하지 않는다.

## 3. 실패 처리

| 출력 / 종료 코드 | 뜻 | 할 일 |
|---|---|---|
| `EDITOR STILL OPEN (save or dismiss its dialogs, then rerun)` / 1 | 저장 확인 대화 상자, 모달 창, 응답 없음 | 사용자에게 에디터 화면을 봐 달라고 한다. 저장할지 말지는 사용자가 정한다. Lead가 프로세스를 강제로 죽이지 않는다(사람 작업 유실 위험) |
| ` error C....` 줄과 `BUILD FAILED exit=<n>` | 컴파일 오류 | 오류 줄(파일:줄, 코드)을 그대로 작업자에게 넘겨 고치게 한다. 흔한 것은 `rules/ue-cpp.md`의 빌드 함정 목록(교훈 L23). 같은 오류가 두 번이면 heavy 작업자로 |
| `Unable to build while Live Coding is active` 류 | 에디터가 안 닫힌 채 빌드됨 | 스크립트 1단계가 실패한 것. 에디터를 닫고 다시 |
| `MISSING ...\UnrealEditor.exe (check -UeRoot)` / 1 | `-UeRoot`가 틀림 | 엔진 설치 폴더(`Engine\`을 가진 폴더)로 고친다 |
| `PASS -Uproject <path>.uproject` / 1, `MISSING <path> (check -Uproject)` / 1 | `-Uproject`가 없거나 틀림(현재 폴더 기준 상대 경로) | 저장소 루트에서 `{{ENGINE_PROJECT_FILE}}`을 준다. `{{LEAD_BUILD_CMD}}`에는 이미 들어 있다 |
| `EDITOR EXITED during start` / 1 | 시작 중 크래시(모듈 로드 실패, 플러그인 버전) | `Saved/Logs/<Project>.log` 끝과 `Saved/Crashes/`를 읽는다. 하위 에이전트(heavy)에게 원인 분석을 맡긴다 |
| `MCP PORT 8000 NOT OPEN after 420 s` / 1 | 플러그인 꺼짐, 포트 충돌, 셰이더 컴파일이 오래 걸림 | `mcp.md` §2 실패 표 |

## 4. 에디터를 닫고 해야 하는 일 (Lead가 돌리는 헤드리스 작업)

| 작업 | 명령 모양 | 왜 닫나 | 문서 |
|---|---|---|---|
| 에셋 생성 스크립트 | `UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script="<abs>.py"` | 에디터가 연 패키지를 스크립트가 저장하면 충돌·덮어쓰기 | `import.md` |
| 현지화 수집·컴파일 | `UnrealEditor-Cmd.exe <uproject> -run=GatherText -config="..."` | `.locres`·`.po`를 에디터가 잡고 있음 | `localization.md` |
| 새 프로세스가 필요한 자동 시험 | `UnrealEditor-Cmd.exe <uproject> -ExecCmds="Automation RunTests ...; Quit" -NullRHI ...` | 닫을 필요는 없다. 다만 다른 설정(`-CustomConfig=`)이나 맵 로드가 필요해 열린 에디터에서 못 돌린다 | `testing.md` §3 |

순서: 에디터 닫기(스크립트의 1단계만 필요하면 사용자에게 닫아 달라고 하거나 `rebuild_editor.ps1`을 빌드 후 다시 여는 용도로
쓴다) → 헤드리스 작업 → `{{LEAD_BUILD_CMD}}`(C++ 변경이 없으면 빌드는 바로 끝나고 에디터만 다시 열린다) → 첫 `list_toolsets` 호출.

여러 헤드리스 스크립트 사이에 순서가 있으면(앞 스크립트가 만든 에셋을 뒤가 읽음) 계획 문서에 순서를 적는다
.

## 5. 배경에서 느려지는 에디터 (교훈 L20)

- 에디터 설정 "Use Less CPU when in Background"(`bThrottleCPUWhenNotForeground`)가 켜져 있으면, 에디터 창에 초점이
  없을 때 최대 약 3 fps로 돈다. 엔진 소스: `Editor/UnrealEd/Private/EditorEngine.cpp`의 `GetMaxTickRate`(배경이면
  `MaxTickRate = 3.0f`)와 `ShouldThrottleCPUUsage`(초점 없음 + 커맨들릿 아님 + **자동 시험 중 아님**일 때 이 설정을
  따름). 예시 프로젝트에서 M1 계획 :43: 초점 없는 PIE가 11초에 33프레임.
- 그래서 PIE로 타이밍을 보는 QA는 시작 전에 끄고 끝나면 켠다(`agent-blocks.md` `ENGINE_BLOCK_QA`). 자동 시험과
  커맨들릿은 엔진이 예외로 두므로 손댈 필요 없다.
- 반대로, 에디터가 배경에서 이 설정을 끈 채 오래 있으면 CPU를 2~2.5코어씩 먹어 Tern·AI 도구 입력이 버벅인다
  (하네스 제한 기록). QA가 끝나면 반드시 켜져 있어야 한다. QA 보고에 "restore failed"가 있으면 Lead가 Editor
  Preferences > General > Performance에서 직접 켠다.

## 6. 하지 않는 것

- 하위 에이전트에게 "빌드해", "에디터를 다시 켜", "`rebuild_editor.ps1`을 돌려"라고 지시하는 것. 규칙이 지시서보다 우선하므로
  에이전트는 거부하고, 시간만 버린다.
- 이름으로 `UnrealEditor`를 모두 죽이는 것(`taskkill /IM`). 사용자가 다른 프로젝트를 열어 두었을 수 있다(교훈 L39와 같은 이유).
- QA 도중에 빌드하는 것. QA를 멈추고, 묶음으로 빌드한 뒤 QA를 처음부터 다시 한다.
