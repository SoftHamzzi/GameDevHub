# 게임 화면 글자 em dash 정규식 (Unreal C++)

공통 규칙 "게임 화면 글자에 em dash(—)를 쓰지 않는다. 줄은 줄바꿈으로 나눈다"(교훈 L48)를 패턴 규칙으로 막는다.
틀은 `core/rules/conditional/no-em-dash-in-game-text.md`이고, 이 문서가 Unreal 값 두 개를 준다. 패턴 규칙(`match-on: tool-call`)은 에이전트의
편집·쓰기 도구 입력이 `match` 정규식에 맞으면 그 자리에서 규칙 본문을 끼워 넣어 고치게 한다(출처: 예시 프로젝트에서
같은 이름 규칙 파일. 하네스가 이 기능이 없으면 `harness/README.md` §4.1의 대체 방법).

## 1. 값

`{{TEXT_LITERAL_REGEX}}` (core 규칙 머리말 `match: '...'`의 작은따옴표 안에 그대로. 작은따옴표가 없어 YAML 이스케이프가 필요 없다):

```text
TEXT\([^)]*—|LOCTEXT\([^)]*—|FText::FromString\([^)]*—
```

`{{GAME_TEXT_GLOBS}}` (core 규칙 머리말 `files: [...]` 안, 따옴표 포함):

```text
"{{UE_PROJECT_DIR}}/Source/**"
```

채운 결과(예: 프로젝트 폴더 `MyGame`, core 머리말 기준. 설치된 파일의 키 이름은 하네스가 정한다):

```yaml
match-on: tool-call
match: 'TEXT\([^)]*—|LOCTEXT\([^)]*—|FText::FromString\([^)]*—'
files: ["MyGame/Source/**"]
```

## 2. 무엇을 잡고 무엇을 못 잡나

Unreal 화면 글자는 C++에서 `TEXT("...")`, `LOCTEXT("Key", "...")`, `NSLOCTEXT("Ns", "Key", "...")`, `FText::FromString(...)`로 쓴다.
정규식은 그 여는 괄호부터 **첫 번째 `)`** 전까지에서 em dash를 찾는다. Python `re`로 시험한 결과(2026-11-08):

| 입력 | 잡힘 | 판정 |
|---|---|---|
| `TEXT("팀 전멸 — 모든 물건")` | 예 | 맞음 |
| `LOCTEXT("Wipe", "팀 전멸 — 끝")` | 예 | 맞음 |
| `NSLOCTEXT("Game", "Wipe", "a — b")` | 예(`LOCTEXT\(`가 `NSLOCTEXT(`의 뒷부분에 맞음) | 맞음 |
| `FText::FromString(TEXT("a — b"))` | 예 | 맞음 |
| `TEXT("팀 전멸\n모든 물건")` | 아니오 | 맞음(권장 형태) |
| `// TEXT 설명 — 주석` | 아니오 | 맞음 |
| `FText::FromString(FString::Printf(TEXT("(%d) — 개"), N))` | **아니오** | 놓침: 글자 안의 `)`에서 `[^)]*`가 멈춘다 |
| `UE_LOG(LogTemp, Log, TEXT("a — b"))` | 예 | 지나침: 로그 글자는 화면 글자가 아니다 |

한계 처리:

- 놓치는 경우(글자 안에 `)`가 먼저 나옴): 규칙은 첫 방어선이다. 리뷰어(`ue-reviewer`)가 화면 글자를 볼 때 em dash를 확인한다.
  필요하면 시험으로 막는다: 번역 표(`localization.md`)의 원문에 `—`가 없는지 `grep -c "—" <po 파일>` → 0.
- 지나치는 경우(로그): 규칙이 끼어들면 그 글자가 화면용이 아님을 확인하고 그대로 두거나, 로그에서도 `-`를 쓴다. 정규식을
  넓히거나 좁히지 않는다. 작업 중 쓰던 그대로이고, 바꾸면 다시 시험해야 한다.
- 블루프린트·위젯 에셋(`.uasset`) 안의 글자는 이 규칙이 보지 못한다(바이너리). 위젯 글자는 C++ 또는 String Table에서
  넣는 것을 권한다. 에셋 글자를 확인하려면 번역 표 수집(`localization.md`) 뒤 `.po`/`.archive`를 `grep`한다.

## 3. 시험 방법 (설치 뒤 한 번)

1. 정규식 자체:
   ```bash
   python -c "import re;R=r'TEXT\([^)]*—|LOCTEXT\([^)]*—|FText::FromString\([^)]*—';print(bool(re.search(R,'TEXT(\"a — b\")')), bool(re.search(R,'TEXT(\"a\\nb\")')))"
   ```
   기대: `True False`.
2. 설치된 규칙 파일에 자리표시자가 남지 않았는지: 하네스 어댑터의 `--check`와 `BOOTSTRAP.md` 9.1의 1번 → 남은 것 없음.
3. 실제 동작(선택): AI 도구 세션에서 작업자에게 시험 파일 `{{UE_PROJECT_DIR}}/Source/{{UE_GAME_MODULE}}/EmDashProbe.cpp`에
   `TEXT("a — b")` 한 줄을 쓰게 하면 규칙 본문이 끼어들어 줄바꿈으로 고치라고 해야 한다. 끝나면 그 파일을 지운다
   (빌드에 들어가지 않게).
