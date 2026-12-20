# Unreal QA 함정 목록

QA 에이전트(`ue-qa`)와 Lead가 알아야 할, Unreal에서 실제로 시간을 잃은 일들이다. 한 줄 요약은 `agent-blocks.md`
`ENGINE_BLOCK_QA`에 있고, 여기는 이유와 확인 방법이다.

**이 기록의 출처는 키트를 만든 원본 프로젝트다.** 새 프로젝트에는 아직 자기 기록이 없다. 엔진 판이
다르면 각 행을 첫 QA에서 다시 확인한다.

새 함정(새 프로젝트의 첫 실패 포함)을 기록하는 순서:
1. QA가 보고서의 Open 항목에 "QA quirk 후보"로 증상, 명령, 증거(로그 경로와 줄, 확인표 ID)를 적는다.
2. Lead가 증거로 사실을 확인한다. 확인 못 하면 기록하지 않고 확인표에 `미확인`(이유).
3. Lead가 프로젝트의 `DOCS/qa-notes.md`(처음이면 만든다)에 아래 표와 같은 열(증상 / 원인 / 할 일 / 근거)로 한 행을 더한다.
4. QA 행동을 바꿔야 하면 Lead가 **설치된** QA 에이전트 파일(`{{AGENT_PREFIX}}-qa`)의 QA 블록에 영어 한 줄을 직접 더한다(렌더를
   다시 돌려도 이미 설치된 파일은 바뀌지 않는다, `BOOTSTRAP.md` 11절).
5. 다른 Unreal 프로젝트에도 생길 일반 함정이면 키트의 이 표에도 더한다.

