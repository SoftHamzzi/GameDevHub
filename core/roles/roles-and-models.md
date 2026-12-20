# 역할과 모델

누가 무엇을 하고, 어떤 **도구 등급**·**모델 등급**·**노력 등급**을 쓰는지. 아래 표의 등급은 `core/roles/*.md` 머리 블록과
같다. 하나를 바꾸면 둘 다 바꾼다(사용자 결정 5: 문서와 실제 파일 불일치 수정). 등급이 각 AI 도구(하네스)에서 실제 도구
목록과 모델이 되는 표는 `harness/README.md` §3과 각 `harness/<name>/README.md`에 있다.

## 1. 사람과 Lead

| 역할 | 누구 | 하는 일 | 하지 않는 일 |
|---|---|---|---|
| 사용자 | 사람 | 기획(무엇을, 왜), 확정, 플레이테스트(느낌, 재미), 밸런스 숫자, 승인, 커밋 요청 | - |
| Lead | AI 도구의 메인 세션(가장 강한 일반 모델) | 면담·기획 기록, 설계, 브리프, 보고 검토, 에디터 수명 주기, 보고 | 코드 읽기·수정, 조사, 시험 실행(위임한다, `core/workflow/lead-playbook.md`) |

## 2. 에이전트

`{{AGENT_PREFIX}}`는 엔진 접두사(`ue`, `unity`, `godot`). 접두사가 붙은 다섯 개는 `core/roles/engine/`의 원본에
엔진 블록을 끼워 만든다. 나머지는 `core/roles/`의 원본을 그대로 쓴다. 어느 쪽이든 하네스 어댑터가 그 도구의 에이전트
파일로 렌더한다.

| 에이전트 | 원본 | 도구 등급 | 모델 등급 | 노력 | 쓰는 때 |
|---|---|---|---|---|---|
| `{{AGENT_PREFIX}}-explorer` | `engine/explorer.md` | `read-only` | `worker` | medium | 읽기 전용 코드·에셋 질문, file:line 증거 |
| `{{AGENT_PREFIX}}-worker` | `engine/worker.md` | `edit` | `heavy` | medium | 엔진 프로젝트 안의 구현(기본) |
| `heavy-worker` | `heavy-worker.md` | `edit` + `ast-edit, eval, web-search` | `heavy-high` | high | 엔진 및 도구의 근본 원인 조사, 여러 모듈 변경 |
| `{{AGENT_PREFIX}}-qa` | `engine/qa.md` | `edit` + `eval` | `worker` | medium | 계획 확인표 실행. 고치지 않는다 |
| `{{AGENT_PREFIX}}-reviewer` | `engine/reviewer.md` | `read-shell` + 판정 스키마(`output-schema`) | `review` | high | 계획 검토, 기능별 검토, 최종 확인 |
| `writer` | `writer.md` | `edit-docs` | `light` | medium | 이미 쓴 문서 다듬기·번역. 기획 기록자가 아님 |
| `blender-modeler` | `blender-modeler.md` | `edit` + `image-generation` (시작 때 `blender-core` 스킬) | `heavy-high` | high | Blender 3D 에셋. 3D 파이프라인을 켤 때만 설치 |
| `escalation` | `escalation.md` (사용자 단계) | `all` | `escalation` | high | 두 번 시도해도 안 풀린 문제 |

엔진 밖 스크립트·도구·웹 페이지, 일반 웹 검색, 엔진 밖 코드 검토, 보안 검토는 하네스에 딸린 범용 에이전트가 맡는다.
어떤 이름인지는 하네스마다 다르다(각 `harness/<name>/README.md`).

왜 이렇게 나눴나:
- explorer는 쓰기 도구가 없다. 조사만 시키면 실수로 고칠 일이 없고 싼 모델로 충분하다.
- reviewer는 셸이 있지만 편집 도구가 없다. 시험과 확인 명령은 돌리되 고치지는 않는다. 판정은 구조화 스키마
  (verdict PASS|FAIL, summary, findings[{blocking, file_path, problem, fix}])로 받아 Lead가 기계적으로 읽는다.
  호출자를 멈추고 기다리게 하는 설정은 쓰지 않는다. 다른 에이전트처럼 비동기로 돌고, Lead는 그동안 다른 일을 한다.
