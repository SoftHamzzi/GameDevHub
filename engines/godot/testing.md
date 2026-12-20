# Godot 시험

시험 정책 원본은 `core/workflow/test-policy.md`(3단계: 규칙은 엄격히, 네트워크·표현은 정상 경로만, 느낌은 숫자 단언 없음,
교훈 L26·L27). 이 문서는 그 정책을 Godot에서 어떻게 돌리는지다.

## 1. 프레임워크 선택: gdUnit4 (기본)

| | gdUnit4 (기본) | GUT (대안) |
|---|---|---|
| 저장소 | https://github.com/godot-gdunit-labs/gdUnit4 | https://github.com/bitwes/Gut |
| 종료 코드 | 0 성공, 100 실패, 101 경고, 104/105 기타(미확인 의미는 아래) | 0 성공, 1 실패 |
| JUnit XML | 항상 `<report-dir>/report_<N>/results.xml` | `-gjunit_xml_file=<path>`를 줄 때만 |
| C# | gdUnit4Net으로 같은 틀 | GDScript만 |
| 씬 실행기·입력 흉내 | 있음(`scene_runner`) | 있음(`InputSender`) |
| 함정 | "시험 없음"도 0으로 끝난다 | 클래스 가져오기 실패 시 `quit(0)`, 보류(pending) 시험은 실패가 아니다 |

gdUnit4를 기본으로 한 이유: 실패와 정상 종료가 종료 코드로 구분되고, 결과 파일 위치가 고정이라 `run_tests.py`가
판정하기 쉽고, C# 프로젝트에서도 같은 도구를 쓴다. 두 프레임워크 모두 "시험 0개"나 "결과 없음"을 성공처럼 끝낼 수 있어서
`run_tests.py`는 **종료 코드가 아니라 JUnit XML의 `<testcase>` 수**로 판정하고 0개면 INVALID로 본다.

출처(미확인, 실제 설치로 돌려 보지 않음): https://godot-gdunit-labs.github.io/gdUnit4/latest/advanced_testing/cmd/,
gdUnit4 저장소 `addons/gdUnit4/src/core/runners/GdUnitTestCIRunner.gd`, `src/reporters/xml/JUnitXmlReportWriter.gd`;
https://gut.readthedocs.io/en/latest/Command-Line.html, GUT 저장소 `addons/gut/junit_xml_export.gd`, `gut_cmdln.gd`.

### 설치 (Lead, 부트스트랩 6단계)

1. 엔진 판에 맞는 gdUnit4 판을 고른다. gdUnit4 README의 호환 표를 본다. 조사 당시 Godot 4.7/4.7.1에는 v7.0.0
   (master), 4.7.2는 표에 아직 없었다(미확인). 판이 안 맞으면 에디터가 열릴 때 애드온 스크립트 오류가 난다.
2. 그 판의 릴리스 zip을 받아 `addons/gdUnit4/` 폴더만 `{{GODOT_PROJECT_DIR}}/addons/gdUnit4/`로 복사한다
   (zip 안의 다른 폴더는 복사하지 않는다). 확인: `{{GODOT_PROJECT_DIR}}/addons/gdUnit4/bin/GdUnitCmdTool.gd`가 있다.
3. 플러그인을 켠다: 에디터 Project > Project Settings > Plugins에서 gdUnit4 Enable, 또는 `project.godot`에
   ```ini
   [editor_plugins]
   enabled=PackedStringArray("res://addons/gdUnit4/plugin.cfg")
   ```
   (명령줄 실행만 쓸 때도 켜 두는 것이 안전하다. 미확인: 꺼져 있어도 CLI가 도는지.)
4. `{{LEAD_BUILD_CMD}}` 한 번(애드온의 `class_name`이 전역 클래스 캐시에 들어가야 한다).
5. 첫 시험(§3)을 만들어 돌린다. `RESULT=PASS tests=1`이 나오면 설치 끝.

애드온은 커밋한다(모든 기계가 같은 판을 쓰게). gdUnit4 자체 시험(`addons/gdUnit4/test/`)은 `run_tests.py`가 기본으로
`res://test`만 돌려서 섞이지 않는다.

GUT를 쓰려면: 같은 방식으로 `addons/gut/`를 복사(Godot 4.7용은 GUT 9.7.x, 브랜치 `godot_4_7`, 미확인)하고
`run_tests.py run --framework gut`.

## 2. 이름 규칙과 위치

- 시험 뿌리: `{{ENGINE_TEST_FILTER}}` = `res://test` (= `{{GODOT_PROJECT_DIR}}/test/`). 이 게임의 시험만 여기 둔다.
  애드온 시험은 `addons/` 아래라 섞이지 않는다.
