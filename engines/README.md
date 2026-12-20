# engines/: 엔진 어댑터 계약

이 폴더는 엔진마다 다른 부분만 모은다. `core/`는 엔진과 무관한 규칙·절차·에이전트이고, 엔진 이름이나
엔진 API가 들어가야 하는 자리는 모두 `{{PLACEHOLDER}}` 또는 `{{ENGINE_BLOCK_*}}` 슬롯으로 비워 둔다.
그 빈자리를 채우는 값과 글이 `engines/<engine>/`에 있다. 엔진 폴더는 지금 셋이다.

| 폴더 | 엔진 | 상태 |
|---|---|---|
| `unreal/` | Unreal Engine 5.x, C++ | 실제 프로젝트에서 쓰던 설정에서 뽑음. 기준 어댑터 |
| `unity/` | Unity 6.x (6000.x), C# | 조사 기반. 실제 설치로 확인 못 한 내용은 본문에 `미확인` + 출처 URL |
| `godot/` | Godot 4.x, GDScript 또는 C# | 조사 기반. 위와 같음 |

새 엔진을 추가하거나 기존 어댑터를 고칠 때 이 문서가 계약이다. 아래 목록의 파일과 블록을 **전부** 갖춰야
`BOOTSTRAP.md`가 그 엔진으로 끝까지 돈다. 빠진 항목이 있으면 그 엔진 폴더의 `adapter.md` 맨 위
「빈 항목」 표에 이유와 함께 적는다(조용히 빼지 않는다).

## 1. 이 계약이 있는 이유

- Lead(AI)는 새 프로젝트에서 `BOOTSTRAP.md`와 `engines/<engine>/`만 읽고 설치한다. 엔진 폴더마다 파일
  이름과 블록 이름이 다르면 부트스트랩이 엔진별로 갈라지고, 한 엔진에서 고친 절차가 다른 엔진에 전달되지 않는다.
- 하위 에이전트는 `AGENTS.md`를 받지 못한다(교훈 L1, `docs/lessons.md`). 엔진 규칙은 반드시
  에이전트 파일 본문(`agent-blocks.md`)과 `RULES.md`(`{{ENGINE_RULE_LINES}}`)로 들어가야 한다. 그래서 블록이
  계약의 중심이다.
- 같은 사실을 두 곳에 쓰면 한쪽이 낡는다(교훈 L12). 엔진 사실은 엔진 폴더 한 곳에만 쓰고, `core/`는 링크만 한다.

## 2. 필수 파일 목록

경로는 `engines/<engine>/` 기준이다. "이름 고정"은 파일 이름을 그대로 써야 한다는 뜻이다(부트스트랩과
`core/` 문서가 이 이름으로 링크한다). "이름 자유"는 `adapter.md`의 파일 표에 실제 이름을 적으면 된다.

