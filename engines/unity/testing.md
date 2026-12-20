# Unity 시험

키트의 시험 원칙(3단계 시험, 엔진 내부 금지, 기대값은 계획에서, 100번 반복 금지)은 `core/workflow/test-policy.md`가 원본이다.
이 문서는 그 원칙을 Unity에서 **어떻게** 하는지만 적는다.

출처: Unity Test Framework 명령줄 참조
https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/reference-command-line.md ,
Unity CLI build-run-test 참조 https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/build-run-test.md ,
NUnit 3 결과 형식 https://docs.nunit.org/articles/nunit/technical-notes/usage/Test-Result-XML-Format.html .
Unity에서 실제로 돌려 보지 않았다(미확인). `parse_nunit.py`는 손으로 만든 NUnit 3 XML로 확인했다(12절).

## 1. 도구

- **Unity Test Framework(UTF)**: Unity의 NUnit 기반 시험 도구(`com.unity.test-framework`, Unity 6에 기본 포함, 미확인).
- **EditMode 시험**: 에디터에서 돈다. 씬이나 플레이어 루프가 없다. 규칙(요금, 지갑, 저장, 카드 사용, 상태 전이)은 여기.
- **PlayMode 시험**: 플레이어 루프 안에서 돈다(`[UnityTest]`가 `IEnumerator`를 돌려주고 `yield return null`로 프레임을 넘긴다).
  물리, 프레임에 걸친 동작, 네트워크 세션은 여기.
- 결과는 **NUnit 3 XML**이다. 뿌리 `<test-run>`에 합계, 각 시험은 `<test-case result="Passed|Failed|Skipped|Inconclusive">`,
  실패는 `<failure><message/><stack-trace/></failure>`.

## 2. 시험 어셈블리

부트스트랩 6단계가 EditMode 시험 어셈블리와 시험 하나를 설치한다(4.1절): `Assets/Tests/EditMode/{{GAME_NAMESPACE}}.Tests.EditMode.asmdef`.
새 프로젝트에는 게임 어셈블리가 아직 없으므로 이 파일은 게임 어셈블리를 참조하지 않는다. 게임 코드가
`{{GAME_NAMESPACE}}.asmdef` 어셈블리에 생기면(`rules/unity-csharp.md` 1절) worker가 `"references"` 맨 앞에
`"{{GAME_NAMESPACE}}"`를 더한다. 그 뒤 모양:

`Assets/Tests/EditMode/{{GAME_NAMESPACE}}.Tests.EditMode.asmdef`:

```json
{
  "name": "{{GAME_NAMESPACE}}.Tests.EditMode",
  "rootNamespace": "{{GAME_NAMESPACE}}.Tests",
  "references": ["{{GAME_NAMESPACE}}", "UnityEngine.TestRunner", "UnityEditor.TestRunner"],
  "includePlatforms": ["Editor"],
  "overrideReferences": true,
  "precompiledReferences": ["nunit.framework.dll"],
  "autoReferenced": false,
  "defineConstraints": ["UNITY_INCLUDE_TESTS"]
}
```

`Assets/Tests/PlayMode/{{GAME_NAMESPACE}}.Tests.PlayMode.asmdef`: 위와 같되 `"name"`의 끝을 `PlayMode`로, `"references"`에서
`UnityEditor.TestRunner`를 빼고, `"includePlatforms": []`.

- `defineConstraints: UNITY_INCLUDE_TESTS`: 시험 코드가 플레이어 빌드에 들어가지 않게 한다.
- 위 필드 이름과 값은 UTF 문서의 "Create a test assembly"를 따른 것이다(미확인). 에디터의 Test Runner 창
  "Create EditMode Test Assembly Folder"로 만든 파일과 다르면 그 파일이 맞다. 다르면 이 절을 고친다.

## 3. 이름 규칙