- 파일: `res://test/<area>/<subject>_test.gd`. `<area>`는 `rules`(경제·지갑·저장·카드·상태 전이), `net`, `presentation`.
  QA는 `--add res://test/rules`처럼 구역 하나씩 돌린다.
- 내용: `extends GdUnitTestSuite`, 함수 이름 `test_<기대 결과>`(예 `test_fee_is_ten_percent_of_price`). 시험 스위트에
  `class_name`을 달지 않는다(달면 새로 고침이 필요해지고, 시험 이름이 전역 클래스로 퍼진다).
- 플레이테스트 버그 회귀 시험은 함수 위에 `# BUG: BUG-YYYYMMDD-N | 증상 | 원인 | 날짜`(`{{COMMENT_PREFIX}}` = `#`).
  `bug_index.py`는 `--src {{GODOT_PROJECT_DIR}} --ext .gd --comment "#"`로 찾는다.

## 3. 첫 시험과 명령줄 실행

`{{GODOT_PROJECT_DIR}}/test/rules/sanity_test.gd`:

```gdscript
extends GdUnitTestSuite

func test_two_plus_two_is_four() -> void:
	assert_int(2 + 2).is_equal(4)
```

실행:

```bash
python "{{TOOLS_DIR}}/godot/run_tests.py" run --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --add res://test/rules
```

`run_tests.py`가 실제로 부르는 명령(gdUnit4의 `runtest.cmd`와 같은 꼴, 그 스크립트를 쓰지 않는 이유는 아래):

```
"{{GODOT_EXE}}" --headless --path <project> -s -d --remote-debug tcp://127.0.0.1:0 res://addons/gdUnit4/bin/GdUnitCmdTool.gd -a res://test/rules -c -rd <report-dir> -rc 1
```

- `runtest.cmd`/`runtest.sh`를 직접 쓰지 않는 이유: 환경 변수 `GODOT_BIN`과 현재 폴더에 기대고, 끝에 로그 복사용으로
  Godot을 한 번 더 띄우며, 결과 판정을 하지 않는다. 래퍼는 같은 인자를 주고 판정까지 한다.
- `-rd`는 보고서 폴더. 기본 `./.qa/godot-tests/<시각>`(저장소 루트 기준, `res://` 밖이라 Godot이 가져오지 않는다).
- 제한 시간 기본 900초(`--timeout`). 넘으면 프로세스를 죽이고 INVALID.

예상 출력(성공):

```
RUN ...
GODOT_EXIT=0 (success)
LOG=.qa/godot-tests/20261109-101500/godot_stdout.log
RESULT=PASS tests=1 failures=0 errors=0 skipped=0 report=.qa/godot-tests/20261109-101500/report_1/results.xml
```

실패 예(가짜 Godot과 표본 XML로 실제 돌린 출력, 2026-11-09):

```
GODOT_EXIT=100 (test failures or errors)
RESULT=FAIL tests=4 failures=1 errors=1 skipped=1 report=.../report_1/results.xml
FAILED WalletTest::test_balance_never_negative | FAILED: res://test/rules/wallet_test.gd:42 | Expecting: '0' but was '-5'
FAILED WalletTest::test_save_roundtrip | ERROR: res://test/rules/wallet_test.gd:60 | Test aborted
```

판정 규칙(`run_tests.py`):

| 조건 | RESULT | 종료 코드 |
|---|---|---|
| XML이 없음, 형식이 깨짐, `<testcase>` 0개, 제한 시간 초과 | INVALID | 2 |
| `<failure>` 또는 `<error>`가 하나라도 | FAIL | 1 |
| 모두 통과 + Godot 종료 코드 0 | PASS | 0 |
| 모두 통과 + 종료 코드 101(gdUnit4 경고) | PASS + `WARNING` 줄 | 0 |
| 모두 통과 + 그 밖의 0 아닌 종료 코드(충돌 등) | INVALID | 2 |

- 확인표 기록: PASS → 통과, FAIL → 실패, INVALID → 미확인(이유와 로그 경로). `skipped`가 있으면 증거에 이름을 적고,
  규칙 시험이 건너뛰어졌으면 그 행은 미확인.
- 저장된 보고서를 다시 판정: `python "{{TOOLS_DIR}}/godot/run_tests.py" parse <results.xml>`(GUT XML도 읽는다).
- 프레임워크에 그대로 넘길 인자는 `--` 뒤에: `run_tests.py run ... -- --info`.

Windows 콘솔 색: gdUnit4 출력의 ANSI 색 코드가 로그에 섞인다. 판정은 XML로 하므로 무시해도 된다.

