# core: 엔진과 AI 도구에 무관한 부분

`core/`에는 Unreal, Unity, Godot 어디서나, 그리고 어느 AI 도구(하네스)에서나
같은 것을 둔다: 작업 흐름, 역할, 스킬, 규칙, 안전장치 명세, 아트·소리 파이프라인. 엔진마다 다른 것은
`engines/<engine>/`, AI 도구마다 다른 것은 `harness/<name>/`에 있고, 셋은 **슬롯**으로 만난다
(`core/roles/README.md`, `engines/README.md` §3, `harness/README.md`).

이 폴더의 글에는 특정 AI 도구의 경로·명령·URL을 쓰지 않는다. 설치되는 글은 `{{HARNESS_*}}` 자리와
`{{skill:NAME}}`/`{{rule:NAME}}` 참조 토큰을 쓰고, 사람이 읽는 글은 키트 경로(예: `core/skills/game-dream/SKILL.md`)를 쓴다.

처음 읽는 순서(Lead): `workflow/lead-playbook.md` → `workflow/six-phases.md` → `roles/roles-and-models.md` →
`workflow/plans-and-checklists.md`. 설치 절차 자체는 루트 `BOOTSTRAP.md`.

## workflow/ (사람과 Lead가 읽는 해설, 한국어)

| 파일 | 내용 |
|---|---|
| `six-phases.md` | 6단계(기획 → 설계 → 검토 → 구현 → QA → 결과), 들어가고 나오는 문, 되돌림 경로, 엄격도 등급(`fix`/`lite`/`full`/`spike`)과 시험판, 정식 모델 게이트 |
| `lead-playbook.md` | Lead가 하는 일과 하지 않는 일: 위임, 나누기, 보고 처리, 병렬, 막힘, 압축 뒤, 판정 모델, 기억 |
| `briefs.md` | 브리프 틀, 끝 상태 쓰는 법, 나쁜 예/좋은 예, 역할별 예 |
| `design-records.md` | `DOCS/design/` 규칙: 초안/확정/미정, 면담 방법, 밸런스 숫자, 문서 모양 |
| `plans-and-checklists.md` | 계획 문서 ID와 구조, 확인표 열·종류·결과 값, 확인 도구 |
| `test-policy.md` | 시험 3단계, 엔진 내부 금지, 실패 판단, 허용 오차 |
| `playtest-bugs.md` | BUG 행, 회귀 시험, 태그, `bug_index.py` |
| `status-board.md` | `DOCS/STATUS.md` 작업판 형식(100줄 한도, 한 줄 카드, 고정 칸), 검사기, 정리(dream), 세션 시작 때 칸만 읽기 |
| `ui-workflow.md` | 화면(UI) 만들기: 조사, 결정 기록, 토큰 데이터 에셋, 화면 글자 규칙, 계획·확인표 패턴 |

## roles/ (에이전트 원본, 영어. 하네스 어댑터가 그 도구의 에이전트 파일로 렌더한다)

| 파일 | 내용 |
|---|---|
| `engine/*.md` | 엔진에 묶인 다섯 역할. 어댑터가 `engines/<e>/agent-blocks.md`의 블록을 끼워 `{{AGENT_PREFIX}}-explorer/worker/qa/reviewer`로 쓴다 |
| `heavy-worker.md`, `writer.md` | 엔진 무관 역할 |
| `blender-modeler.md` | 3D 파이프라인을 켤 때만. `{{ENGINE_EXPORT_RULES}}`를 `engines/<e>/blender-export.md`가 채운다 |
| `escalation.md` | 사용자 단계 역할(프로젝트마다가 아니라 한 번) |
| `README.md` | 슬롯 계약(엔진 작성자가 지킬 블록 형식, 슬롯마다 쓸 것), 렌더러 |
| `roles-and-models.md` | 역할 표(도구·모델·노력 등급), 모델 등급 표, Codex = 검토 전용 |

렌더러는 `tools/render.py`(`fill`, `values`, `get` 명령과 어댑터가 쓰는 함수). Python 3.11+, 표준 라이브러리만.

## skills/ (설치하면 그 도구의 스킬 폴더로, 영어)