| 대상 | 규칙 | 예 |
|---|---|---|
| 네임스페이스 | `{{ENGINE_TEST_FILTER}}.<Feature>` (`{{ENGINE_TEST_FILTER}}` = `{{GAME_NAMESPACE}}.Tests`) | `MyGame.Tests.Shop` |
| 클래스 | `<Feature>Tests` | `ShopFeeTests` |
| 메서드 | `<Unit>_<Condition>_<Outcome>` | `Sell_WhenFeeTenPercent_PaysNinety` |
| 회귀 시험 | 위 + 바로 위 줄에 `{{COMMENT_PREFIX}} BUG: BUG-YYYYMMDD-N \| symptom \| cause \| date` | |

필터는 이름 앞부분으로 고른다: `--filter "{{ENGINE_TEST_FILTER}}"`는 이 프로젝트 시험 전부, `"{{ENGINE_TEST_FILTER}}.Shop"`은 상점만.
UTF의 `-testFilter`는 전체 이름 목록(세미콜론) 또는 정규식을 받는다(미확인).

## 4. 예제 시험

### 4.1 부트스트랩 시험 (설치됨, 게임 코드 없음)

부트스트랩 6단계가 키트의 `engines/unity/bootstrap-test/`를 값을 채워 설치한다:

| 키트 파일 | 설치 위치 |
|---|---|
| `bootstrap-test/Tests.EditMode.asmdef` | `{{UNITY_PROJECT_DIR}}/Assets/Tests/EditMode/{{GAME_NAMESPACE}}.Tests.EditMode.asmdef` |
| `bootstrap-test/KitBootstrapTests.cs` | `{{UNITY_PROJECT_DIR}}/Assets/Tests/EditMode/KitBootstrapTests.cs` |

```csharp
using NUnit.Framework;
using UnityEngine;

namespace {{ENGINE_TEST_FILTER}}.Bootstrap
{
    public class KitBootstrapTests
    {
        [Test]
        public void Runner_InEditMode_RunsInsideTheEditor()
        {
            Assert.That(Application.isEditor, Is.True);
        }
    }
}
```

- 하는 일: 시험 어셈블리가 컴파일되고, 실행기가 찾고, 프로젝트 필터 `{{ENGINE_TEST_FILTER}}`가 고른다는 것만 보인다.
  게임 규칙도 조정값도 없다. 진짜 시험이 생기면 지워도 되고 실행기 연기 시험으로 남겨도 된다.
- 네임스페이스가 `{{ENGINE_TEST_FILTER}}`로 시작하므로 `--filter "{{ENGINE_TEST_FILTER}}"`가 이 시험을 고른다.
- 기대(어댑터 9.4): 시험 1개 통과. **미확인**: 실제 Unity 설치에서 컴파일·실행하지 않았다(키트 모의 설치는 파일 설치와 값
  채우기, asmdef JSON 읽기까지만 확인했다, `docs/verification.md`).

### 4.2 규칙 시험의 꼴 (게임 코드가 생긴 뒤)

계획이 규칙(요금, 지갑, 저장, 상태 전이)을 정하면 그 규칙 클래스를 보통 C# 클래스로 만들고 이 꼴로 시험한다. 아래
`FeeRule`과 숫자는 **꼴을 보이는 가상의 예**다: 실제 클래스 이름과 기대값은 그 계획(`DOCS/plan/...`)에서 온다. 키트는 게임
규칙도 숫자도 정하지 않는다.

```csharp
using NUnit.Framework;

namespace {{ENGINE_TEST_FILTER}}.Shop
{
    public class ShopFeeTests
    {
        [Test]
        public void Sell_WhenFeeTenPercent_PaysNinety()
        {
            // Expected values come from the plan (DOCS/plan/...), not from running the code.
            var fee = new FeeRule(percent: 10);
            Assert.AreEqual(90, fee.Payout(price: 100));
        }
    }
}
```

규칙을 MonoBehaviour가 아닌 보통 클래스에 두면 EditMode에서 장면 없이 시험할 수 있다(`rules/unity-csharp.md` 6절). 이 시험은
게임 어셈블리를 참조하므로 2절의 `"references"`에 `"{{GAME_NAMESPACE}}"`가 있어야 컴파일된다.