## 4. 3단계를 Godot에 적용하기

| 단계 | 대상 | Godot에서 쓰는 것 | 예 |
|---|---|---|---|
| 1 규칙(엄격) | 수수료, 지갑, 저장, 카드 사용, 상태 전이 | 순수 로직 클래스(`RefCounted` 상속, 노드·씬 없음) + gdUnit4. 숫자는 `data/`의 `.tres`를 읽어서 기대값을 계산하지 말고 계획 문서의 값을 쓴다(교훈 L28) | `assert_int(Wallet.fee_for(100, rules)).is_equal(10)` |
| 2 네트워크·표현(정상 경로만) | RPC가 서버에서 검증되고 결과가 클라이언트에 보임 | 한 프로세스 안 두 `SceneMultiplayer` 시험(아래), 또는 `run_instances.py` 시나리오 | 클라이언트 구매 요청 → 서버 지갑 감소 → 클라이언트 표시 |
| 3 느낌 | 손맛, 동기화 체감, 재미 | 숫자 단언 없음. 확인표에 "사람 확인 필요" | |

규칙을 노드 밖 클래스로 빼는 이유: 노드가 필요한 시험은 씬 트리·프레임에 기대서 느리고 흔들린다. 규칙 클래스는
`Wallet.new()`만으로 시험된다.

한 프로세스에서 서버·클라이언트를 같이 시험하는 꼴(미확인: 실제 Godot에서 돌려 보지 않음. 근거:
https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html 의 `SceneTree.set_multiplayer`
경로별 MultiplayerAPI):

```gdscript
extends GdUnitTestSuite

func test_client_purchase_is_validated_by_server() -> void:
	var server_root := Node.new(); server_root.name = "Server"
	var client_root := Node.new(); client_root.name = "Client"
	add_child(server_root); add_child(client_root)
	var server_api := SceneMultiplayer.new()
	var client_api := SceneMultiplayer.new()
	get_tree().set_multiplayer(server_api, server_root.get_path())
	get_tree().set_multiplayer(client_api, client_root.get_path())
	var server_peer := ENetMultiplayerPeer.new()
	assert_int(server_peer.create_server(0)).is_equal(OK)  # 0 = any free port (unverified)
	# ... create client peer on the chosen port, add the game nodes under both roots
	# with the same relative paths, call the request RPC, then await the state change.
```

경로가 서로 달라 RPC 노드 경로가 안 맞는 문제가 있으면 이 방식 대신 `run_instances.py` 시나리오로 한다.

## 5. 여러 플레이어: `run_instances.py` (QA)

