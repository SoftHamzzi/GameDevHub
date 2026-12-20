# core/rules/user.md: 사용자 지침 (기계에 한 번, 모든 프로젝트 공통)

하네스 어댑터의 `install.py user`가 아래 2절 블록을 채워 하네스의 사용자 지침 파일(`{{HARNESS_USER_PREFS_FILE}}`)에 쓴다
(`BOOTSTRAP.md` 3단계, `harness/README.md` §7). Lead가 사용자와 일하는 방식만 둔다. 하위 에이전트도 지켜야 하는 규칙은
공통 규칙(`core/rules/shared.md`)에 있다.

## 1. 값 표 (기본값)

값을 정하는 순서: 이 표의 기본값 → 설치 시 지정한 값 → 사용자가 직접 기록한 설정.
`DOC_LANGUAGE`는 프로젝트의 로컬 값 파일에서 가져온다.

| placeholder | 값 | 쓰이는 곳 |
|---|---|---|
| `{{USER_ADDRESS}}` | 사용자 | 아래 블록. Lead가 사용자를 부르는 이름 |
| `{{ANSWER_LANGUAGE}}` | Korean | 아래 블록. Lead가 채팅에서 쓰는 언어 |
| `{{DOC_LANGUAGE}}` | Korean | 프로젝트 `DOCS/`와 게임 화면 문구 기본 언어(값 파일의 값이 이긴다). 영어 문장 안에 들어가므로 영어 언어 이름으로 쓴다 |

## 2. 설치 본문

`{{HARNESS_*}}`는 하네스 블록이 채운다(`harness/README.md` §5).

```markdown
# User preferences ({{USER_ADDRESS}})

Install to: `{{HARNESS_USER_PREFS_FILE}}`.
{{HARNESS_USER_PREFS_REACH}}
Keep it to personal preferences. Project rules live in each project's
`{{HARNESS_LEAD_FILE}}` and the shared rules it points to.

- Address the user as {{USER_ADDRESS}}. Answer in {{ANSWER_LANGUAGE}}, plain, junior-readable.
- Project documents are written in {{DOC_LANGUAGE}} unless the project's own rules say otherwise.
- Ask questions as numbered lines in chat (1. 2. 3.). The user answers by number.
  Never use a pop-up question tool.
- Commit, push and PR only when the user asks. The user merges.
- Run independent work in parallel by default, with explicit file ownership; tell the user
  briefly what runs concurrently. Ask only when direction forks or the decision is the user's.
- Quick checks the user can run in one go are done by the user. Everything else is done by
  tests and scripts with meaningful tolerances. No 100x repeat runs.
- Never write secrets into any file.
```

## 3. 각 줄의 이유

| 줄 | 이유 |
|---|---|
| 호칭과 답변 언어 | 사용자가 정한 대화 방식. 주니어도 읽을 수 있는 쉬운 말로 쓴다 |
| 번호 질문, 팝업 질문 도구 금지 | 번호로 답하면 여러 질문을 한 줄로 답할 수 있다 |
| commit / push / PR은 요청 때만 | 공유 작업 트리에 여러 에이전트와 사용자의 미커밋 작업이 함께 있다. 묶음을 정하는 것은 사용자다 |
| 기본 병렬, 파일 소유 명시 | 같은 파일을 두 에이전트가 고치면 서로의 반쯤 된 수정을 덮는다. 소유를 나누면 병렬이 안전하다 |
| 빠른 확인은 사용자, 나머지는 테스트 | 한 번에 끝나는 눈 확인을 에이전트가 우회하면 더 비싸다. 100회 반복 실행은 비용만 크고 의미 있는 허용 오차보다 약하다 |
| 비밀값 금지 | 키트와 프로젝트는 git에 올라간다. 키는 AI 도구의 로그인 저장소나 환경 변수에만 둔다 |
