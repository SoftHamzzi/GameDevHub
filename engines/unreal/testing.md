# Unreal 시험 (Automation Test, PIE, 시나리오, 성능)

시험 정책(무엇을 얼마나 엄격히 시험하나, 엔진 내부를 단언하지 않기, 사람 행)은 `core/workflow/test-policy.md`가 원본이다.
이 문서는 Unreal에서 그 정책을 **어떻게** 실행하는지다. 화면 캡처와 아이콘 캡처(증거 파일)는 `capture.md`.

## 1. 시험 코드 쓰는 법

위치: `{{UE_PROJECT_DIR}}/Source/{{UE_GAME_MODULE}}/Tests/`. 게임 모듈 안에 두므로 별도 시험 모듈이 필요 없다.

```cpp
#if WITH_DEV_AUTOMATION_TESTS && !UE_BUILD_SHIPPING
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMyGameWalletSpendTest, "MyGame.Economy.Wallet.Spend",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMyGameWalletSpendTest::RunTest(const FString& Parameters)
{
	// 규칙 시험: 플레이어가 보는 결과를 단언한다(잔액, 거부 여부).
	TestEqual(TEXT("balance after spend"), Wallet.Balance, 700);
	TestTrue(TEXT("overspend is refused"), !Wallet.TrySpend(10000));
	return true;
}
#endif
```

- 이름 규칙: `{{ENGINE_TEST_FILTER}}.<Area>.<Sub>.<Name>`(예: 예시 프로젝트에서 `예시 프로젝트에서.Coop.Server.SaleCommit`,
  `예시 프로젝트에서.Physics.GrabMath.AxisCaps`). 앞부분이 같아야 `RunTestsByFilter {filterExpression: "StartsWith:MyGame.Economy"}`처럼
  묶어서 돌릴 수 있다.
- 가드: `#if WITH_DEV_AUTOMATION_TESTS && !UE_BUILD_SHIPPING`(에디터 전용 API를 쓰면 `&& WITH_EDITOR`도). 출시 빌드에 시험이
  들어가지 않게 한다.
- 플래그: 예시 프로젝트에서 모두 `EditorContext | EngineFilter`를 썼다. 에디터 안과 `UnrealEditor-Cmd` 헤드리스 둘 다에서 돈다.
- `TestTrue`·`TestNotNull`·`TestFalse`는 (설명, 값) 두 인자다(교훈 L23, 빌드 오류 C2660).
- 플레이테스트 버그 회귀 시험에는 첫 줄 위에 `// BUG: BUG-YYYYMMDD-N | 증상 | 원인 | 날짜` 주석을 단다(core 규칙).
- 여러 프레임이 필요한 시험은 `IMPLEMENT_COMPLEX_AUTOMATION_TEST` 또는 `ADD_LATENT_AUTOMATION_COMMAND`의 잠복(latent) 명령을 쓴다.
  잠복 명령의 `Update()`는 끝났으면 `true`, 아니면 `false`를 돌려주고, 시간 제한을 직접 둔다(예: 예시 프로젝트에서
  `Tests/VendM5cNetworkTestBase.cpp`의 `Deadline`).

### 1.1 서버 세계 픽스처

게임 규칙(경제, 상태 전이)은 PIE 없이 시험한다. 시험 안에서 게임 세계를 만들고 게임 모드·플레이어 컨트롤러를 넣는 픽스처를
하나 두고 모든 규칙 시험이 그것을 쓴다(예: 예시 프로젝트에서 `Tests/GameCoopFixture.h`, 4인 서버 세계, `Join(TEXT("Name"))`).

**픽스처 한계(교훈 L26):** 이렇게 만든 컨트롤러에는 `ULocalPlayer`가 없다. 로컬 플레이어가 필요한 코드(입력 하위 시스템,
HUD, 뷰포트)를 부르는 시험은 실패한다. 이것은 규칙이 틀린 것이 아니라 픽스처 한계다. 시험을 고친다(그 부분을 시험에서
빼거나 로컬 플레이어가 필요 없는 함수로 나눔). 규칙 단언을 약하게 하지 않는다.

### 1.2 엔진 내부를 단언하지 않는다 (교훈 L26)

나쁜 예(실제로 깨졌던 것): GC가 언제 객체를 지우는지, NetGUID 캐시 내용, 액터 이름(`MyActor_C_3`), Tick 순서. 엔진이
바뀌거나 시험 순서가 바뀌면 깨진다. 대신 플레이어가 보는 결과(잔액, 물건 개수, 화면에 보이는 상태 값, 복제된 값이 모든
클라이언트에서 같음)를 단언한다.

