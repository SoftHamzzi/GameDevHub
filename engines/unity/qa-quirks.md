# Unity QA 함정 목록

## 0. 상태: 실제 기록 없음

**이 목록에는 실제로 겪은 함정이 하나도 없다.** 키트의 Unity 부분은 실제 Unity 프로젝트에서 QA를 돌리기 전에 문서와
가짜 CLI로만 만들었다(2026-11-08). 그래서 아래 1절은 비어 있고, 새 프로젝트의 첫 QA 실패가 첫 기록이 된다.

문서에서 미리 알려진, 아직 겪지 않은 주의점은 함정이 아니라 절차라서 다른 문서에 있다(모두 미확인):
Play 모드가 멈춘 듯 보임(포커스·throttling, `editor-lifecycle.md` 5.2), 잠긴 화면에서 `--source screen` 캡처가 빈 화면
(`agent-blocks.md` QA 블록), Play 시작 직후 약 8초 연결 끊김(`unity status --until-ready`), 열린 프로젝트에 `unity test` 거부
(`testing.md` 5.2). 실제로 겪으면 1절로 옮긴다.

## 1. 기록된 함정

기록 없음.

참고로 Unreal 목록의 예(교훈 L25): "마커 yaw에 음수를 쓰면 0으로 저장되니 남쪽은 270을 쓴다". 이런 줄이 여기에 쌓인다.

## 2. 첫 실패를 기록하는 방법

**언제**: QA나 worker가 엔진 동작 때문에 시간을 잃었고(시험 코드나 게임 코드의 잘못이 아니고), 그 일이 다시 일어날 수
있을 때. 한 번 우연히 생긴 일(재현 안 됨)은 쓰지 않는다. 추측한 원인도 쓰지 않는다(교훈 L31: 추론한 교훈을 상시 지시로
굳히지 않는다).

**순서**:

1. QA가 보고서의 Open 항목에 "QA quirk 후보"로 증상, 명령, 증거(로그 경로와 줄, 확인표 ID)를 적는다.
2. Lead가 증거로 사실을 확인한다(다시 돌리거나 로그를 읽는다). 확인 못 하면 기록하지 않고 확인표에 `미확인`(이유).
3. Lead가 프로젝트의 `DOCS/qa-notes.md`(처음이면 만든다)에 아래 형식으로 한 줄을 더한다.
4. QA 행동을 바꿔야 하면 Lead가 **설치된** QA 에이전트 파일(`{{AGENT_PREFIX}}-qa`)의 QA 블록 마지막 줄(함정 목록 줄) 아래에
   같은 줄을 직접 더한다. 렌더를 다시 돌려도 이미 설치된 파일은 바뀌지 않는다(`BOOTSTRAP.md` 11절). 하위 에이전트는
   `AGENTS.md`를 받지 않으므로 이 블록에 있어야 읽힌다(교훈 L1).
5. 다른 Unity 프로젝트에도 생길 일반 함정이면 키트의 이 파일 1절에도 더한다(날짜와 Unity 판 포함).

**형식**(한 줄, 영어로: 에이전트가 읽는다):

```text
- <Symptom seen> -> <what to do instead>. Cause: <confirmed cause>. Found <YYYY-MM-DD> (<plan or BUG id>, Unity <version>).
```

예(형식 보기용, 실제 기록 아님):

```text
- Play mode stuck at frame 0 after editor.playmode start -> run set_auto_tick first. Cause: unfocused Editor throttles. Found 2026-12-01 (M2 QA, Unity 6000.3.0f1).
```

**정리**: 엔진 업데이트로 사라진 함정은 지우지 말고 끝에 `(fixed in <버전>)`을 붙인다. 같은 프로젝트를 옛 버전으로 여는 일이 있다.