| # | 파일 | 이름 | 반드시 담을 내용 | Unreal 예 |
|---|---|---|---|---|
| F1 | `adapter.md` | 고정 | (a) 한눈에 보기: 언어, 빌드, 시험, MCP, 수명 주기, 가져오기, 데이터, 현지화, 소리를 한 줄씩 + 상세 파일 링크. (b) **자리표시자 값 표**: 아래 §4의 엔진 자리표시자 전부와 §3의 한 줄 값 슬롯의 값 또는 채우는 방법. (c) §3에서 "줄 파일 = `adapter.md`"인 블록 전부(MCP, LSP, gitignore, LFS, 빌드 명령). (d) 버전 관리 설명: 병합 불가 파일, `task.isolation` 권장값과 이유(교훈 L11). (e) 설치 순서 체크리스트(부트스트랩 6~9단계에서 이 엔진이 할 일). (f) 빈 항목 표 | `unreal/adapter.md` |
| F2 | `agent-blocks.md` | 고정 | §3에서 "줄 파일 = `agent-blocks.md`"인 슬롯 7개(역할 5 + `ENGINE_LIFECYCLE_LINES` + `ENGINE_RULE_LINES`)를 정해진 형식으로. 영어 | `unreal/agent-blocks.md` |
| F3 | `build.md` | 고정 | 명령줄 빌드 명령 전체(예상 출력, 실패 처리), 열린 에디터와 빌드가 충돌하는 경우, "not built" 규약, Lead 재빌드 스크립트 사용법 | UBT, `Build.bat`, Live Coding |
| F4 | `editor-lifecycle.md` | 고정 | Lead만 하는 일(빌드, 시작, 종료, 재시작, MCP 재연결)과 이유, 하위 에이전트 금지 사항, 배경 CPU 제한 같은 수명 주기 함정, 시작 확인 방법 | `bThrottleCPUWhenNotForeground` |
| F5 | `mcp.md` | 고정 | 엔진 MCP 서버 설치·설정 파일(`.mcp.json` 내용 그대로), 호출 형태, 읽기 전용 호출 목록(explorer용), 플레이 시작·정지, 시나리오 실행, 연결 확인 명령과 예상 출력. 공식 MCP가 없으면 그 사실과 대안 | `unreal-mcp` |
| F6 | `testing.md` | 고정 | 자동 시험 프레임워크, 이름 규칙, 명령줄 실행과 결과 파일, 다인 플레이 시험, 지연 모의, 시나리오 + 평가기 패턴, 시험 3단계(`core/workflow/test-policy.md`)를 이 엔진에 적용하는 법, 엔진 내부에 기대는 시험의 이 엔진 예시 | Automation, PIE 4인 |
| F7 | `qa-quirks.md` | 고정 | QA가 실제로 밟은 엔진 함정 목록(증상, 원인, 우회). 아직 없으면 「기록 없음」과 기록 방법만 | 마커 yaw 270 |
| F8 | `import.md` | 고정 | 3D 모델(단위, 축, 충돌·소켓 이름, 접두사, 가져오기 옵션), 텍스처, 소리 가져오기, 헤드리스 에셋 스크립트 패턴 | FBX, `UCX_` |
| F9 | `lsp*.md` | 자유 (`lsp.md` 또는 `lsp-<server>.md`) | 언어 서버 설치, 하네스 LSP 설정에 들어갈 내용, 필요한 생성 파일, 비용, 알려진 거짓 오류 | `lsp-clangd.md` |
| F10 | `vfx-*.md` | 자유 | 이 엔진의 VFX 시스템 파이프라인(아트 문서 층에서 VFX가 들어갈 자리) | `vfx-niagara.md` |
| F11 | `rules/<lang>.md` | 자유 | 하네스 어댑터가 프로젝트의 설치된 규칙 폴더에 넣는 언어 규칙 파일. front matter의 `globs`는 `{{SOURCE_GLOB}}`. 관례 + 반복 빌드 실수 목록(교훈 L23). 실수 목록이 아직 없으면 빈 절과 기록 규칙 | `rules/ue-cpp.md` |
| F12 | `blender-export.md` | 고정 | `{{ENGINE_EXPORT_RULES}}` 블록(§3 형식). `core/roles/blender-modeler.md`에 들어감 | 1u=1cm, +X, Z up |
| F13 | `text-regex.md` | 고정 | `{{TEXT_LITERAL_REGEX}}` 값, 적용 `globs`, 맞는 예·안 맞는 예, 시험 방법 | `TEXT(`, `LOCTEXT(` |
| F14 | `localization.md` | 고정 | 게임 문자열을 번역 표로 모으는 방법, 설정 파일, 실행 명령, 에디터 상태 조건 | gather + PO |
| F15 | `data-driven.md` | 고정 | "아이템·가격·확률·조정값은 코드가 아닌 데이터" 규칙을 이 엔진의 데이터 컨테이너로 구현하는 법, 서버·클라이언트가 같은 데이터를 읽는 법 | DataTable, DataAsset |
| F16 | `audio.md` | 고정 | WAV를 엔진 소리 에셋으로 가져오기, 감쇠, 무작위·반복 방지 재생 패턴, 음량을 데이터로 두는 법. 후처리(`tools/audio/process_audio.py`)는 엔진 무관이라 링크만 | SoundWave, 2 AudioComponent |
| F17 | `tools/` | 자유 | 최소 두 개: (1) Lead 전용 "닫기 → 빌드 → 다시 열기 → 준비 확인" 스크립트, (2) 소리 가져오기 스크립트. 각 스크립트는 인자 또는 환경 변수로 일반화하고, 기계 경로는 자리표시자로만 | `rebuild_editor.ps1`, `import_audio.py` |

엔진에 그 개념이 아예 없으면(예: 언어 서버가 에디터 안에만 있음) 파일은 만들고 "없음, 대신 이렇게 한다"를
쓴다. 파일이 없으면 부트스트랩이 링크 오류로 멈춘다.

## 3. 슬롯 블록 형식