| 스킬 | 쓰는 때 |
|---|---|
| `game-workflow` | 기능·마일스톤 시작이나 재개, 계획 쓰기, 브리프 쓰기 |
| `evidence-gate` (+ `checklist_check.py`) | 6단계 결과, QA 묶음 닫기 전 |
| `game-dream` | 커밋 때와 요청 때 `DOCS/STATUS.md`·설계 이력 정리 제안(읽기 전용) |
| `playtest-bug` | 사용자가 플레이 버그를 알렸을 때, BUG 행을 닫을 때 |
| `meshy-handoff` | 새 3D 부품·소품이 필요할 때(3D 파이프라인) |
| `blender-modeler-ref` | blender-modeler 전용 참고(도우미 사용법, 교훈, 2단계 순서, 조명, 현지화 UI) |

agent-audio 저장소에 들어 있는 자체 스킬은 등록하지 않는다. 소리는 Lead가 만들고 사용자가 들어 보고 고른다
(`core/audio/audio-pipeline.md`).

## rules/ (영어. 어댑터가 그 도구의 규칙 위치로 렌더한다)

| 파일 | 종류 | 대상 |
|---|---|---|
| `shared.md` | 공통 규칙: 모든 에이전트가 매 턴 받는다. `{{ENGINE_RULE_LINES}}`를 엔진 블록이 채운다 | 모든 에이전트 |
| `lead.md` | Lead 지침 본문: 역할, 사용자와 말하기, 세션 시작, 6단계, 에이전트 표, 위임, 병렬, 에디터 수명, 막힘, 판정, 기억 | Lead만 |
| `conditional/claims-without-evidence.md` | 판정 규칙(`kind: judged`): 증거 없는 "통과/완료" | 모두 |
| `conditional/design-gap-assumption.md` | 판정 규칙: 사용자가 말하지 않은 기획을 확정처럼 씀. `{{CURRENCY_UNITS}}` 채우기 | 모두 |
| `conditional/balance-numbers.md` | 판정 규칙: AI 계산으로 정한 밸런스 숫자. `{{CURRENCY_UNITS}}` 채우기 | 모두 |
| `conditional/lead-must-delegate.md` | 패턴 규칙(`kind: pattern`): Lead가 게임플레이 코드(`{{SOURCE_GLOB}}`)를 직접 고침 | Lead만 |
| `conditional/no-em-dash-in-game-text.md` | 패턴 규칙: 화면 글자 리터럴에 em dash(`{{TEXT_LITERAL_REGEX}}`, `{{GAME_TEXT_GLOBS}}`) | 도구 호출 |

조건부 규칙의 머리 블록(`kind`, `applies-to`, `match-on`, `trigger`, `match`, `files`, `question`)은 `harness/README.md` §4.3.
엔진 코드 규칙(예: `engines/unreal/rules/ue-cpp.md`)은 `engines/<engine>/rules/`에 있다(머리 블록: `description`, `globs`).

## guards/

| 파일 | 내용 |
|---|---|
| `destructive.spec.json` | 막을 파괴 명령(공유 작업 트리를 지키는 git·삭제 명령) 목록, 허용 예외, 메시지, 시험 사례. 어댑터의 안전장치가 이것을 구현한다 |
| `README.md` | 명세 형식과 구현이 지킬 것 |

## 다른 core 폴더

| 폴더 | 내용 |
|---|---|
| `art/` | 레퍼런스 그림 → Meshy 웹 → 디테일 인벤토리 → Blender 2단계 모델링 → 스타일 토큰 → 검사 → 내보내기 |
| `audio/` | agent-audio 설치, MCP, 생성, 청취, 가져오기 위임 |

## 고정 낱말 (번역하지 않는다)

도구와 규칙이 글자 그대로 찾으므로 `{{DOC_LANGUAGE}}`가 무엇이든 그대로 쓴다.

| 낱말 | 쓰는 곳 |
|---|---|
| `초안`, `확정`, `미정` | 기획 문서 상태 |
| `항목`, `확인 종류`, `결과`, `증거` | 확인표 머리줄 |
| `등급: fix\|lite\|full\|spike` | 계획 머리의 엄격도 줄(`상태:` 다음 줄) |
| `자동`, `MCP/입력`, `사람` | 확인 종류 |
| `통과`, `실패`, `미확인`, `사람 확인 필요` | 결과 |
| `BUG-YYYYMMDD-N`, `BUG:` | 버그 행 ID, 시험 태그 |
| `답을 기다리는 질문` 등 STATUS 칸 이름 | 작업판 |