- qa에 `eval`이 있는 이유: 로그·결과 파일 계산, 판정 도우미. 고치는 권한은 확인표 칸과 기록 파일뿐(에이전트 본문이 정한다).
- 노력 등급은 **모든** 역할에 적는다. 없으면 하위 에이전트가 최대 노력으로 뜬다는 보고가 있었다(L10).
- 은퇴한 이름: 예전 `worker`, `front-worker` 에이전트는 없앴다. 엔진 밖 일은 하네스 범용 에이전트, 엔진 안은
  `{{AGENT_PREFIX}}-worker`. 다시 만들지 않는다(같은 일을 두 이름이 나누면 Lead가 헷갈린다).

## 3. 모델 등급

역할 파일은 모델 이름이 아니라 **등급**을 쓴다. 등급 → 모델 연결은 하네스 설정에 한 번 있다(모델을 바꿀 때 역할 파일을
고치지 않는다).

| 등급 | 쓰는 곳 | 고르는 기준 | 키트를 만든 프로젝트의 값(예시일 뿐) |
|---|---|---|---|
| (Lead) | 메인 세션 | 가장 강한 일반 모델, 높은 사고 | `claude-opus-5-5:high` |
| `worker` | explorer, qa, 범용 에이전트 | 빠르고 싼 코딩 모델 | `claude-sonnet-5-5:medium` |
| `heavy` | `{{AGENT_PREFIX}}-worker` | 강한 코딩 모델, 중간 사고 | `claude-opus-5-5:medium` |
| `heavy-high` | `heavy-worker`, blender-modeler | 강한 코딩 모델, 높은 사고 | `claude-opus-5-5:high` |
| `light` | writer | 싼 모델 | `claude-haiku-5-5:medium` |
| `review` | `{{AGENT_PREFIX}}-reviewer`, 범용 검토 | **작성자와 다른 계열** 모델 | `gpt-6.1-sol:high` |
| `security` | 범용 보안 검토(하네스에 있으면) | 다른 계열 모델 | `gpt-6.1-sol:medium` |
| `escalation` | escalation | 가장 강한 추론 모델 + 대체 모델 | `claude-fable-5-1:high`, 대체 `gpt-6-astra:medium` |

규칙과 이유:
- **OpenAI(Codex) 모델은 검토 전용**이다(`review`, `security`). 예외는 `escalation`의 대체 모델 하나. 이유: 검토는 작성자와
  다른 모델 계열이 해야 같은 맹점을 피한다. 구현까지 다른 계열에 맡기면 두 계열 모두가 작성자가 되어 그 장점이 사라진다(L9).
- 자동 조언(advisor) 기능은 끈다. 토큰만 썼다(L9).
- 계정이 하나뿐이면(예: Anthropic만) `review`도 같은 계열이 된다. 이때도 reviewer는 따로 띄운 새 에이전트이고
  작성자의 문맥을 보지 않으므로 의미가 있다. 부트스트랩 2단계 질문 6에서 사용자에게 어떤 계정이 있는지 묻는다.
- 모델 이름과 버전은 바뀐다. 위 값은 2026-11 기준 예시다. 설치할 때 그 도구에서 지금 쓸 수 있는 모델을 보고 고른다.

## 4. 판정 모델(judge)

- TypeSafe Jev는 질문에 선택지와 확률만 돌려준다. 글을 쓰지 않는다. 판정 모델을 붙일 수 있는 하네스에서만 쓴다
  (`harness/README.md` §3.4).
- 쓰는 곳: 판정 규칙 세 개(`core/rules/conditional/`의 `kind: judged`: `claims-without-evidence`, `design-gap-assumption`,
  `balance-numbers`)와 evidence-gate 스킬(`core/skills/evidence-gate/SKILL.md`)의 선별.
- 판정 모델이 없으면 판정 규칙은 조용히 꺼지고 evidence-gate는 "skipped"라고 적는다. 건너뜀은 통과도 실패도 아니다(L30).