슬롯은 `core/` 원본 안의 자리이고, 엔진 폴더가 그 자리에 들어갈 글을 준다.

| 슬롯 | 들어가는 곳 | 줄 파일 | 언어 |
|---|---|---|---|
| `{{ENGINE_BLOCK_EXPLORER}}` | `core/roles/engine/explorer.md` 본문 | `agent-blocks.md` | 영어 |
| `{{ENGINE_BLOCK_WORKER}}` | `core/roles/engine/worker.md` 본문 | `agent-blocks.md` | 영어 |
| `{{ENGINE_BLOCK_HEAVY}}` | `core/roles/heavy-worker.md` 본문 | `agent-blocks.md` | 영어 |
| `{{ENGINE_BLOCK_QA}}` | `core/roles/engine/qa.md` 본문 | `agent-blocks.md` | 영어 |
| `{{ENGINE_BLOCK_REVIEWER}}` | `core/roles/engine/reviewer.md` 본문 | `agent-blocks.md` | 영어 |
| `{{ENGINE_LIFECYCLE_LINES}}` | `core/rules/lead.md`의 「Editor lifecycle (Lead only)」 절에 덧붙는 `- ` 줄 | `agent-blocks.md` | 영어 |
| `{{ENGINE_RULE_LINES}}` | `core/rules/shared.md` (모든 하위 에이전트가 매 턴 받는 규칙) | `agent-blocks.md` | 영어 |
| `{{ENGINE_EXPORT_RULES}}` | `core/roles/blender-modeler.md`의 엔진 내보내기 절 | `blender-export.md` | 영어 |
| `{{ENGINE_MCP_BLOCK}}` | 하네스 MCP 설정의 서버 목록 안(형식 `harness/README.md` §5.1). JSON 멤버, 멤버마다 끝에 쉼표. 엔진 MCP가 루트 `.mcp.json`에 있으면 빈 블록 | `adapter.md` | JSON |
| `{{ENGINE_ROOT_MCP_JSON}}` | 프로젝트 루트 `.mcp.json` 전체(엔진 MCP를 루트에 둘 때). 아니면 빈 블록 | `adapter.md` | JSON |
| `{{LSP_BLOCK}}` | 하네스 LSP 설정의 서버 목록 안(형식 `harness/README.md` §5.1). JSON 멤버, 쉼표로 구분, 마지막 쉼표 없음. 빈 블록 허용. 경로는 `{{LSP_EXE}}` | `adapter.md` | JSON |
| `{{ENGINE_GITIGNORE_BLOCK}}` | 프로젝트 `.gitignore`에 덧붙는 줄(엔진 빌드·캐시 폴더, 언어 서버 파일) | `adapter.md` | gitignore |
| `{{ENGINE_LFS_BLOCK}}` | `.gitattributes`에 덧붙는 줄(`{{SOURCE_ART_DIR}}` 아트 패턴 밖의 것). 빈 블록 허용 | `adapter.md` | gitattributes |
| `{{BUILD_COMMANDS_BLOCK}}` | `templates/project/CLAUDE.md.tmpl` 「Build commands」 절 본문(엔진 버전 줄, 프로젝트 파일, ```bash 울타리 안 명령) | `adapter.md` | 마크다운 |

한 줄 값 슬롯(블록이 아니라 `adapter.md` 값 표의 한 칸에 둔다): `{{ENGINE_CODE_RULE}}`(코드 관례 규칙 참조,
예 `` `{{rule:ue-cpp}}` ``, 참조 토큰은 `harness/README.md` §6), `{{DATA_ASSET_KINDS}}`(데이터 컨테이너 이름, 예 `DataTable/DataAsset`),
`{{TASK_ISOLATION_ENABLED}}`(`true`/`false` + 한 줄 이유). 이 세 이름과 위 JSON·gitignore·빌드 블록 이름은
`templates/project/`의 정의(루트 `PLACEHOLDERS.md` §2)를 따른다.

형식은 아래 표시 줄(marker) 형식 **하나**다(Lead 결정 2026-11-08). 위 표의 **모든 슬롯**에 적용된다:
`ENGINE_BLOCK_*` 다섯 개, `ENGINE_LIFECYCLE_LINES`, `ENGINE_RULE_LINES`, `ENGINE_EXPORT_RULES`, `adapter.md`의
JSON·gitignore·LFS·빌드 블록. 렌더러(`tools/render.py`와 부트스트랩)는 이 형식만 읽는다.

````markdown
## ENGINE_BLOCK_WORKER

(사람용 설명, 출처, `미확인` 표시. 렌더러가 버린다.)

<!-- ENGINE_BLOCK_WORKER:BEGIN -->
- Read `{{rule:ue-cpp}}` first; it is binding.
- ...
<!-- ENGINE_BLOCK_WORKER:END -->
````

규칙:

1. 표시 줄은 `<!-- <슬롯 이름>:BEGIN -->`과 `<!-- <슬롯 이름>:END -->`. 슬롯 이름은 중괄호를 뺀 것
   (`{{ENGINE_BLOCK_WORKER}}` → `ENGINE_BLOCK_WORKER`). 각 표시 줄은 줄 하나를 혼자 차지하고(앞뒤 공백 없음),
   파일 안에서 한 번만 나온다.
2. 두 표시 줄 **사이**의 줄이 슬롯 자리에 그대로 들어간다. 찾기 정규식:
   `(?ms)^<!-- NAME:BEGIN -->\n(.*?)\n?^<!-- NAME:END -->$`. 표시 줄 밖의 글은 사람용이다.
3. 사람이 읽기 좋게 `## <슬롯 이름>` 제목을 표시 줄 위에 둔다(렌더러는 제목을 보지 않는다).
4. 내용 안에는 코드 펜스(```` ``` ````)를 써도 된다(예: `BUILD_COMMANDS_BLOCK`의 ```` ```bash ````). 표시 줄이
   경계이므로 펜스와 충돌하지 않는다.
5. 빈 블록이 허용되는 슬롯(`ENGINE_MCP_BLOCK`, `ENGINE_ROOT_MCP_JSON`, `LSP_BLOCK`, `ENGINE_LFS_BLOCK`)은 두 표시
   줄을 바로 붙여 쓴다(사이에 줄 없음). 에이전트 블록 여섯 개와 `ENGINE_EXPORT_RULES`는 비울 수 없다. 해당 사항이
   없으면 한 줄 `- No engine-specific additions.`을 쓴다(빠뜨린 것과 구별하려고).
6. 블록 안에도 `{{PLACEHOLDER}}`를 쓸 수 있다. 부트스트랩 5단계에서 함께 채워진다. 그래서 블록 안의
   자리표시자는 전부 그 엔진 `adapter.md`의 값 표 또는 루트 `PLACEHOLDERS.md`에 있어야 한다.
7. 블록은 **엔진 부분만** 담는다. 역할의 일반 자세는 역할 원본(`core/roles/engine/*.md`)에 있으니 다시 쓰지 않는다
   (어느 슬롯에 무엇을 쓰는지는 역할 틀 README §3 체크리스트).
8. 에이전트 블록은 영어, `- ` 목록(이어지는 줄은 두 칸 들여쓰기), 제목(`#`) 없음. 확인표 결과 값(통과 / 실패 /
   미확인 / 사람 확인 필요)은 그대로 둔다. 실제 설치에서 확인 못 한 사실은 블록 안에 `(unverified)`를 붙인다.

`{{ENGINE_RULE_LINES}}`가 반드시 담아야 하는 것(`core/rules/shared.md`는 이 줄들을 갖지 않는다):

- 에디터 수명 주기 줄 전체: 누가 빌드·시작·종료·재연결하는지, 하위 에이전트 금지, "not built" 보고, QA만
  열린 에디터에서 플레이 시험 가능, 에디터·MCP가 없으면 blocked;
- 데이터 주도 줄의 엔진 컨테이너 이름(예: DataTable/DataAsset);
- 시험 줄의 "엔진 내부" 예시와 픽스처 한계 예시(예: NetGUID, `ULocalPlayer`);
- 플레이테스트 버그 태그 줄의 주석 형식(`{{COMMENT_PREFIX}} BUG: ...`)은 core가 `{{COMMENT_PREFIX}}`로 직접 쓴다. 블록에 넣지 않는다.

## 4. 각 엔진이 값을 줘야 하는 자리표시자

`adapter.md`의 「자리표시자 값」 표는 아래 이름을 **전부** 행으로 가진다. 값이 프로젝트마다 다르면 "채우는
방법"(질문, 명령, 기본값)을 적는다. 이름 정의(뜻, 예, 비밀 여부)는 루트 `PLACEHOLDERS.md`가 원본이다.

| 자리표시자 | 뜻 | 쓰는 곳 |
|---|---|---|
| `{{ENGINE}}` | 엔진 표시 이름 | 문서, 에이전트 description |
| `{{ENGINE_VERSION}}` | 엔진 버전 | 문서, 규칙 |
| `{{ENGINE_PROJECT_FILE}}` | 엔진 프로젝트 파일(저장소 루트 기준) | 빌드, 스크립트 |
| `{{AGENT_PREFIX}}` | 엔진 에이전트 이름 접두사(`ue`, `unity`, `godot`) | 에이전트 파일 이름, Lead 라우팅 표 |
| `{{SOURCE_GLOB}}` | 게임플레이 코드 glob | `lead-must-delegate`, 언어 규칙, em dash 규칙 |
| `{{SOURCE_EXT}}` | 코드 확장자 목록 | `tools/bug_index.py --ext` |
| `{{COMMENT_PREFIX}}` | 한 줄 주석 기호 | BUG 태그, `bug_index.py --comment` |
| `{{TEXT_LITERAL_REGEX}}` | 화면 글자에 em dash가 들어간 코드를 잡는 정규식 | `no-em-dash-in-game-text` 규칙 |
| `{{ENGINE_MCP_URL}}` | 엔진 MCP 주소 또는 명령 | `.mcp.json` |
| `{{LSP_EXE}}` | 언어 서버 실행 파일 절대 경로 | 하네스 LSP 설정 |
| `{{EDITOR_TARGET}}` | 에디터 빌드 대상 이름 (없으면 `해당 없음`) | 빌드 스크립트 |
| 엔진 실행 파일 루트 (`{{UE_ROOT}}` / `{{UNITY_EXE}}` / `{{GODOT_EXE}}`) | 기계 경로 | 빌드·시험 스크립트 |
| `{{ENGINE_TEST_FILTER}}` | 이 프로젝트 자동 시험만 고르는 이름 접두사·필터 | QA 블록, 시험 명령 |
| `{{PERF_TARGET}}` | 성능 목표 기기와 fps (프로젝트 값, 엔진 폴더는 측정 방법만) | 계획, QA |

엔진 전용 자리표시자를 새로 만들면(예: Unreal의 `{{UE_PROJECT_DIR}}`) 그 엔진의 `adapter.md` 값 표와
루트 `PLACEHOLDERS.md`에 같이 적는다(`PLACEHOLDERS.md` §6 검사가 빠진 정의를 찾는다).

## 5. 어댑터 품질 기준

- 모든 절차는 정확한 명령, 예상 출력, 실패 시 할 일을 가진다. 초보자나 처음 보는 AI가 묻지 않고 끝낼 수 있어야 한다.
- 모든 규칙은 이유를 가진다. 사고에서 나온 규칙이면 교훈 번호(`docs/lessons.md`의 L번호) 또는 출처
  `file:line`을 단다.
- 실제 설치에서 확인하지 않은 사실은 그 줄에 `미확인`과 출처 URL을 붙인다. 추측을 사실처럼 쓰지 않는다.
- 비밀, 계정 ID, 기계 전용 경로는 쓰지 않는다. 자리표시자로만 쓴다.
- 특정 게임 고유 내용은 [`examples/sample-project/README.md`](../examples/sample-project/README.md)로 보낸다. 엔진 폴더에는 "예:"로 짧게만 인용한다.
- 스크립트는 Python 3.11+ 또는 PowerShell 5.1+로, 인자·환경 변수로 일반화하고, 가짜 입력으로 한 번 돌려 본 결과를
  작성 보고에 남긴다.

## 6. 부트스트랩이 이 폴더를 쓰는 순서

1. `engines/<engine>/adapter.md`를 읽는다(부트스트랩 1단계).
2. 자리표시자 값 표를 사용자 답과 합쳐 값 목록을 만든다(2, 5단계).
3. 하네스 어댑터(`harness/<name>/install.py`)가 `agent-blocks.md`의 블록을 역할 원본·공통 규칙·Lead 지침에 붙이고,
   `blender-export.md` 블록을 `blender-modeler.md`에 붙이고, `rules/<lang>.md`를 그 도구의 규칙 위치에 쓴다(4단계).
4. `tools/*`를 프로젝트 스크립트 폴더로 복사한다(6단계).
5. `mcp.md`, `lsp*.md`대로 서버를 설정한다(7단계).
6. `build.md`대로 Lead가 한 번 빌드하고 `editor-lifecycle.md`대로 에디터를 열어 MCP 연결을 확인한다(9단계).
7. 남은 `{{`가 0개인지 grep한다(5단계).
