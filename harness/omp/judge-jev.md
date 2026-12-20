# 판정 모델 Jev (선택)

omp에는 `judge`라는 모델 역할이 있다. 우리는 여기에 TypeSafe의 **Jev**(`typesafe/jev-1.14.0`)를 둔다.
Jev는 글을 쓰지 않고, 상태(글, JSON, 이미지)와 질문을 받아 **확률**만 돌려준다. 우리는 이것을 체크리스트 증거를 **걸러 내는** 데만 쓴다.
합격과 불합격은 리뷰어 에이전트와 스크립트가 정한다.

- 선택이다. 키가 없어도 omp와 워크플로는 돈다. 그때 게이트는 "skipped"로 적힌다 (4절).
- 확인일: 설정 2026-11-07, 실제 키 등록과 판정 1회 성공(점수 0.97) 2026-11-08. omp 18.18.x.
- 출처 경로(`docs/...`, `packages/...`)는 키트 밖, omp 저장소 안 경로다(외부).

## 1. Jev가 하는 것과 못 하는 것

| 질문 종류 | 돌려주는 것 |
|---|---|
| `bool` | 예일 확률 0~1 |
| `choice` | 고른 보기, 보기별 확률, 확신도 |
| `score` | 등급 번호(확률 가중), 확신도 |

한계:
1. 이유를 말하지 않는다. 숫자만 온다.
2. 코드를 읽고 판단하지 못한다. 서버 권한 구멍, 설계 모순은 리뷰어가 본다.
3. 한 번에 약 33k 토큰까지 본다. omp는 32,000 토큰에서 자른다. 긴 계획서는 항목으로 나눠 넣는다.
4. 이미지는 가로, 세로 280~1568 px(omp가 맞춘다). 실험 단계 기능이다.
5. 문턱값 0.7은 omp가 자기 판정 규칙에 쓰는 값을 빌린 것이다. 우리 프로젝트에서 검증한 값이 아니다.

**쓰면 안 되는 곳**: 사람 행(손맛, 재미, 동기화 체감), 코드 정확성, 경제와 밸런스 숫자, 기획 결정.
이유: 사람 행은 사람만 확인한다(`RULES.md`). 밸런스 숫자는 AI 시뮬레이션으로 정하지 않고 사용자가 플레이하며 정한다 (사용자 결정, 교훈 L32).

## 2. 설정

1. 사용자 `config.yml`의 `modelRoles.judge: typesafe/jev-1.14.0` ([`harness/omp/user/config.yml.snippet`](../../harness/omp/user/config.yml.snippet)).
   별칭 `typesafe/jev-latest`는 가리키는 버전이 바뀌므로 쓰지 않는다. 버전을 고정한다.
2. 프로젝트 `.omp/config.yml`의 `ttsr.judge: auto`. 판정 규칙(`.omp/rules/*.md`의 `question:`)이 Jev가 있을 때만 판정한다.
3. `models.yml`은 필요 없다. 모델이 omp 카탈로그에 들어 있다(`packages/catalog/src/compat/rules/providers/typesafe.kdl`, `bundle="always"`).

## 3. 키 넣기 (사용자가 직접 한다)

키 글자는 채팅, 파일, 저장소 어디에도 붙여넣지 않는다. 터미널 입력 칸에만 넣는다 (교훈 L47).

