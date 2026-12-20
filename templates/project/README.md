# templates/project: 새 게임 프로젝트 뼈대

새 프로젝트 저장소 루트에 복사해 채우는 하네스 공통 파일 묶음이다. `BOOTSTRAP.md` 4단계(하네스 어댑터와 복사)와
5단계(자리표시자 채우기)가 이 문서를 따른다. 이 `README.md` 자체는 복사하지 않는다.

모든 자리표시자의 뜻·예·채우는 단계·비밀 여부는 루트 `PLACEHOLDERS.md`에 있다. 엔진마다 다른 값은
`engines/<engine>/adapter.md`에서 가져온다.

## 1. 파일 지도

| 키트 파일 | 프로젝트에 놓는 곳 | 무엇 | 원본과 바꾼 점 |
|---|---|---|---|
| `CLAUDE.md.tmpl` | `CLAUDE.md` | 작업 원칙(하네스 기본값에 더한 것만), 프로젝트 규칙 7개, 시험 3단계, 플레이 버그, 세션 시작(칸만 읽기), 빌드 명령. Lead가 읽는다(omp는 `.omp/AGENTS.md`의 `@../CLAUDE.md`, Claude Code는 직접) | 게임 이름·상위 계획 경로를 뺌. 규칙 2(권한)는 `{{AUTHORITY_RULE}}`, 데이터 이름은 `{{DATA_ASSET_KINDS}}`, 빌드는 `{{BUILD_COMMANDS_BLOCK}}`. 규칙 7 「밸런스 수치는 사용자」를 더함(사용자 결정 4, 교훈 L32). 시험의 엔진 내부 예시를 엔진 중립 말로 바꿈 |
| `AGENTS.md.tmpl` | `AGENTS.md`(저장소 루트) | 다른 도구(Codex 등)용 얇은 "Repository Guidelines": 구조, 빌드 명령, 스타일, 커밋·PR. 규칙과 흐름은 `CLAUDE.md`와 설치된 공통 규칙 파일(`{{HARNESS_SHARED_RULES_FILE}}`)을 가리킨다 | SampleGame의 긴 루트 `AGENTS.md`를 `CLAUDE.md`와 겹치는 부분을 빼고 줄임. 값은 `{{GAME_TITLE}}`, `{{ENGINE}}`, `{{LEAD_BUILD_CMD}}`, `{{BUG_INDEX_CMD}}` 등 기존 자리표시자만 |
| (하네스 폴더) | AI 도구 설정, Lead 지침 파일, MCP·LSP 설정 | 하네스마다 다른 파일은 이 폴더가 아니라 `harness/<이름>/`에 있다(omp: `harness/omp/templates/`의 `AGENTS.md.tmpl`, `config.yml.tmpl`, `mcp.json.tmpl`, `lsp.json.tmpl`). Lead 지침 본문은 `core/rules/lead.md` | omp 판의 원본 대비 변경은 [`harness/omp/README.md`](../../harness/omp/README.md)와 `CHANGELOG.md` |
| `gitignore.append` | 프로젝트 `.gitignore` 끝에 덧붙임 | 비밀 안전망, 생성·개인 파일, 도구 부산물, 엔진 줄 | 엔진 줄은 `{{ENGINE_GITIGNORE_BLOCK}}` |
| `gitattributes.lfs.tmpl` | 프로젝트 `.gitattributes` 끝에 덧붙임 (LFS를 쓸 때만) | 원본 아트 LFS 패턴 + 엔진 패턴 | 경로는 `{{SOURCE_ART_DIR}}`, 엔진 줄은 `{{ENGINE_LFS_BLOCK}}` |
| `DOCS/STATUS.md` | 같은 경로 | 작업 보드(Markdown): 칸 5개 + 「완료」 | 카드를 모두 비움 |
| `DOCS/HANDOVER.md.tmpl` | `DOCS/HANDOVER.md` (omp가 아닌 하네스만) | 세션 인계: 언제 쓰나, 규칙, 덮어쓰는 「인계」 칸 6개(하던 일, 멈춘 지점, 기다리는 것, 커밋 안 된 변경, 옮기지 않은 사용자 답, 먼저 볼 것). omp는 설치하지 않고 STATUS 카드와 `/handoff`로 잇는다(사용자 결정 174) | 새로 만듦 |
| `DOCS/ROADMAP.md.tmpl` | `DOCS/ROADMAP.md` | 마일스톤 표 뼈대(M0 프로젝트 생성, M1 가장 어려운 것, 관문, 출시 준비), 일정, 결정 기록 | 내용은 비우고 구조만 |
| `DOCS/design/README.md.tmpl` | `DOCS/design/README.md` | 기획 문서 규칙(초안/확정/미정, 추측 금지, 질문 목록, 밸런스 수치) + 빈 색인 + 용어 표 | 15개 SampleGame 문서 목록을 비움 |
| `DOCS/design/_template.md` | 같은 경로 | 기획 문서 한 편의 틀(항목 표, 결정 기록, 질문) | 새로 만듦 |
| `DOCS/audio/NOTICE.md.tmpl` | `DOCS/audio/NOTICE.md` (소리를 켤 때만) | Stability AI 약관 표기: 출시물 `Notice` 텍스트 블록, 「Powered by Stability AI」 화면 표기, 확인표 행 | 새로 만듦(`core/audio/audio-pipeline.md` §9) |
| `DOCS/plan/_template.md` | 같은 경로 | 계획 문서 틀(근거, 지금 코드, 동작 규칙, 구조, 데이터, 작업 단위, 확인표, 범위 밖, 변경 기록) | 확인표 열을 하나로 통일: `항목 \| 확인 종류 \| 결과 \| 증거`(실제 계획에 섞여 있던 `확인 방식`·`근거` 등을 정리) |

