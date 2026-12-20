# Unity MCP

## 1. 결론: 기본은 엔진 MCP 없음

Unity 프로젝트의 하네스 MCP 설정에는 기본으로 Unity 항목을 넣지 않는다(`adapter.md`의 `ENGINE_MCP_BLOCK`은 빈 블록).
에디터 조종은 Lead와 QA가 bash에서 **Unity CLI**(`unity status`, `unity command ...`)로 한다. 이유:

1. **Unity 공식 권고.** Unity CLI 문서는 "셸 명령을 돌릴 수 있으면 MCP 대신 CLI를 써라. CLI가 서버 도구보다 많은 것을
   보여 준다. MCP는 셸이 없는 클라이언트용"이라고 쓴다(출처:
   https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/integration-advanced.md 「MCP」 절,
   2026-11-08 읽음). 이 키트의 Lead와 QA에게는 셸이 있다.
2. **MCP 도구는 모든 에이전트에게 열린다.** 에이전트 파일의 도구 목록으로 MCP 도구를 막지 못하는 하네스가 있다(하네스
   README 「알려진 차이」). Unity의 MCP 서버는 열린 에디터의 명령 전체(씬 수정, `script eval`, 시험 실행)를 도구로
   내보내므로, 켜면 worker도 에디터를 바꿀 수 있게 된다. CLI는 규칙으로 "누가 어떤 `unity` 명령을 쓰나"를 나눌 수 있다.
3. **종료 코드.** CLI는 종료 코드(0, 6, 7, 8, 12, 17, 18 ...)와 JSON을 주므로 스크립트(`tools/*.py`)가 판정할 수 있다.
4. **옛 MCP는 폐기됐다.** `com.unity.ai.assistant` 패키지의 MCP 서버는 deprecated다(같은 출처). 새 프로젝트에 넣지 않는다.

교훈 L16("MCP 서버를 빼기 전에 문서로 쓰임새를 확인한다")에 따라 확인한 쓰임새: Unreal에서 MCP가 하던 일(액터 찾기,
속성 읽기, PIE 시작·정지, 시나리오 실행)은 Unity에서 모두 `unity command`로 된다(2절 표). 그래서 빼도 잃는 기능이 없다.
잃는 것은 하나다: bash가 없는 `{{AGENT_PREFIX}}-explorer`는 살아 있는 에디터 상태를 못 본다. 파일(YAML 씬·프리팹)은 읽는다.

## 2. MCP 대신 쓰는 CLI 호출 (Unreal MCP 대응표)

모두 `--project-path "{{UNITY_PROJECT_PATH}}"`를 붙인다(아래에서는 `--project-path P`). 에디터 쪽 인자는 `--` 뒤에
둔다(CLI 자신의 `--timeout`이 같은 이름 인자를 먹지 않게). 정확한 명령 목록과 인자는 프로젝트마다 `unity command --detail full
--format json`이 원본이다. 표의 이름은 위 출처의 예에서 가져왔다(미확인).

| 목적 | 명령 | 누가 |
|---|---|---|
| 연결 확인 | `unity status --project-path P --format json` → `data.items[].state == "ready"` | 누구나(bash 있는 에이전트) |
| 명령 목록 | `unity command --project-path P` / `unity command --detail full --format json --project-path P` | Lead, QA |
| 에디터 상태(Play 여부) | `unity command editor status --project-path P` | QA, Lead |
| 콘솔 오류 | `unity command console get --project-path P -- --tail 50 --level error` | worker(읽기), QA |
| 값 읽기·상태 확인 | `unity command script eval "return GameObject.FindObjectsByType<Shop>(FindObjectsSortMode.None).Length;" --project-path P` | QA |
| Play 시작·정지 | `unity command editor.playmode start` / `... stop` (+ 앞뒤 `set_auto_tick`, `set_run_in_background`) | QA |
| 시험 실행(열린 에디터) | `unity command test run --detach --project-path P` + `unity job wait <id> --timeout 1800` | QA |
| 화면 캡처 | `unity command capture game_view --project-path P -- --source camera --output-path Logs/QA/x.png` | QA |
| 대화상자 | `unity command editor dialog --project-path P` | QA(보고), Lead(답) |
| 저장 | `unity command editor save_all --project-path P` | Lead |