1. 브라우저에서 TypeSafe 콘솔 https://console.typesafe.ai/ 에 로그인하고 크레딧을 산다.
2. API 키를 새로 만든다. 이름(label)은 `{{JUDGE_KEY_LABEL}}` (예: `mygame-omp-judge`). 키 글자는 한 번만 보이므로 복사해 둔다.
   콘솔 메뉴 이름은 omp 안내 문구와 제3자 글(https://flaviocopes.com/jev-api-key/) 기준이라 실제 화면과 조금 다를 수 있다.
3. omp에 넣는다 (권장):
   ```powershell
   omp login typesafe
   ```
   `Paste your TypeSafe API key`가 나오면 붙여넣고 Enter. omp가 `https://api.typesafe.ai/v1/models`로 키를 확인하고 `~/.omp/agent/agent.db`에 저장한다.
   omp 세션 안에서는 `/login typesafe`로 같은 일을 한다.
4. 대안 (`omp login`이 안 될 때만): 사용자 환경 변수.
   ```powershell
   [Environment]::SetEnvironmentVariable("TYPESAFE_API_KEY", (Read-Host "TypeSafe key"), "User")
   ```
   터미널(Tern이면 Tern 전체)을 다시 연다. macOS/Linux는 셸 프로필에 `export TYPESAFE_API_KEY=...`를 두지 말고 `omp login`을 쓴다(셸 기록과 파일에 남는다).
5. 확인:
   ```powershell
   omp models --kind judge
   ```
   기대: `typesafe (3)` 머리 아래 `jev-1.14.0` 줄이 있는 표. `No models available`이면 키가 안 들어간 것이다.
6. 안 되면 omp 로그에서 `judgment candidate failed`를 찾는다. 후보마다 실패 이유가 남는다(키 오류인지 크레딧인지).
7. 다 되면 Lead가 `evidence-gate` 스킬을 한 번 돌려 `Jev screen:` 줄이 `skipped`가 아닌 점검 결과로 나오는지 본다.

## 4. 키가 없거나 판정이 실패할 때

omp 소스(`judgment/index.ts`의 `textJudgeRoleChain`, `withSessionFallback`, `config/model-roles.ts`, `config/model-resolver.ts`)를 읽은 결과:

| 상황 | omp 동작 | 우리 처리 |
|---|---|---|
| 키 없음 | Jev가 후보에서 빠진다. 판정 역할이 `tiny` → `smol` → `default` → 현재 모델로 넘어간다. 오류는 없다 | 그 숫자는 보정되지 않았으므로 **믿지 않는다**. 게이트는 `Jev screen: skipped/unavailable` |
| 키는 있는데 실행 중 거절, 크레딧 소진 | 채팅 모델로 대신하지 않고 판정이 실패한다 | 같다. skipped/unavailable |
| 판정 규칙(`ttsr.judge: auto`)의 실패 | 로그만 남기고 아무것도 끼워 넣지 않는다 (`docs/ttsr-injection-lifecycle.md` §10) | 그대로 둔다 |

- skipped는 **통과도 실패도 아니다** (교훈 L30). 결정적 점검(`{{BUG_INDEX_CMD}} --check`, 결과와 증거가 비었는지 검사)과 리뷰어의 최종 점검은 언제나 한다.
- 미확인: 키 없는 세션에서 judge를 직접 불렀을 때의 실제 동작, 크레딧 소진 때의 실제 동작(둘 다 소스로만 읽음).

## 5. 우리가 쓰는 자리 (게이트)

| # | 게이트 | 방법 | 한계 |
|---|---|---|---|
| G1 | 체크리스트 증거 게이트 (결과 단계) | 스킬 `evidence-gate`가 사람 행이 아닌 행마다 `judge_batch`로 묻는다: `supports`(증거가 구체적 산출물로 결과를 뒷받침하는가), BUG 행은 `bug_test`(회귀 시험 이름을 대는가). 0.7 미만은 리뷰어 브리프에 "이 행을 보라"로 올린다. 모든 계획 파일(`DOCS/plan/*.md`)을 본다 | 증거가 **진짜인지**는 못 본다. 파일이 실제로 있는지는 스크립트와 리뷰어 몫 |
| G2 | 증거 없이 통과라고 말함 감시 (항상) | 판정 규칙 `claims-without-evidence` (`question:`) | 경고만 한다 |
| G3 | 기획 빈칸 추측 감시 (항상) | 판정 규칙 `design-gap-assumption` | 오탐이 있을 수 있다. 거슬리면 규칙 앞부분에 `agents: main`을 두거나 `description`을 고친다 |
| G4 | 계획 승인 전 선결 조건 | `choice`로 "확정 기획만 근거인가" 분류 | 만들지 않았다. 필요해지면 추가 |
| G5 | BUG 행 닫기 | G1의 `bug_test` 질문 | `bug_index.py --check`가 더 정확하다. 그것이 먼저 |

- 행은 줄 번호로 구분한다. 같은 접두어 항목이 여러 개일 수 있다 (교훈 L30).
- `evidence-gate` 스킬의 Python 코드: `judge_batch`는 동기 함수, `drain`은 `await`, `status()`는 동기. `judge_batch`에 `await`를 붙이면 `TypeError`.

## 6. 비용과 시간

- 가격: 입력 100만 토큰당 $0.042, 출력 무료 (omp 카탈로그 `cost input=0.042 output=0`). 체크리스트 한 줄은 수백 토큰이다.
- 판정 규칙(G2, G3)은 어시스턴트 출력이 끝날 때마다 한 번 판정한다(규칙이 여러 개여도 상태는 한 번만 과금). 수천 토큰 출력이면 한 번에 약 $0.0002.
- `judgment.attemptTimeoutMs`(기본 3000 ms)는 대체 판정 후보를 설정했을 때만 적용된다. 없으면 느려도 끝까지 기다린다.
- 사용량은 `model_usage`에 `purpose: ttsr`로 기록된다.

## 7. 대안 경로 (우리는 쓰지 않음): OpenRouter

크레딧을 OpenRouter에서 샀다면 모델 id `openrouter/typesafe/jev-1.14`, 키 `OPENROUTER_API_KEY`. 업스트림 고정 예시는
[`harness/omp/user/models.yml.example`](../../harness/omp/user/models.yml.example). TypeSafe 크레딧과 OpenRouter 크레딧은 서로 쓸 수 없다.

## 8. 출처

| 내용 | 출처 (omp v18.18.x) |
|---|---|
| `modelRoles.judge`, 기본 judge 순서, `TYPESAFE_API_KEY` | `docs/environment-variables.md` "TypeSafe judgments", `docs/settings.md`, `docs/models.md` |
| 내장 모델, 콘솔 주소 | `packages/catalog/src/compat/rules/providers/typesafe.kdl`, `auth/typesafe.kdl` |
| 실패 처리 | `judgment/index.ts`, `config/model-roles.ts`, `config/model-resolver.ts`, `eval/py/prelude.py` |
| 판정 규칙, 0.7 문턱, 32,000 토큰 | `docs/rulebook-matching-pipeline.md`, `docs/ttsr-injection-lifecycle.md` §10 |
| Jev 1.14, 가격 | https://openrouter.ai/typesafe/jev-1.14 , https://developers.cloudflare.com/ai/models/typesafe/jev-1.14.0/ |
| 키 발급 | https://docs.typesafe.ai/introduction/quickstart |