## 5. 실행

### 5.1 에디터가 **닫혀** 있을 때: `unity_test.py` (Lead만)

이 경로는 batch 에디터를 새로 띄운다. 에디터를 띄우는 일은 Lead 몫이므로(`agent-blocks.md` ENGINE_RULE_LINES,
`editor-lifecycle.md`) 하위 에이전트는 돌리지 않는다. QA는 5.2만 쓰고, 에디터가 없으면 blocked로 보고한다.

```bash
python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode EditMode --filter "{{ENGINE_TEST_FILTER}}"
python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode PlayMode --filter "{{ENGINE_TEST_FILTER}}"
```

- 안에서 `unity test <project> --mode <M> --output <file> --timeout 1800 --filter <F>`를 부르고, 결과 XML을 `parse_nunit.py`로 요약한다.
- 결과 파일: `{{UNITY_PROJECT_DIR}}/Logs/QA/tests-<Mode>-<시각>.xml`. `Logs/`는 `.gitignore`에 있어서 저장소 변경으로 보이지 않는다.
  확인표의 증거 칸에는 이 경로와 요약 줄을 적는다.
- CLI가 없으면 `--backend batch --unity-exe "{{UNITY_EXE}}"`: `Unity.exe -batchmode -projectPath P -runTests -testPlatform M
  -testResults F -logFile L [-testFilter X]`. **`-quit`를 붙이지 않는다**: 시험 실행기가 스스로 끝내며, `-quit`는 결과를 쓰기
  전에 끝낼 수 있다(UTF 명령줄 참조). `-runSynchronously`는 EditMode 전용이고 `[UnityTest]`를 걸러 낸다.

예상 출력(가짜 CLI로 재현, 12절):

```text
$ unity test C:\Work\MyGame --mode EditMode --output C:\Work\MyGame\Logs\QA\tests-EditMode-20261108-235425.xml --timeout 1800 --filter MyGame.Tests
result file: C:\Work\MyGame\Logs\QA\tests-EditMode-20261108-235425.xml
runner exit code: 8
FAILED: 1 passed, 1 failed, 1 skipped, 0 inconclusive, 3 total, 0.41s (...)
  Failed: MyGame.Tests.ShopFeeTests.Wallet_NeverNegative
      Expected: 0
        But was:  -5
      at MyGame.Tests.ShopFeeTests.Wallet_NeverNegative () [0x00010] in Assets/Tests/EditMode/ShopFeeTests.cs:27
  Skipped [Ignored]: MyGame.Tests.ShopFeeTests.Pending
      waiting for design
```

| 종료 코드 | 뜻 | 할 일 |
|---|---|---|
| 0 | 전부 통과, 실행된 시험 1개 이상 | 확인표 `통과` + 결과 파일 경로 |
| 1 | 실패한 시험 있음 | 확인표 `실패`. 원인이 코드인지 시험인지 증거로 가른다(core 시험 원칙). 같은 코드에 다시 돌리지 않는다 |
| 2 | 판정 없음: 결과 파일 없음(컴파일 오류, 라이선스, 프로젝트가 이미 열림, 충돌) | 로그를 본다. 프로젝트가 열려 있으면 5.2 |
| 3 | 실행된 시험이 너무 적음(필터가 아무것도 못 고름) | 필터와 어셈블리 이름 확인. **0개 실행은 통과가 아니다** |
| 14 | 시간 초과 | 한 번만 다시(일시적 원인이 보일 때만, 교훈 L28). 두 번이면 blocked |

### 5.2 에디터가 **열려** 있을 때(보통, QA): `unity command test run`

`unity test`는 자기 batch 에디터를 띄우므로 열린 프로젝트를 거부한다(종료 6 "already open in a running Editor").
**사용자·Lead의 에디터를 닫지 않는다**(Play 중일 수 있다). 열린 에디터 안에서 돌린다(출처 build-run-test 참조):