## 2. 열린 에디터에서 MCP로 돌리기 (QA 기본)

순서(`ue-qa`가 한다, 호출은 하나씩):

1. `AutomationTestToolset.AutomationTestToolset` `DiscoverTests {}` — 세션마다 처음 한 번. 안 하면 새로 빌드한 시험이 목록에 없다.
2. `ListTests {nameFilter: "MyGame.Economy"}` — 이름이 맞는지 확인.
3. `RunTestsByFilter {filterExpression: "StartsWith:MyGame.Economy"}` 또는 `RunTests {testNames: ["MyGame.Economy.Wallet.Spend"]}`.
4. `GetTestStatus {}`를 몇 초 간격으로 불러 끝날 때까지 기다린다.
5. `GetTestResults {}` — 시험마다 성공/실패와 오류 문장.
6. 다음 묶음은 앞 묶음이 끝난 뒤에.

열린 에디터에서 안 되는 시험: 다른 설정(`-CustomConfig=`)이 필요한 네트워크 시험, 특정 맵을 열어야 하는 시험(에디터가 다른
맵을 열고 있음). 예시 프로젝트에서 F1 계획 :93: MCP `RunTests`로 돌린 네트워크 시험이 `-CustomConfig=Null`이 없어 실패했고, 별도
헤드리스 프로세스로 돌렸다. → §3.

## 3. 헤드리스로 돌리기 (Lead가 실행)

`UnrealEditor-Cmd.exe`는 에디터 바이너리이므로 Lead가 띄운다(교훈 L21). QA는 명령을 만들어 Lead에게 주고 로그를 읽는다.

```bash
"{{UE_ROOT}}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" \
  -unattended -NullRHI -nop4 -nosplash \
  -ExecCmds="Automation RunTests MyGame.Economy+MyGame.Save; Quit" \
  -TestExit="Automation Test Queue Empty" \
  -abslog="{{PROJECT_ROOT}}/{{UE_PROJECT_DIR}}/Saved/QA/economy.log"
```

- 여러 이름은 `+`로 잇는다. 이름은 앞부분 일치로 묶인다.
- 맵이 필요한 시험은 `.uproject` 다음에 맵 경로를 위치 인자로 준다(예: `"<uproject>" /Game/Maps/Lvl_Test ...`, 예시 프로젝트에서
  `Scripts/QA/m5c_scenarios.py:100`).
- `-CustomConfig=<Name>`: `Config/Custom/<Name>/*.ini`를 위에 얹는다. 예: 예시 프로젝트에서 `Config/Custom/Null/DefaultEngine.ini`에
  Steam 대신 Null 온라인 서브시스템을 두고 로컬 네트워크 시험을 `-CustomConfig=Null -nosteam`으로 돌렸다.
- `-NullRHI`: 화면 없이. 렌더 결과를 보는 시험(캡처)은 `-NullRHI` 없이 돌린다.
- 에디터가 열려 있어도 돌릴 수 있다. 다만 같은 `Saved/` 파일(설정, 로그)을 다투지 않게 `-abslog`로 다른 로그 파일을 준다.

결과 읽기(엔진 소스 `AutomationControllerManager.cpp:43`, `AutomationCommandline.cpp:503`에서 확인):

```text
LogAutomationController: Display: Test Completed. Result={Success} Name={Spend} Path={MyGame.Economy.Wallet.Spend}
LogAutomationController: Display: Test Completed. Result={Fail} Name={Refund} Path={MyGame.Economy.Wallet.Refund}
LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: 0 ****
```

- 판정은 `Result={...}` 줄로 한다. `grep -c "Result={Success}"`와 `grep "Result={Fail}"`.
- 끝 줄의 `EXIT CODE: -1`은 실행 중 치명 오류가 기록됐다는 뜻이고, 시험이 모두 성공해도 나올 수 있다.
  시험 결과로 쓰지 않는다.
- 실패한 시험의 이유는 그 시험 이름 근처의 `Error:` 줄이다. 맵이 없어서 실패한 것(`requires editor map ...` 같은 AddError)은
  환경 문제이므로 확인표에 `미확인`(이유)으로 적고 `실패`로 적지 않는다.

## 4. 여러 플레이어 (리슨 서버 + 클라이언트)

