# 플레이테스트 버그

사용자가 플레이하다 찾은 버그를 기록하고 닫는 방법. 에이전트용 짧은 영어판은 `core/skills/playtest-bug/SKILL.md`,
도구는 `tools/bug_index.py`(프로젝트에 `{{TOOLS_DIR}}/bug_index.py`로 설치).

## 1. 왜 이렇게 하나

- 버그를 대화로만 고치면 나중에 같은 버그가 돌아와도 아무도 모른다. 확인표 행 + 회귀 시험 + 시험 속 태그가 있으면
  버그 하나가 "증상 → 원인 → 막는 시험"으로 이어진다.
- 태그와 행을 도구로 대조하면(`--check`) "고쳤다는데 시험이 없는" 행과 "시험은 있는데 기록이 없는" 태그를 단계를 닫기
  전에 잡는다.

## 2. 절차 (Lead)

1. **행 쓰기**: 지금 진행 중인 계획 문서(`DOCS/plan/` 아무 파일)의 확인표에 행을 더한다.
   ```markdown
   | BUG-20261108-1 카트를 잡은 채 다른 사람이 운전하면 카트가 순간이동한다 | 자동(시험) | | |
   ```
   - ID: `BUG-<사용자가 알린 날짜 YYYYMMDD>-<그날 순번 1부터>`.
   - 확인 종류: 보통 `자동`(회귀 시험). 느낌 문제면 `사람` 행을 따로.
   - `DOCS/STATUS.md` 「진행 중과 다음 빌드」에 카드를 올린다.
2. **원인**: 원인이 불분명하면 `heavy-worker`에게 조사를 맡긴다(끝 상태: 원인과 증거, 재현 방법).
3. **수정 + 회귀 시험**: `{{AGENT_PREFIX}}-worker`에게(원인이 이미 분명하면 2단계와 합침). 끝 상태에 "the regression test
   carries the BUG tag" 를 넣는다.
4. **빌드**: Lead가 한 번(`{{LEAD_BUILD_CMD}}`).
5. **QA**: `{{AGENT_PREFIX}}-qa`가 시험을 돌려 행을 채운다.
6. **검토**: `{{AGENT_PREFIX}}-reviewer`가 행과 시험을 본다.
7. **닫기 전**: `{{BUG_INDEX_CMD}} --check`가 0으로 끝나야 한다.

## 3. 태그 형식

회귀 시험의 등록 또는 정의 바로 위에 한 줄:

```
{{COMMENT_PREFIX}} BUG: BUG-20261108-1 | cart teleports when grabbed while another player drives | grab constraint applied on client before server ack | 2026-11-08
```

- 칸: ID | 증상 | 원인 | 날짜. 영어로(코드 주석이므로).
- 같은 버그의 다른 경로를 막는 시험이 더 있으면: `{{COMMENT_PREFIX}} BUG: BUG-20261108-1 | (same bug, other path)`.
  `(`로 시작하는 태그는 증상 비교에서 빠진다.
- 주석 기호는 언어마다: C++·C#은 `//`, GDScript·Python은 `#` (`{{COMMENT_PREFIX}}`).

## 4. 결과 규칙

| 상황 | 결과 | 증거 |
|---|---|---|
| 회귀 시험이 있고 통과 | `통과` | 시험 이름 + 로그 줄 |
| 고쳤지만 시험을 못 만듦 | `미확인` | 왜 못 만드는지. 시험 없이 `통과` 금지 |
| 재현이 안 됨 | `미확인` | 시도한 재현 방법 |
| 시험 실패 | `실패` | 실패 로그 |

## 5. `bug_index.py`

```bash
{{BUG_INDEX_CMD}}            # 태그와 BUG 행 목록
{{BUG_INDEX_CMD}} --check    # 대조. 문제가 있으면 종료 코드 1
```

`{{BUG_INDEX_CMD}}`의 모양: `python "{{TOOLS_DIR}}/bug_index.py" --src <코드 폴더> [--src ...] --ext <확장자들> --comment "<주석 기호>"`
(예: Unreal `--src Source/MyGame --ext .cpp,.h --comment //`, Godot `--src scripts --src tests --ext .gd --comment "#"`).
옵션 전체는 `python "{{TOOLS_DIR}}/bug_index.py" --help`.

`--check`가 잡는 것:
- `통과` 행인데 그 ID를 단 태그가 없다;
- 태그가 있는데 그 ID의 행이 없다;
- 한 ID가 두 행 이상에 있다;
- 한 ID의 태그가 둘 이상인데 증상이 서로 다르다(다른 버그에 같은 ID를 붙인 것).

종료 코드: 0 문제 없음, 1 불일치·중복(`--check`일 때만), 2 인자 오류나 폴더 없음.
계획이 비어 있는 새 프로젝트에서도 `--check`는 0으로 끝나야 한다(부트스트랩 9단계에서 확인).