| # | 증상 | 원인 | 할 일 | 근거 |
|---|---|---|---|---|
| Q1 | PIE가 초당 몇 프레임만 돈다, 타이밍 측정이 엉망 | 에디터 창에 초점이 없으면 "Use Less CPU when in Background"가 최대 3 fps로 묶는다. 에이전트가 일할 때 사용자는 다른 창(Tern)을 보고 있다 | PIE 전 `ConfigSettingsToolset.ConfigSettingsToolset` `SetSectionProperties`(`Editor`/`General`/`EditorPerformanceSettings`, `{"bThrottleCPUWhenNotForeground":false}`), 끝·실패·중단 때 `true`로 되돌림. 되돌리기 실패는 보고 | 엔진 `EditorEngine.cpp` `GetMaxTickRate`(`MaxTickRate = 3.0f`), `ShouldThrottleCPUUsage`; 예시 프로젝트에서 M1 계획 :43(11초 33프레임); 교훈 L20 |
| Q2 | 위 설정을 끈 채 두면 사용자의 Tern·AI 도구 입력이 버벅인다 | 배경 에디터가 2~2.5코어를 계속 씀 | Q1의 되돌리기를 빠뜨리지 않는다. 자동 시험·커맨들릿은 엔진이 스로틀에서 빼 주므로 끌 필요 없다 | 하네스 제한 기록엔진 `ShouldThrottleCPUUsage`의 `!GIsAutomationTesting && !IsRunningCommandlet()` |
| Q3 | 남쪽을 보게 yaw -90을 넣었는데 0(동쪽)으로 저장됨 | 마커(배치 액터)의 yaw 음수 입력이 0으로 저장됐다 | 남쪽은 270처럼 0~360 값으로 넣고, 저장 뒤 다시 읽어 확인 | 교훈 L25, 예시 프로젝트에서 에이전트 파일 `ue-qa.md:32-33` |
| Q4 | 맵 마커를 QA가 옮겨서 다음 시험이 달라짐 | QA가 시험 편의로 위치를 바꿈 | 지시서가 허락할 때만 옮기고, 옮긴 것(액터, 전, 후)을 모두 보고 | 예시 프로젝트에서 `ue-qa.md` |
| Q5 | MCP 호출이 거부되거나 결과가 섞임 | 서버가 게임 스레드에서 한 번에 하나만 처리 | 호출을 겹쳐 보내지 않는다. 시험 묶음도 하나 끝나고 다음 | `mcp.md` §1, 예시 프로젝트에서 M4a :284 |
| Q6 | `StartPIE`가 오류 | 이미 PIE 중 | `IsPIERunning` 먼저. 남은 PIE는 `StopPIE` 후 시작 | `EditorAppToolset` 설명 |
| Q7 | 4인 PIE를 MCP로 열 수 없다 | `StartPIE`에 플레이어 수·넷 모드 인자가 없음. 창 밖 모드는 뷰포트 안으로 바뀜 | 여러 플레이어는 C++ 자동 시험이 `ULevelEditorPlaySettings`를 바꿔 연다 | `testing.md` §4, 예시 프로젝트에서 F1 :94 |
| Q8 | 네트워크 시험이 에디터 안 `RunTests`에서만 실패 | 시험이 다른 설정(`-CustomConfig=Null`의 Null 온라인 서브시스템)이나 특정 맵을 요구 | Lead가 헤드리스 `UnrealEditor-Cmd`로 돌린다. 환경 탓 실패는 `미확인`(이유) | `testing.md` §3, 예시 프로젝트에서 F1 :93 |
| Q9 | 새로 만든 시험이 `ListTests`에 없음 | 시험 목록은 세션 시작 때 한 번 모은다 | `DiscoverTests`(필요하면 `bForceRediscover: true`) | `AutomationTestToolset` 설명, 예시 프로젝트에서 M1 :639 |
| Q10 | `Net PktLag=0`을 했는데도 지연이 남음 | PIE Network Emulation이 모든 연결에 PktLagMin/Max를 건다 | 시험 시작 때 `NetworkEmulationSettings.bIsNetworkEmulationEnabled = false` | `testing.md` §5 |
| Q11 | 지연 100을 걸었는데 RTT가 200 | `PktLag`은 한 방향, 양쪽에 걸면 두 배 | 기준이 RTT인지 적고 실제 RTT를 기록 | 예시 프로젝트에서 M1 :44, M5b :175 |
| Q12 | 헤드리스 시험 로그 끝이 `EXIT CODE: -1`인데 시험은 전부 성공 | 실행 중 치명 오류 플래그가 켜짐(시험과 무관할 수 있음) | `Result={...}` 줄로 판정 | 엔진 `AutomationCommandline.cpp:503`, 예시 프로젝트에서 F1M7e 로그 |
| Q13 | 빌드 뒤 MCP 도구가 "세션 없음" | 에디터가 바뀌어 세션이 끊김 | 하위 에이전트는 멈추고 blocked 보고. Lead가 첫 `list_toolsets` 호출로 다시 붙고, 그 호출이 실패할 때만 MCP 다시 붙이기(하네스 README) | 교훈 L21 |
| Q14 | 다음 에디터 시작에서 MCP 서버가 안 뜸 | 헤드리스 실행이 사람별 MCP 설정을 `bAutoStartServer` 없이 다시 씀 | 시작은 늘 `-ModelContextProtocolStartServer`(빌드 스크립트가 붙임) | 교훈 L22 |
| Q15 | 콘솔 명령을 칠 곳이 없음 | MCP에 콘솔 실행 도구가 없음 | PIE 중 `SlateInspectorToolset` `Snapshot`으로 "Cmd" 칸을 찾아 `Type {ref, text, submit: true}`. 서버에서 돌 명령은 `ServerExec <명령>` | 예시 프로젝트에서 `ue-qa.md:24-31` |
| Q16 | `FocusOnActors`가 PIE 중 안 됨 | 도구 제한 | PIE 전에 쓰거나 `SetCameraTransform` | `EditorAppToolset` 설명 |
| Q17 | 스크린숏이 원하는 순간이 아님 | `CaptureViewport`는 지금 화면 한 장, 시간 인자 없음 | 정해진 순간은 게임 쪽 명령(시나리오)으로 멈추거나 상태를 만든 뒤 찍는다. VFX 시간 지정 캡처는 `vfx-niagara.md` §5 | 예시 프로젝트에서 VFX 문서 §8.2 |
| Q18 | 시험이 맵을 못 열어 실패(`requires editor map ...`) | 열린 에디터의 맵이 다름, 맵 경로 오타 | 맵 경로를 위치 인자로 준 헤드리스 실행, 또는 Lead가 에디터에서 그 맵을 연다 | 예시 프로젝트에서 `VendM5cNetworkTestBase.cpp` |
| Q19 | 시험 픽스처에서 입력·HUD 코드가 null | 픽스처 컨트롤러에 `ULocalPlayer`가 없다 | 픽스처 한계로 보고 시험을 고친다. 규칙 단언은 약하게 하지 않는다 | 교훈 L26 |
| Q20 | 창 제목으로 에디터 준비를 기다리는 스크립트가 영원히 기다림 | 창 제목이 UI 언어에 따라 바뀜(한국어 `언리얼 에디터`) | MCP 포트로 확인(`tools/rebuild_editor.ps1`) | 예시 프로젝트에서 옛 `rebuild_editor.ps1` |
| Q21 | 맵이 PIE에서 마우스를 먼저 잡아서, 클릭·이동 시험이 안 되거나 에디터가 마우스를 놓지 않음 | 게임이 시작할 때 `bCaptureMouseOnLaunch`와 `FInputModeGameOnly`로 마우스를 잡고, 에디터 PIE 설정 `GameGetsMouseControl`이 켜져 있으면 에디터가 놓아 주지 않는다 | PIE·네트워크 시험 전에 `ULevelEditorPlaySettings::GameGetsMouseControl`을 `false`로 하고, 끝·실패·중단에서도 원래 값으로 되돌린다. `DefaultInput.ini`나 게임 코드를 시험 때문에 바꾸지 않는다 | 예시 프로젝트에서 에이전트 파일 `ue-qa.md` 마우스 줄, `agent-blocks.md` `ENGINE_BLOCK_QA` |
| Q22 | `FWaitForInteractiveFrameRate`(자동화 시험의 프레임 대기)가 끝나지 않거나 3 fps에서 멈춤 | 에디터가 배경이면 `bThrottleCPUWhenNotForeground`가 틱을 최대 3 fps로 묶어, 기다리는 프레임률에 못 닿는다 | Q1과 같이 시험 동안만 `bThrottleCPUWhenNotForeground=false`, 끝나면 되돌림(헤드리스 `UnrealEditor-Cmd`는 엔진이 스로틀에서 빼 준다) | Q1, 엔진 `ShouldThrottleCPUUsage`, 예시 프로젝트에서 QA 기록 |

## 확인표에 적는 법 (Unreal 예)

- 자동 시험: `통과 — MyGame.Economy.Wallet.* 6/6 Result={Success} (MCP RunTestsByFilter, 2026-11-08)`처럼 이름, 개수, 방법, 날짜.
  em dash는 문서 안이라 괜찮다(게임 화면 글자 규칙은 게임 텍스트에만 해당).
- PIE: 무엇을 했는지(명령, 플레이어 수), 본 값, 스크린숏 경로(`{{UE_PROJECT_DIR}}/Saved/QA/<plan>/<ID>.png`).
- 느낌(부드러움, 재미, 동기화가 자연스러운가)은 `사람 확인 필요`.