```bash
unity command editor status --project-path P            # playMode가 stopped일 때만 진행
unity command --detail full --format json --project-path P   # "test run"의 인자 이름(모드, 필터, 결과 파일)을 여기서 읽는다
unity command test run --detach --project-path P -- <위에서 읽은 인자>
unity job wait <job id> --timeout 1800 --project-path P
python "{{TOOLS_DIR}}/parse_nunit.py" <결과 XML 경로>
```

`test run`의 인자 이름과 결과 파일 위치는 문서에서 확인하지 못했다(미확인, adapter.md 「빈 항목」). 첫 프로젝트에서
카탈로그를 읽고 이 절에 정확한 명령을 적는다. 옛 Pipeline 패키지는 같은 명령을 `run_tests`라는 이름으로 낸다.

## 6. 여러 플레이어 시험

- **Multiplayer Play Mode(MPPM) 2.0** (`com.unity.multiplayer.playmode`): Unity 6000.3.0b4 이상, Windows·macOS. 에디터 플레이어
  최대 4개(주 에디터 + 복제 3개)와 빌드된 로컬 인스턴스 최대 4개. 복제 에디터는 GameObject를 편집할 수 없다.
  출처 https://docs.unity3d.com/Packages/com.unity.multiplayer.playmode@2.0/manual/index.html (미확인: 실행 안 함).
- 켜기: Window > Multiplayer > Multiplayer Play Mode에서 Player 2~4를 켠다(사용자 또는 Lead가 한 번). 그 뒤 주 에디터의
  Play가 복제들도 시작한다.
- 조종: 복제마다 Pipeline 서버가 따로 있다. `unity command editor status --instance "Player 2" --project-path P`처럼
  `--instance`로 고른다. 복제 폴더는 `<project>/Library/VP/<vpId>`.
- 확인표의 4인 행 예: "4명 접속 후 플레이어 3이 산 물건이 4명 화면에 같은 가격으로 보인다". 판정은 각 인스턴스의
  `script eval` 결과 또는 캡처. 동기화가 "느껴지는" 정도는 `사람 확인 필요`.
- 움직임이 필요한 행은 Game 뷰 캡처를 연번 PNG(`ScreenCapture.CaptureScreenshot` 또는 Recorder 패키지)로 모은 뒤
  `python "{{TOOLS_DIR}}/frames_to_gif.py" <dir> <out>.gif --pattern "frame_%04d.png"`(공통 도구, ffmpeg 필요)로 GIF를 만들고 경로를 증거 칸에 적는다.
  **미확인**: Unity에서 이 흐름을 돌려 보지 않았다(파일 이름은 캡처 방법에 맞춘다). 보기 좋음·움직임 자연스러움은 `사람 확인 필요`.

## 7. 시나리오 + 평가기 패턴

Unreal에서 쓰던 "시나리오가 상황을 만들고, 평가기가 계획의 기대값과 비교" 패턴을 Unity에서는 PlayMode 시험으로 한다.

1. 시나리오 = PlayMode 시험 하나. 씬을 불러오고(`SceneManager.LoadSceneAsync`), 입력 대신 게임 코드의 공개 메서드
   (서버 쪽 진입점)를 부르고, 프레임을 넘긴다.
2. 기대값 = 계획 문서의 값을 옮긴 ScriptableObject 또는 JSON(`Assets/Tests/PlayMode/Expected/<Feature>.json`). 코드를 돌려서
   나온 값을 기대값으로 쓰지 않는다(교훈 L28).
3. 평가기 = 시험 끝의 `Assert`. 화면에 보이는 결과(지갑 금액, 물건 주인, UI 텍스트 키)를 비교한다.
4. 결과 = NUnit XML. 확인표에는 시험 이름과 결과 파일 경로.

## 8. 3단계 시험을 Unity에 적용

| 단계 | 대상 | Unity에서 | 강도 |
|---|---|---|---|
| 규칙 | 요금, 지갑, 저장, 카드 사용, 상태 전이 | EditMode, 보통 C# 클래스 | 엄격. 경계값, 실패 경로까지. 약하게 바꾸지 않는다 |
| 네트워크·표시 | 복제, UI 갱신, 연출 | PlayMode(+ MPPM 수동 확인) | 정상 경로 하나 |
| 느낌 | 조작감, 동기화 체감, 재미 | 시험 없음 | 확인표 `사람 확인 필요` |

