# 브리프 쓰는 법

브리프(brief)는 Lead가 `task` 도구의 `task` 칸에 넣는 작업 지시서다. 하위 에이전트는 Lead의 대화도
`AGENTS.md`도 보지 못한다(L1). 브리프와 자기 에이전트 파일, 공통 규칙(`core/rules/shared.md`), 규칙 파일, 그리고 스스로 읽는
파일이 아는 것의 전부다. 그래서 브리프는 **혼자 읽고 끝까지 일할 수 있어야** 한다.

## 1. 틀 (영어로 쓴다)

```
Goal: <one sentence>   Tier: <fix|lite|full|spike>
Scope: <files or modules you own>   Must not touch: <files other agents own>
Read first: CLAUDE.md, {{ENGINE_CODE_RULE}}, <plan path>, <design docs>
Constraints: <numbers come from the plan; never edit DOCS/design; never build, start or close the editor>
Done when: <the end state, not a list of checks or commands>   Report (in English): Status, Result, Evidence, Open
```

| 칸 | 쓰는 것 | 이유 |
|---|---|---|
| Goal | 한 문장. 무엇이 달라져야 하나. | 목표가 둘이면 범위가 둘이다. 나눈다. |
| Scope / Must not touch | 소유 파일·폴더, 다른 에이전트 소유 파일 | 작업 격리가 꺼져 있어 한 작업 트리를 공유한다. 겹치면 덮어쓴다(L11). |
| Read first | `CLAUDE.md`, 엔진 코드 규칙, 계획 경로, 기획 문서 | 하위 에이전트는 `CLAUDE.md`를 자동으로 받지 않는다. |
| Constraints | 숫자는 계획에서, 기획 문서 수정 금지, 빌드·에디터 금지, 그 밖의 금지 | 에이전트 규칙에 이미 있지만 이 일에 특히 걸리는 것을 짚는다. |
| Done when | 관찰할 수 있는 끝 상태 | 확인 방법은 에이전트 규칙이 고른다(L4). |
| Report | Status, Result, Evidence, Open | Lead가 보고를 기계적으로 읽게 한다. |

추가로 넣을 수 있는 것: 에이전트가 모르는 문맥(앞 에이전트의 발견을 **경로로**), 하지 않을 것(non-goals),
사용자의 말 원문(기획 문서에 쓸 일이 있을 때만, 공통 규칙), 도구 불편 기록에 남길 줄.

## 2. 끝 상태(Done when) 쓰는 법

끝 상태는 "무엇이 참이 되었나"다. "무엇을 실행하라"가 아니다.

| 나쁜 예 | 왜 나쁜가 | 좋은 예 |
|---|---|---|
| Run the build, then run tests X and Y, then check the log. | 확인 목록이다. 에이전트가 목록만 채우고 끝낸다. 에이전트는 빌드할 수도 없다. | A player who sells a damaged item receives the reduced price on server and client, and the plan rows F3-04..F3-06 have results with evidence. |
| Use the MCP tool `run_python` to set the property. | 도구를 정해 준다. 더 맞는 길을 막는다. | The vending machine data asset lists the five items from plan §5 with the plan's prices. |
| Fix the bug. | 무엇이 고쳐진 상태인지 없다. | Grabbing a cart while another player drives no longer teleports the cart; BUG-20261108-1 has a regression test tagged with its id. |
| Don't loosen the tests. | 엔진 내부에 기대는 나쁜 시험까지 지키게 만든다. | Never weaken a rule assertion; fix tests that depend on engine internals or a fixture limit. (L26) |

하네스의 기본 위임 틀이 단계와 API를 적으라고 유도해도 따르지 않는다(L4).

## 3. 나누기 기준

- 범위 하나 = 확인할 수 있는 결과물 하나 = 에이전트 하나.
- 같은 변경 범위 안의 관련 일은 한 브리프에 묶는다. 파일마다, 단계마다 쪼개지 않는다.
- 두 브리프가 같은 파일을 가지면 안 된다. 같은 파일이 필요하면 순서를 정하거나 한 브리프로 합친다.
- 엔진 바이너리 에셋(병합 불가)은 한 번에 한 에이전트만.

## 4. 보낸 뒤

- 범위를 바꿔야 하면 먼저 정한 뒤 대체 브리프 하나로 보낸다. 조금씩 여러 번 고쳐 보내지 않는다.
- 돌고 있는 에이전트에는 바뀐 점만 하네스의 에이전트 메시지로 보낸다.
- `partial`/`blocked` 보고는 같은 에이전트에게 돌려보낸다(같은 에이전트에 메시지). 새로 띄우지 않는다.
- 기다리거나 상태를 조회하지 않는다. 다른 일을 한다.

## 5. 역할별 브리프 예

### explorer (읽기 전용 조사)
```
Goal: Find where the day-end payout is computed and every caller that changes a player's wallet.
Scope: read only.   Must not touch: everything.
Read first: nothing; search from the payout code (grep for the payout function)
Done when: I have a list of file:line locations for the payout computation and each wallet write, with one line each on what it does.
Report (in English): Status, Result, Evidence, Open
```

### worker (구현)
```
Goal: Implement item damage on drop as specified in DOCS/plan/F3_damage.md §3-§5.
Scope: Game/Source/Items/Damage*.{h,cpp}, Game/Source/Items/Item.{h,cpp}   Must not touch: Game/Source/Shop/** (owned by another agent)
Read first: CLAUDE.md, {{ENGINE_CODE_RULE}}, DOCS/plan/F3_damage.md, DOCS/design/04_items.md
Constraints: thresholds and multipliers come from the plan's data table, never from code; never edit DOCS/design; never build or close the editor (report "not built").
Done when: dropping an item above the plan's speed threshold reduces its value on the server and every client sees the same percentage; rule rows F3-01..F3-03 have automated tests.
Report (in English): Status, Result, Evidence, Open
```

### reviewer (기능별 검토)
```
Goal: Review feature F3 (item damage) after implementation.
Scope: diff of Game/Source/Items/** since commit <sha>.   Must not touch: everything (read only).
Read first: DOCS/plan/F3_damage.md (acceptance checklist), DOCS/design/04_items.md
Author's Evidence (verbatim): <paste the worker's Evidence section>
Done when: verdict with blocking findings only for real defects against the plan and design.
```

### qa (확인표 실행)
```
Goal: Run the checklist of DOCS/plan/F3_damage.md rows F3-01..F3-08 on the build the Lead just made.
Scope: the result and evidence cells of those rows; logs under Saved/ or the engine's log folder.   Must not touch: source, design docs.
Read first: DOCS/plan/F3_damage.md
Constraints: computer use is off; rows that need it stay 미확인 with the reason.
Done when: every non-human row of F3 has a result with evidence; human rows read 사람 확인 필요.
Report (in English): per row ID, result, evidence, cause class for failures.
```

### 최종 확인 (6단계 reviewer)
최종 확인 브리프에는 이 문장을 그대로 넣는다(`six-phases.md` 6단계):
"final check: fail if any non-human row has an empty result or a result without evidence; check every criterion
changed during QA against a recorded user decision; run `{{BUG_INDEX_CMD}} --check`".
