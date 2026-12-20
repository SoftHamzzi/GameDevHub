# 역할(role)과 엔진 블록 계약

이 폴더는 키트 에이전트의 **하네스 무관 원본**이다. 각 파일은 머리 블록(역할 id, 설명, 도구 등급, 모델 등급, 노력
등급)과 영어 본문으로 되어 있다. 머리 블록 형식과 등급이 각 하네스(AI 도구)에서 무엇이 되는지는
`harness/README.md` §2~3이 정한다. 하네스 어댑터(`harness/<name>/install.py`)가 이 파일들을 읽어 그 도구의 에이전트
파일로 쓴다.

| 파일 | 역할 |
|---|---|
| `engine/{explorer,worker,qa,reviewer}.md` | 엔진에 묶인 네 역할. 이름은 `{{AGENT_PREFIX}}-<역할>` |
| `heavy-worker.md`, `writer.md` | 공통 역할. 헤비 작업자는 선택한 엔진의 제약을 적용해 엔진과 일반 도구 작업을 모두 맡는다. |
| `blender-modeler.md` | 3D 아트를 켤 때만(`requires: art`) |
| `escalation.md` | 사용자 단계에 한 번 설치(`install-scope: user`) |
| `roles-and-models.md` | 역할 표와 모델 등급 설명(사람용) |

`engine/` 다섯 파일은 엔진마다 다른 부분을 `{{ENGINE_BLOCK_*}}` 자리(slot) 하나로 비워 두었고, 그 내용은 엔진 폴더의
`engines/<engine>/agent-blocks.md`가 채운다. `core/rules/shared.md`의 `{{ENGINE_RULE_LINES}}` 자리도 같은 파일이 채운다.
본문의 `{{HARNESS_*}}` 자리는 하네스 어댑터의 `blocks.md`가 채운다(`harness/README.md` §4).

왜 이렇게 나눴나: 원 프로젝트의 `ue-*` 에이전트 다섯 개는 본문의 70~80 %가 엔진과 무관한 규칙(읽기 전용,
보고 형식, 결과 기록, 검토 자세)이고 나머지가 Unreal 사실(빌드 스크립트, MCP 도구 이름, 경로)이었다.
몸통을 하나로 두면 규칙을 고칠 때 엔진 셋을 따로 고치지 않아도 되고, 엔진 사실은 엔진 문서 한 곳에만 있다
(교훈 L12 "한 사실은 한 곳에").

## 1. 자리 이름 (정확히 이 여섯 개)

| 자리 | 들어가는 파일 | 표식 이름 (`agent-blocks.md`) |
|---|---|---|
| `{{ENGINE_BLOCK_EXPLORER}}` | `engine/explorer.md` | `ENGINE_BLOCK_EXPLORER` |
| `{{ENGINE_BLOCK_WORKER}}` | `engine/worker.md` | `ENGINE_BLOCK_WORKER` |
| `{{ENGINE_BLOCK_HEAVY}}` | `heavy-worker.md` | `ENGINE_BLOCK_HEAVY` |
| `{{ENGINE_BLOCK_QA}}` | `engine/qa.md` | `ENGINE_BLOCK_QA` |
| `{{ENGINE_BLOCK_REVIEWER}}` | `engine/reviewer.md` | `ENGINE_BLOCK_REVIEWER` |
| `{{ENGINE_RULE_LINES}}` | `core/rules/shared.md` | `ENGINE_RULE_LINES` |

선택 자리 하나가 더 있다. `core/roles/blender-modeler.md`의 `{{ENGINE_EXPORT_RULES}}`는
`engines/<engine>/blender-export.md`의 `ENGINE_EXPORT_RULES` 표식 쌍이 채운다(형식은 아래와 같다).
3D 아트 파이프라인을 쓰지 않는 프로젝트는 `blender-modeler.md`를 설치하지 않으므로 이 자리도 필요 없다.

## 2. `agent-blocks.md` 형식 (엔진 작성자가 지킬 것)

````markdown
# <Engine> agent blocks

(설명, 출처, `미확인` 표시는 표식 밖에 자유롭게 쓴다. 렌더러는 표식 사이만 읽는다.)