## 3. 선택: `unity mcp`를 켜는 경우

이럴 때만 켠다: explorer가 살아 있는 에디터를 꼭 봐야 하는 작업이 많을 때. 켜면 1절 2번 위험이 생기므로 **읽기 도구만**
내보내는 필터를 쓴다.

하네스 MCP 설정의 서버 목록 안에 넣는다(멤버 끝 쉼표 포함, `harness/README.md` §5.1). `{{ENGINE_MCP_URL}}`도 이 명령으로 채운다.

```json
    "unity": {
      "type": "stdio",
      "command": "{{UNITY_CLI}}",
      "args": ["mcp", "--project-path", "{{UNITY_PROJECT_PATH}}",
               "--tools", "editor_status,console_get,asset_find,asset_read_text,unity-cli-status"]
    },
```

- `--tools`는 이름 목록과 `*` 무늬를 받는다. 도구 이름은 명령 이름의 공백·점을 `_`로 바꾼 것이다(`script.eval` →
  `script_eval`). 위 다섯 이름 중 `unity-cli-status` 외에는 출처 문서의 예에서 고른 것이라 미확인이다. 켠 뒤
  MCP 목록에서 실제 도구 목록을 보고 **읽기 도구만** 남도록 고친다. 쓰기 도구(`*create*`, `*delete*`, `*write*`, `script_eval`,
  `test_run`, `editor_playmode_*`)는 넣지 않는다.
- 연결 확인: MCP 다시 붙이기 후 MCP 목록에 `unity`가 연결됨으로 나오고, `editor_status` 호출이 JSON을 돌려준다.
  에디터가 안 열려 있으면 서버는 뜨지만 `unity-cli-status` 하나만 보인다(에디터가 뜨면 목록이 바뀐다고 출처가 말한다).
- 에디터를 다시 열면 MCP 다시 붙이기는 Lead가 한다(교훈 L21).
- `unity mcp configure`는 쓰지 않는다. 그 명령이 아는 클라이언트 목록에 모든 하네스가 있지는 않다. 위 줄을 직접 넣는다.

## 4. 대안: CoplayDev `unity-mcp` (커뮤니티, MIT)

Unity 6.0 미만(= Pipeline 패키지를 못 쓰는) 프로젝트이거나 공식 CLI를 못 쓰는 경우의 대안이다. 기본으로 쓰지 않는다:
공식 도구가 있고, 이 서버도 모든 에이전트에게 쓰기 도구를 연다.

- 저장소: https://github.com/CoplayDev/unity-mcp (MIT). Unity 패키지(Package Manager에서 git URL, 태그 고정
  `#v10.3.0` 같은 형식)와 Python 서버(`uvx --from mcpforunityserver mcp-for-unity --transport stdio`)로 이뤄진다.
- HTTP 방식은 에디터 창에서 서버를 켠 뒤 `http://localhost:8080/mcp`.
- 텔레메트리가 기본으로 켜져 있다. 서버 환경 변수 `DISABLE_TELEMETRY=1`.
- 하네스 MCP 설정 줄(stdio):

```json
    "unity-coplay": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "mcpforunityserver", "mcp-for-unity", "--transport", "stdio"],
      "env": { "DISABLE_TELEMETRY": "1" }
    },
```

전부 미확인(README만 읽음, 2026-11-08, 출처 위 저장소 README). 쓰기로 하면 첫 설치에서 도구 목록과 연결을 확인하고 이 절을 고친다.

## 5. 시나리오와 평가기

Unreal 쪽에는 "시나리오 실행 + 평가기" 패턴이 있었다(키트 `core/workflow/test-policy.md`). Unity에서 같은 일을 하는 방법은
[testing.md](testing.md) 7절이다: PlayMode 시험이 시나리오를 돌리고, 기대값은 계획에서 온 ScriptableObject나 JSON에서 읽는다.
MCP가 없어도 된다.