MCP `StartPIE`는 한 세션만 연다. 여러 플레이어는 C++ 시험이 PIE 설정을 바꿔서 연다:

```cpp
auto* Play = GetMutableDefault<ULevelEditorPlaySettings>();
const FMyPlaySettingsSnapshot Saved = FMyPlaySettingsSnapshot::Capture();   // 사용자 설정 보관
Play->SetRunUnderOneProcess(true);
Play->SetPlayNetMode(PIE_ListenServer);
Play->SetPlayNumberOfClients({{PLAYER_COUNT}});
ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
ADD_LATENT_AUTOMATION_COMMAND(FMyRestorePlaySettingsCommand(Saved));      // 시작 직후 사용자 설정 되돌림
```

- 사용자의 PIE 설정을 반드시 되돌린다. 안 그러면 사람이 다음에 Play를 누를 때 4인 PIE가 뜬다(예: 예시 프로젝트에서
  `Tests/GamePlaySettingsRestore.h`의 스냅숏 구조체).
- 그 뒤 잠복 명령이 `GEngine->GetWorldContexts()`에서 `EWorldType::PIE` 세계를 모아 서버(`NM_ListenServer`)와 클라이언트를 찾는다.
- 끝날 때 `GEditor->RequestEndPlayMap()`과 PIE 종료 대기(시간 제한 포함).
- 사람이 눈으로 보는 2창 시험(메뉴로 방 만들기·참여 같은 실제 입력 경로)은 독립 실행 두 개:
  `UnrealEditor.exe "<uproject>" -game -windowed -ResX=1280 -ResY=720 -log=<ID>_Host.log`와 로그 이름만 `<ID>_Client.log`로 바꾼 것
  (필요하면 `-CustomConfig=<Name>`). Lead가 띄우고 computer-use 마우스·키보드로 실제 버튼을 누른다. 세팅용 콘솔은 `-game` 창의
  `~`. MCP 호출이나 PIE 자동 접속으로 메뉴 경로를 대신 통과시키지 않는다. 양쪽 로그와 화면을 따로 남긴다.

## 5. 지연(latency) 모의

- 시험 안에서 세계마다: `GEngine->Exec(World, TEXT("Net PktLag=50"))`, 끝나면 `Net PktLag=0`.
- `PktLag`은 한 방향 지연이다. 서버와 클라이언트 양쪽에 50을 주면 왕복(RTT)은 약 100 ms다. 계획의 기준이 RTT인지 한 방향인지
  적고, 실제 측정 RTT를 기록한다.
- PIE의 Network Emulation(에디터 설정 > Level Editor > Play > Multiplayer Options)이 켜져 있으면 모든 연결에 PktLagMin/Max를
  걸고, 그 뒤 `Net PktLag=0`으로 지워지지 않는다. 시험은 시작할 때
  `Play->NetworkEmulationSettings.bIsNetworkEmulationEnabled = false`로 끈다.
- 실제 적용된 지연을 로그로 남기면(예: 연결마다 `PktLag` 값을 출력하는 디버그 명령, `DO_ENABLE_NET_TEST` 가드) 설정이 먹었는지
  의심할 일이 없다.

## 6. 시나리오 실행기와 평가기 (사람 눈 대신 숫자로 판정할 때)

계획의 확인 행이 "4인 PIE에서 X를 하면 Y가 된다"이고 숫자로 판정할 수 있으면, 다음 모양을 쓴다:

1. **실행기(게임 안):** 콘솔 명령 `<prefix>.Test.Scenario <Name> <Seconds>`(서버 명령)가 정해진 동작을 돌리고 결과를 CSV나
   로그 줄 `Scenario <Name> end ... record=<path>`로 남긴다. QA는 PIE 중 Slate "Cmd" 칸에 `ServerExec <명령>`을 친다(`mcp.md` §4).
   또는 `Saved/QA/<id>/autorun.txt`에 한 줄 한 명령을 써 두면 플레이어가 다 들어왔을 때 디버그 하위 시스템이 실행하고 파일을
   `autorun.done.txt`로 바꾸는 방식도 썼다.