에디터의 Debug > Customize Run Instances(여러 인스턴스, 인스턴스별 인자)를 명령줄로 옮긴 것이다(출처:
https://docs.godotengine.org/en/stable/tutorials/scripting/debug/overview_of_debugging_tools.html, 미확인).

```bash
python "{{TOOLS_DIR}}/godot/run_instances.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" \
  --count {{PLAYER_COUNT}} --duration 120 --scenario BuyAndCarry --headless-server
```

- 인스턴스 0 = 서버(`--headless-server`면 창 없음), 1..N−1 = 클라이언트. 클라이언트 창은 `--size`(기본 640x360) 크기로
  2열 바둑판(`--position`).
- 각 인스턴스에 `--log-file <log-dir>/instance<i>_<role>.log`와, `--` 뒤 사용자 인자
  `--instance=<i> --role=server|client --count=N --record-dir=<log-dir> [--scenario=<Name>]`를 준다. 게임 쪽은
  `OS.get_cmdline_user_args()`로 읽는다. 이 인자를 읽는 시작 코드(autoload)는 게임이 가진다(§7).
- 서버가 포트를 열 시간을 주려고 서버 시작 뒤 2초 기다린다.
- `--duration`초가 지나면 살아 있는 **자기 자식 프로세스만** 끝낸다.
- 판정: 인스턴스마다 종료 코드와 로그의 `SCRIPT ERROR:`/`ERROR:`/`USER ERROR:` 줄 수. 시나리오가 끝나면 스스로
  `get_tree().quit(0)`(실패면 `quit(1)`)하는 것이 기본. 계속 도는 게임이면 `--expect-running`(시간이 다 됐을 때 살아
  있으면 성공으로 본다).

예상 출력(가짜 Godot으로 실제 돌린 것, 인스턴스 2가 스크립트 오류를 낸 경우):

```
STARTED instance=0 role=server pid=7664 log=.../instance0_server.log
...
INSTANCE 0 exit=0 error_lines=0 OK log=...
INSTANCE 2 exit=0 error_lines=1 FAIL log=.../instance2_client.log
LOG_DIR=...
RESULT=FAIL
```

종료 코드: 0 PASS, 1 FAIL, 2 설정 오류.

## 6. 화면 캡처

`--headless`는 그림을 그리지 않는다. 화면이 필요한 확인은 창 모드에서:

- 시나리오가 정한 순간에 `get_viewport().get_texture().get_image().save_png("<record-dir>/<name>.png")`.
- 프레임 연속: 실행 인자에 `--write-movie <dir>/frame.png --fixed-fps 60 --quit-after <프레임 수>`(PNG 연번 파일,
  출처 CLI 문서 `--write-movie`, 미확인 파일 이름 규칙).
- 연번 PNG를 움직이는 그림으로: `python "{{TOOLS_DIR}}/frames_to_gif.py" <dir> <out>.gif --pattern "frame%08d.png" --fps 10 --width 640`
  (공통 도구, ffmpeg 필요). 사용자가 움직임을 봐야 하는 행의 증거로 GIF 경로를 증거 칸에 적는다. **미확인**: Godot에서 이 도구를 돌려 보지 않았다(`--write-movie`의 실제 파일 이름은 위 미확인 규칙에 따라 `--pattern`을 맞춘다). 보기 좋음·움직임 자연스러움은 `사람 확인 필요`.

## 7. 시나리오 + 평가기 패턴

Unreal에서 쓰던 "시나리오 실행 → 기록 파일 → 평가기" 패턴(예: [`examples/sample-project/README.md`](../../examples/sample-project/README.md))을 Godot에서:

1. **시나리오 autoload**: `res://src/qa/scenario_runner.gd`를 autoload로 등록. `OS.get_cmdline_user_args()`에
   `--scenario=`가 없으면 아무것도 안 한다(일반 플레이에 영향 없음). 있으면 그 시나리오 단계(입력 흉내, 대기, 상태 읽기)를
   돌리고 `<record-dir>/<scenario>_<instance>.jsonl`에 한 줄 JSON으로 관찰값을 적은 뒤 `quit(0)`.
2. **기대값은 계획 문서에서**: 평가기(`{{TOOLS_DIR}}/` 아래 Python, 표준 라이브러리)가 기록을 읽어 계획 확인표의 기대값과
   비교한다. 기대값을 관찰값에서 만들지 않는다(교훈 L28).
3. **QA 기록**: 확인표 증거 칸에 `run_instances.py`의 `LOG_DIR`, 기록 파일, 평가기 출력 줄.

## 8. 지연(latency) 모의

Godot에는 내장 지연 모의가 없다(조사 기준, 미확인). 계획이 지연 시험을 요구할 때만:

- Windows: clumsy(https://jagt.github.io/clumsy/), 필터 `udp and (udp.DstPort == <port> or udp.SrcPort == <port>)`, Lag
  `<ms>`. 관리자 권한 필요(사용자에게 부탁). 미확인.
- Linux: `sudo tc qdisc add dev lo root netem delay <ms>ms`, 끝나면 `sudo tc qdisc del dev lo root`. 미확인.
- 한쪽 지연 값이 아니라 측정한 왕복 시간을 기록한다. 시나리오가 `multiplayer` 핑 RPC로 재서 기록에 남긴다.
- 끝나면(실패·중단 포함) 반드시 해제하고, 해제 실패를 보고한다.

## 9. 엔진 내부에 기대는 시험 (Godot 예)

검토자가 잡는다(교훈 L26). 고친다(규칙 단언을 약하게 하지 않는다).

| 나쁜 시험 | 왜 | 대신 |
|---|---|---|
| `assert_str(node.name).is_equal("@CharacterBody3D@12")` | 엔진이 만든 이름은 판·순서마다 다름 | 게임이 정한 이름이나 그룹, 노출 상태를 단언 |
| 자식 순서(`get_child(2)`)로 찾기 | 추가 순서에 따라 바뀜 | `get_node("명시 경로")`, 그룹 |
| `_process` 호출 수, 프레임 수 단언 | 기계 속도에 따라 다름 | 게임 시간(초)이나 상태 변화를 기다리는 `await` + 제한 시간 |
| `queue_free()` 직후 `is_instance_valid` false 단언 | 해제는 프레임 끝 | 한 프레임 기다린 뒤 단언, 또는 게임 쪽 신호 |
| 신호 연결 순서에 기대기 | 보장 안 됨 | 결과 상태 단언 |
| 헤드리스에서 입력 장치·GPU·창 크기 필요 | 더미 드라이버 | 고정 장치 한계 시험: 입력은 `Input.parse_input_event`로 흉내, 화면은 창 모드 QA로 |