## ENGINE_BLOCK_EXPLORER

<!-- ENGINE_BLOCK_EXPLORER:BEGIN -->
- Project layout: gameplay code `Source/<Game>/`, config `Config/`.
- You may inspect the open editor through `<mcp-name>` read-only calls ...
<!-- ENGINE_BLOCK_EXPLORER:END -->

## ENGINE_BLOCK_WORKER
...
````

규칙 (키트 전체에서 블록 형식은 이것 하나다. `engines/README.md` §3과 같다):

1. 내용은 `<!-- NAME:BEGIN -->` 줄과 `<!-- NAME:END -->` 줄 **사이의 줄 전부**다. `NAME`은 자리 이름에서
   중괄호를 뺀 것(`{{ENGINE_BLOCK_QA}}` → `ENGINE_BLOCK_QA`), 대소문자 그대로. 표식 줄은 앞뒤 공백만 허용하고
   그 줄에 다른 글을 쓰지 않는다. 한 파일에 같은 이름의 표식 쌍은 한 번.
2. 내용은 한 글자도 바꾸지 않고 들어간다(앞뒤 빈 줄만 잘라 낸다). 그래서 내용 안에 코드 펜스(```` ``` ````)가
   있어도 된다. 표식 밖 글(제목, 설명, 출처, `미확인` 표시)은 렌더러가 버린다. `## NAME` 제목은 사람이 찾기
   쉽게 하려는 것이며 렌더러는 보지 않는다.
3. 에이전트 블록 내용은 **영어**, 에이전트에게 하는 말(agent-facing), 줄마다 `- `로 시작하는 목록. 이어지는
   줄은 두 칸 들여쓴다. 제목(`#`)은 쓰지 않는다. 한 줄은 100자 안팎.
4. 내용은 틀 본문이 이미 말한 것을 되풀이하지 않는다(아래 3장의 "틀이 이미 말하는 것" 참고). 엔진 사실만 쓴다.
5. 내용 안에 다른 `{{PLACEHOLDER}}`를 써도 된다(예: `{{EDITOR_TARGET}}`, `{{SOURCE_GLOB}}`). 단, 루트
   `PLACEHOLDERS.md`에 있는 이름만 쓴다(새 이름이면 거기 먼저 더한다). 이 값들은 설치 5단계
   (자리표시자 채우기)에서 채워진다.
6. 여섯 블록은 **모두** 있어야 하고 비어 있으면 안 된다. 엔진에 해당 사항이 없으면 한 줄
   `- No engine-specific additions.`을 쓴다(빈 블록은 렌더러가 오류로 본다: 빠뜨린 것과 구별하려고).
   비어도 되는 블록(`engines/README.md` §3이 정한 JSON·LFS 블록)은 표식 사이를 비워 두면 빈 문자열이 된다.
7. Unity·Godot처럼 실제 설치에서 확인하지 않은 사실은 내용 **안**에도 `(unverified)`를 붙인다. 에이전트가
   그 사실을 맹신하지 않게 하려는 것이다. 한국어 문서용 `미확인` 표시와 출처 URL은 표식 밖에 둔다.

## 3. 섹션마다 무엇을 쓰나 (체크리스트)

### ENGINE_BLOCK_EXPLORER

틀이 이미 말하는 것: 읽기 전용, path:line 증거, 확인/추론 구분, 편집·빌드·플레이 세션 금지, 엔진 MCP의 바꾸는
호출 금지, 보고 형식.

엔진 블록이 쓸 것:
- 첫 줄: `Project essentials ({{GAME_TITLE}}, <engine> {{ENGINE_VERSION}}):`
- 프로젝트 폴더 지도(게임 코드, 씬/레벨, 설정, 데이터 에셋, 시험 코드가 어디 있나).
- 엔진 MCP로 허용되는 **읽기 전용** 호출의 예(액터·노드·게임오브젝트 찾기, 속성 읽기). MCP가 없으면
  "no engine MCP: read files only".
- 바이너리 에셋(`.uasset`, `.unity` 씬의 YAML, `.tscn`)을 읽는 방법과 한계.
- 참고용 외부 프로젝트가 있으면 그 경로는 `{{REFERENCE_PROJECT}}` 같은 자리표시자로.

### ENGINE_BLOCK_WORKER

틀이 이미 말하는 것: 범위 안 구현, 기존 패턴, `CLAUDE.md` 「Tests」와 엔진 규칙 먼저 읽기, 계획을 바꾸지 않음,
"not built" 보고, 보고 전 바뀐 줄 재검토. 기획 불변과 데이터 주도는 공통 규칙(`core/rules/shared.md`)이 모든 에이전트에게 말하므로 틀도 엔진
블록도 되풀이하지 않는다(같은 독자에게 두 번 쓰지 않는다).

엔진 블록이 쓸 것:
- 첫 줄: `Project essentials ({{GAME_TITLE}}, <engine> {{ENGINE_VERSION}}):`
- 반드시 읽을 엔진 규칙 파일. 설치되는 글에서는 `{{rule:ue-cpp}}`처럼 참조 토큰으로 쓴다(`harness/README.md` §6).
  하네스 어댑터가 그 도구의 참조 형식으로 바꾼다.
- 네트워크 모델과 그 엔진식 표현(예: Unreal 리슨 서버 + 복제, Unity Netcode for GameObjects, Godot
  MultiplayerAPI). 싱글 플레이면 생략.
- 데이터 컨테이너 이름(DataTable/DataAsset, ScriptableObject, Resource).
- 빌드가 왜 에이전트 몫이 아닌가(Live Coding이 CLI 빌드를 거부, 에디터가 스크립트를 다시 불러옴 등)와
  Lead의 빌드 명령 이름(`{{LEAD_BUILD_CMD}}`).
- 에이전트가 직접 돌려도 되는 것(예: 에디터와 무관한 헤드리스 단위 시험)이 있으면 그 명령.
- 시험 프레임워크와 시험 이름 규칙.

### ENGINE_BLOCK_HEAVY

틀이 이미 말하는 것: 실행 경로 추적, 결정적 확인, 증상 아닌 원인, 계획 숫자 변경이 필요하면 멈춤, "not built".

엔진 블록이 쓸 것: WORKER 블록의 항목 전부(같은 줄을 다시 써도 된다. 에이전트는 자기 파일만 받는다) +
- 원인 분석 증거가 어디 있나(엔진 로그 경로, QA 기록 폴더, 프로파일러 결과).
- 복제·물리 동기화·씬 로딩처럼 이 엔진에서 원인이 깊은 영역과 그 설정 위치.

### ENGINE_BLOCK_QA

틀이 이미 말하는 것: 검사 순서(자동 → 플레이 세션 → 컴퓨터 사용), 확인표 기록 방법, 사람 행, 기대값 출처, 고치지
않음, 원인 분류, 재시도 1회, 에디터 수명은 Lead만, BUG 행 닫기, 보고 형식, 바꾼 에디터 설정 되돌리기.

엔진 블록이 쓸 것:
- 첫 줄: `Tooling ({{GAME_TITLE}}, <engine> {{ENGINE_VERSION}}):`
- 자동 시험 실행 명령(명령줄/MCP)과 결과 로그 위치, 성공·실패를 읽는 줄.
- 플레이 세션 시작·정지 방법(MCP 도구 이름), 여러 플레이어 실행 방법, 지연(latency) 모의 방법.
- 에디터가 배경에서 느려지는 설정과 켜고 끄는 정확한 호출(Unreal "Use Less CPU when in Background" 예).
- 시나리오 실행기·평가기(evaluator)가 있으면 그 명령 모양(프로젝트 경로는 자리표시자).
- 엔진 QA 함정 목록(예: Unreal 마커 yaw 음수가 0으로 저장되니 남쪽은 270, 교훈 L25).

### ENGINE_BLOCK_REVIEWER

틀이 이미 말하는 것: 읽기 전용, FAIL 조건, 비차단 목록, 2라운드, 자세(놓친 것 찾기), 최종 점검 FAIL 조건,
bash는 읽기 전용 git과 `{{BUG_INDEX_CMD}} --check`만.

엔진 블록이 쓸 것:
- 첫 줄: `Engine context ({{GAME_TITLE}}, <engine> {{ENGINE_VERSION}}):`
- 읽을 엔진 규칙 파일과 "바뀐 줄을 그 파일의 빌드 함정 목록으로 확인하라".
- 네트워크 모델 한 줄(서버 권한 구멍을 무엇으로 판단하나).
- 엔진 내부에 의존하는 시험의 예(이 엔진에서 흔한 것).

### ENGINE_RULE_LINES

`core/rules/shared.md`의 엔진 무관 줄 바로 뒤에 들어간다. **모든 하위 에이전트가 매 요청 받는다**(교훈 L1), 그러니 짧게.
쓸 것(각각 `- ` 한 줄 또는 두 줄):
- `- Data containers: ...` (DataTable/DataAsset, ScriptableObject, Resource).
- `- Editor lifecycle (<engine>): the Lead builds with {{LEAD_BUILD_CMD}}, starts and closes the editor and
  reconnects <mcp-name> (`{{HARNESS_MCP_RECONNECT}}`). Subagents never do any of this; ...` 처럼 빌드 명령과 MCP 이름.
  MCP 재연결 명령은 하네스마다 다르니 `{{HARNESS_MCP_RECONNECT}}` 자리로 쓴다.
- `- Engine internals tests must not assert: ...` (Unreal: GC timing, NetGUID cache, actor names, tick
  order; fixture controllers have no ULocalPlayer).
- 이 엔진의 플레이 세션을 누가 돌리나(`{{AGENT_PREFIX}}-qa`만, Lead가 연 에디터에서만).

## 4. 렌더링

틀과 블록을 합치는 일은 하네스 어댑터가 한다: `python harness/<name>/install.py project ...`(명령과 출력은
`harness/README.md` §5). 어댑터는 `tools/render.py`의 함수(`read_blocks`, `substitute`, `strip_sections`,
`resolve_values`, `split_header`, `render_tokens`)를 가져다 쓴다. 블록 규칙(위 2장), 선택 절, 값 채우기는 모든
어댑터에서 같다.

`tools/render.py`를 직접 부르는 명령은 셋이다. Python 3.11+, 표준 라이브러리만.

- `fill --blocks <파일> [--blocks ...] --in <틀> --out <파일> [--force|--append]`: 틀 안의 `{{NAME}}` 가운데 블록 파일에
  `NAME` 표식 쌍이 있는 것만 바꾼다. 자리표시자가 줄에 혼자 있으면(앞 공백만) 그 줄 전체를 내용으로 바꾸고, 내용의
  모든 줄에 그 앞 공백을 붙인다(JSON 들여쓰기 유지). 빈 블록이면 그 줄을 지운다. 줄 가운데 있으면 그 자리에 내용을
  넣는다. 블록이 없는 이름은 남겨 두고 마지막에 출력한다. `--append`는 기존 파일 끝에 빈 줄 하나 뒤 덧붙인다
  (`.gitignore`, `.gitattributes`).
- `values --values .hub/values.json [--off art,audio,lfs,multi-account] <경로...>`: 경로(파일 또는 폴더)의 글
  파일마다 그 자리에서 `--off` 선택 절을 지우고 남은 표시 줄을 지운 뒤, `{{NAME}}`을 값으로 바꾼다. 값 안의
  `{{NAME}}`도 풀린다(순환이면 오류). `__pycache__`, UTF-8이 아닌 파일, 값 파일 자신은 건너뛴다. 기대 마지막 줄:
  `values OK: N file(s) checked, no placeholder left`(종료 코드 0). 남으면 `UNFILLED placeholders ...`와 종료 코드 1.
- `get --values .hub/values.json NAME`: 값 하나를 (안의 `{{NAME}}`까지 풀어) 출력한다. 부트스트랩 실행 블록이
  경로와 명령을 이것으로 읽는다.

실패 메시지:
- `missing block ENGINE_BLOCK_QA` / `empty block ...` / `unclosed block ...` → 엔진(또는 하네스) 폴더의 블록 파일이
  계약을 어겼다. 그 블록 파일을 고친다(틀을 고치지 않는다).
- `refusing to overwrite` → 기존 파일과 비교해 보고, 바꿔도 되면 `--force`.