2. **대기기(파일만):** 키트의 `{{TOOLS_DIR}}/wait_log.py <끝-정규식> [실패-정규식] [timeout]`이 `Saved/Logs/<Project>.log`를 `log_offset.txt`(`rebuild_editor.ps1 -QaDir`가 쓴
   길이)부터 읽어 끝 줄을 기다린다. 맞는 줄을 찍고, 구간을 `Saved/QA/seg_<시각>.log`로 저장하고(`SEGMENT=...`), 새 끝 위치를 offset에 다시 저장해
   다음 실행은 새 로그만 본다. 종료 코드 0 일치 / 1 실패 정규식 / 2 시간 초과. 예(자동화 시험 하나):
   `python "{{TOOLS_DIR}}/wait_log.py" "Test Completed\. Result=\{(Success|Fail)\}" "Fatal error" 120 --project {{UE_PROJECT_DIR}}`.
   시나리오 이름·결과 CSV 경로를 뽑는 일은 프로젝트의 평가기가 구간 파일을 읽어 한다.

## 7. 성능 측정 (`{{PERF_TARGET}}`)

엔진 폴더는 재는 방법만 준다. 목표 기기·fps는 사용자 값이다.

- 목표 기기에서 패키지 빌드 또는 `-game` 실행으로 잰다. 에디터 PIE 숫자는 에디터 비용이 섞여 목표 판정에 쓰지 않는다.
- 화면 숫자: 콘솔 `stat fps`, `stat unit`(Game/Draw/GPU 스레드 시간). 기록용: `stat startfile` / `stat stopfile` 또는
  `csvprofile start` / `csvprofile stop`(결과 `Saved/Profiling/`). 깊은 분석은 Unreal Insights(`-trace=cpu,gpu,frame`).
  `미확인`: https://dev.epicgames.com/documentation/en-us/unreal-engine/stat-commands-in-unreal-engine ,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/csv-profiler-in-unreal-engine
- 동기화 시험에서 프레임 고정이 필요하면 `t.MaxFPS <n>`.
- 성능 숫자는 확인표에 측정값과 조건(기기, 해상도, 플레이어 수)을 함께 적는다. "부드럽다"는 사람 행이다.

### 7.1 성능 기록 파서 패턴 (스크립트는 키트에 없다)

측정 시나리오가 줄마다 `<Tag> key=value ...` 형태의 로그를 남기게 하고, 작은 Python 파서(표준 라이브러리만)가 `wait_log.py`가
쓴 구간 파일(`seg_*.log`)을 읽어 수치(평균·p95 프레임 시간, 최소 fps)를 계산해 한 줄 요약과 CSV로 낸다. 규칙: 로그 형식을 먼저 정한다(시나리오가 쓴다),
기준 숫자는 계획 문서의 상수, 파서 자체는 손으로 만든 작은 로그 입력으로 시험한다. 파서는 프로젝트마다 형식이 달라 키트에 코드로 넣지 않았다. 숫자는 확인표에 조건과 함께 적고, "부드럽다"는 사람 행이다.

## 8. 반복 패턴 (프로젝트 값만 다르고 모양이 같은 것)

### 8.1 autorun 파일로 콘솔 명령 실행

콘솔 칸에 직접 치지 않고, 게임(디버그) 하위 시스템이 `Saved/QA/<ID>/autorun.txt`를 **한 번만** 읽어 줄마다 콘솔 명령으로 실행하게 한다.
빈 줄과 `#` 주석은 무시하고, 줄마다 `<Tag> cmd=<줄> ok=<0|1>`을 로그에 남기고, 다 읽으면 파일을 `autorun.done.txt`로 이름을 바꾼다(재실행 방지).
시험이 건드린 콘솔 변수는 끝날 때 되돌리고 `restore cvar=...`를 남긴다. 조건(예: 플레이어가 다 들어옴)이 맞을 때만 실행한다. 순서: autorun 파일을 쓴다 → PIE 시작 → `wait_log.py`로 끝 줄을 기다린다.

### 8.2 에셋 지우기는 전부 아니면 전혀 (`*_DRY_RUN`)

에셋 삭제 스크립트는 환경 변수 `<PREFIX>_DRY_RUN=1`이면 아무것도 지우지 않고 목록만 찍는다. 실제 실행은 (1) 대상 목록을 만들고, (2) 대상마다
AssetRegistry `GetReferencers`로 대상 밖 참조자가 있는지 확인해 하나라도 있으면 **아무것도 지우지 않고** 참조자를 찍고 실패하고, (3) 없을 때만 한 번에 지우고, (4) 지운 뒤 같은 목록이 정말 없는지 확인한다.
판정은 로그 한 줄(`DELETED n` 또는 `ABORT referencer ...`)로 한다. 먼저 DRY_RUN 결과를 사용자에게 보여 주고 승인을 받는다.