## 9. 성능 측정 (`{{PERF_TARGET}}`)

- 에디터 안 수치는 쓰지 않는다(에디터 오버헤드). **Development Build**를 만들고(`unity_build.py --profile` 또는 Build
  Profile에서 Development 체크) Profiler를 붙인다(Window > Analysis > Profiler, 대상 = 실행 중 플레이어).
- 기록: 측정 기기, 해상도, 장면, 프레임 시간 평균과 최악(ms), 같은 장면 3회 이상. 확인표의 증거 칸에 Profiler 캡처
  파일(`.data`) 경로.
- 기준값 `{{PERF_TARGET}}`은 계획에서 온다. AI가 정하지 않는다.

## 10. 지연(latency) 모의

- **Network Simulator**(Multiplayer Tools, `com.unity.multiplayer.tools`, Netcode for GameObjects + Unity Transport 필요):
  `NetworkManager` 오브젝트에 Network Simulator 컴포넌트를 붙이고 프리셋(예: 모바일 회선) 또는 지연·흔들림·손실 값을 고른다.
  출처 https://docs.unity3d.com/Packages/com.unity.multiplayer.tools@2.2/manual/network-simulator.html (미확인).
- 값은 계획이 정한다(예: "왕복 150 ms, 손실 2 %"). 프리셋 이름이나 값을 확인표에 적는다.
- 이 컴포넌트는 개발 전용으로 둔다(릴리스 빌드에 켜진 채 남지 않게, 빌드 전 확인 행).

## 11. 엔진 내부에 기대는 시험(쓰지 않는다)

core 원칙: 플레이어에게 보이는 결과를 단언하고 엔진 내부를 단언하지 않는다(교훈 L26). Unity에서 흔한 예:

- `GameObject.name`, 계층 경로(`"Canvas/Panel/Price"`)로 찾거나 비교
- `GetInstanceID()`, `NetworkObjectId` 값
- `Update`/`FixedUpdate` 실행 순서, "N프레임 뒤에 정확히" 같은 프레임 수
- `Object.Destroy`가 같은 프레임에 끝났는지, GC·`Resources.UnloadUnusedAssets` 시점
- 물리 결과의 정확한 float 같음(허용 오차를 쓴다)

픽스처 한계: EditMode에는 플레이어 루프와 네트워크 세션이 없다. 그런 동작은 PlayMode로 옮기거나 확인표에 `미확인`으로 둔다.
픽스처 한계 때문에 실패하는 시험은 시험을 고친다. 규칙 단언은 약하게 하지 않는다.

## 12. 확인한 것

| 확인 | 명령 | 결과 |
|---|---|---|
| 스크립트 문법·도움말 | `python -m py_compile ...`, `python unity_test.py --help`, `python parse_nunit.py --help` | 통과(종료 0), 2026-11-08 |
| 실패 1·통과 1·건너뜀 1 XML | `python parse_nunit.py sample_nunit.xml` | `FAILED: 1 passed, 1 failed, 1 skipped ...`, 종료 1 |
| 통과 XML | `python parse_nunit.py sample_nunit_pass.xml` | `PASSED: 1 passed, 0 failed, 1 skipped ...`, 종료 0 |
| 시험 0개 XML | `python parse_nunit.py sample_nunit_empty.xml` | `TOO FEW TESTS (0 < 1)`, 종료 3 |
| NUnit 아닌 XML / 없는 파일 | `python parse_nunit.py not_nunit.xml` / `missing.xml` | `NO VERDICT ...`, 종료 2 |
| 가짜 `unity` CLI(시험 실패, 종료 8)로 `unity_test.py` | 5.1 예 | 위 출력, 종료 1 |
| 실제 Unity 6.3 | | 미확인 |