이 폴더의 다른 파일(`art/**`, `DOCS/art/**`, `DOCS/plan/_making-props.md.tmpl`)은 아트 파이프라인 담당 문서
(`core/art/`)가 설명한다. 3D 아트를 켤 때만 설치한다(`BOOTSTRAP.md` 4단계). 렌더 규칙(아래 3장)은 같다.

엔진 MCP를 프로젝트 루트 `.mcp.json`에 두는 엔진(Unreal: Claude Code·Codex와 같은 파일을 쓰려고)은
`root.mcp.json.tmpl`(한 줄 `{{ENGINE_ROOT_MCP_JSON}}`)을 렌더해 루트 `.mcp.json`을 쓴다. 그 엔진 `adapter.md`의
`ENGINE_ROOT_MCP_JSON` 블록이 비어 있으면(Unity, Godot) 이 파일은 쓰지 않는다.

## 2. 왜 이 파일들이 이렇게 나뉘었나

- **`CLAUDE.md`와 Lead 지침 파일이 따로인 이유**: 하네스에 따라 Lead 지침 파일(omp `.omp/AGENTS.md`)이 루트 `CLAUDE.md`를
  가린다(omp는 `@../CLAUDE.md`로 불러온다). 하위 에이전트는 둘 다 받지 못할 수 있다(교훈 L1). 그래서 하위 에이전트가 꼭
  지킬 규칙은 공통 규칙(`core/rules/shared.md`가 설치된 파일)과 에이전트 파일에 다시 있다. 겹침은 일부러다: 각자 한쪽만 본다.
- **루트 `AGENTS.md`(얇은 Repository Guidelines)가 따로 있는 이유**: Codex 같은 도구가 읽는 파일이다. omp는 불러오지 않는다
  (Codex 어댑터는 이 파일에 Lead 규칙을 합친다, `harness/codex/README.md`. `CLAUDE.md`와 어긋난 낡은 문장이 Lead를 헷갈리게 한 적이 있다, 교훈 L12). 그래서 `CLAUDE.md`를 다시 쓰지 않고 가리키기만 하고, 빌드·구조·스타일만 둔다.
- **개인 설정이 여기 없는 이유**: 호칭, 답 언어, 번호 질문, 커밋 정책은 사용자 지침 `core/rules/user.md` →
  하네스의 사용자 지침 파일(omp `~/.omp/agent/AGENTS.md`) 한 곳에만 둔다(사용자 결정 2). 사람마다 다른 값은 2단계 질문 11의 답으로 채운다.
- **하네스 설정 값의 이유**(omp `config.yml`): 각 줄 위 주석에 있다. 요약: `maxRecursionDepth: 1`(Lead만 위임, L7),
  `gitGuard: true` + destructive-guard(공유 작업 트리, L5·L6), `advisor` 끔(토큰, L9), `manualSkills`(요청마다
  약 10,000자 절약, L13), `orchestrate: false`(3단계 승인 관문을 건너뛸 위험, L8), isolation은 엔진 권장값(L11).
- **`agent-audio`를 기본으로 넣는 이유**: 이전 때 "필요 없다"는 추정으로 빠져 소리 생성이 끊긴 적이 있다(L16).
  쓰지 않는 프로젝트는 지우지 말고 `"enabled": false`로 둔다.
- **확인표 열이 넷으로 고정인 이유**: evidence-gate 스킬(`core/skills/evidence-gate/checklist_check.py`)이 칸 번호로 읽고(`항목`=0, `확인 종류`=1,
  `결과`=2, `증거`=3), `bug_index.py`가 결과 낱말을 읽는다. 결과 칸에 「자동 부분 통과, 사람 확인 필요」 같은
  문장을 쓰면 어떤 도구도 읽지 못한다. 자세한 규칙은 `core/workflow/plans-and-checklists.md`.

## 3. 렌더 절차와 확인

복사·블록 붙이기·선택 절·값 채우기는 `tools/render.py`(그리고 그것을 쓰는 하네스 어댑터)가 하고, 명령 그대로의
절차는 루트 `BOOTSTRAP.md` 4~5단계 한 곳에만 있다(교훈 L12: 같은 절차를 두 곳에 쓰면 한쪽이 낡는다). 확인 명령과
예상 결과도 `BOOTSTRAP.md` 9단계에 있다.

이 폴더 파일을 고칠 때 지킬 형식:

- 블록 슬롯(`{{ENGINE_MCP_BLOCK}}` 등)은 한 줄에 혼자 둔다. JSON 문법: `ENGINE_MCP_BLOCK` 멤버는 **각각 끝에
  쉼표**(바로 뒤에 `agent-audio`가 온다), `LSP_BLOCK` 멤버는 쉼표로 구분하고 **마지막에 쉼표 없음**.
- 선택 절 표시 줄(`PLACEHOLDERS.md` §3)은 줄 하나를 혼자 차지하고 중첩하지 않는다. 절 안 내용은 켰을 때 그대로
  유효한 파일이어야 한다(주석 처리해 두지 않는다).
- `{{AGENT_AUDIO_ENABLED}}`는 따옴표 없는 JSON 불리언 자리다.

## 4. 렌더 뒤 할 일

- `DOCS/STATUS.md` 「답을 기다리는 질문」에 BOOTSTRAP 중 남은 질문을 카드로 적는다(BOOTSTRAP 10단계).
- `DOCS/design/README.md` 표의 `01_개요.md`는 첫 기획 인터뷰에서 `_template.md`를 복사해 만든다.
- 계획 문서는 `DOCS/plan/_template.md`를 복사해 `DOCS/plan/<ID>_<이름>.md`로 만든다. 맨 위 HTML 주석(사용법)은 지운다.
