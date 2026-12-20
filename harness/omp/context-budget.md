# 문맥(context) 예산

Lead 세션은 요청마다 지금까지의 대화 전체를 다시 보낸다. 대부분은 캐시 읽기라 싸지만, 대화가 길수록 요청 하나가 비싸진다.
이 문서는 우리가 잰 숫자와, 그 숫자로 정한 설정과 습관이다. 출처: 측정 기록 `tern/07_지침_압축.md` §5(키트 주인 사본에만 있음. Tern은 omp와 함께 쓰는 선택 터미널 앱이고 이 문서의 숫자는 Tern이 없어도 같다) (2026-11-08).

## 1. 고정 비용 (요청마다 붙는 것)

| 무엇 | 크기 | 누구에게 |
|---|---|---|
| omp 자체 시스템 프롬프트 | 약 20k 토큰 | 모두 |
| Lead 지시(사용자 `AGENTS.md` + 프로젝트 `AGENTS.md`) | 정리 전 약 4,900 → 중복 약 920 덜어 약 4,000 토큰 | Lead |
| `RULES.md` | 약 730 토큰 | 모두 (서브에이전트 포함) |
| 스킬 설명 목록 | 스킬 수에 비례. Blender 팩(EL4CTEO)을 숨기지 않으면 요청마다 약 10,276자 더 | 모두 |

규칙:
- `RULES.md`는 모든 에이전트의 모든 요청에 붙는다. 한 사실은 한 곳에만 쓴다. 같은 규칙을 `AGENTS.md`와 `RULES.md`에 둘 다 쓰지 않는다.
- 큰 스킬 팩은 프로젝트에만 등록하고 `skills.manualSkills`로 숨긴 뒤, 쓰는 에이전트만 `autoloadSkills`로 받는다 (교훈 L13).
- 줄이지 않은 것: `CLAUDE.md`, `RULES.md`, 에이전트 파일, Blender 문서. 줄이면 규칙이 빠지거나 다시 읽기(도구 호출)가 늘어난다.
  `RULES.md`는 서브에이전트가 받는 유일한 규칙 파일이고 다른 파일과 겹치는 문장이 거의 없었다(6단어 묶음 비교 1~2%) (`tern/07` §1(키트 주인 사본에만 있음, 없어도 규칙은 그대로), §3).

## 2. 측정한 세션 (줄이기 전)

- Lead 요청 305번. 요청 하나가 평균 약 450k 토큰을 다시 읽었다(최대 750k).
- 캐시 읽기 1억 3,800만 토큰, 캐시 쓰기 300만 토큰. 그중 자리를 비운 사이 캐시가 식어 다시 쓴 것 5번이 218만 토큰.
- 한 번도 압축되지 않았다. 1M 창 모델은 창의 약 85%(약 850k)에서야 압축하기 때문이다.

## 3. 압축 기준 고르기

가중치(입력 1 기준): 캐시 읽기 0.1, 캐시 쓰기 2, 출력 5. 압축 자체의 비용(요약 출력, 새 캐시 쓰기)을 넣어 다시 계산했다.

| 압축 기준 | 절약 | 압축 횟수 |
|---|---|---|
| 없음 | 0% | 0 |
| 500k | 36% | 1 |
| 400k | 42% | 2 |
| 300k | 49% | 3 |
| **250k (선택)** | **54%** | **4** |
| 200k | 55% | 6 |
| 150k | 55% | 10 |

- 250k를 고른 이유: 200k 아래로는 절약이 거의 늘지 않고 압축 횟수만 는다. 압축할 때마다 요약에서 세부가 빠진다.
- 설정 (사용자 `config.yml`, [`harness/omp/user/config.yml.snippet`](../../harness/omp/user/config.yml.snippet)):
  ```yaml
  compaction:
    modelThresholds:
      anthropic/claude-opus-5-5: "f250000"   # "f" = 고정 토큰 수. "80%" 같은 비율, 숫자도 받는다
    idleEnabled: true                          # 자리를 비운 사이 줄여서 식은 캐시를 통째로 다시 쓰지 않게
  ```
- 창이 작은 모델(haiku 100K)은 넣지 않는다. 기본값(약 84k)을 쓴다.
- 확인: `omp config get compaction.modelThresholds` → 모델마다 `"f250000"`.

## 4. 습관 (Lead)

1. 주제가 바뀌면 새 세션: `/new`, 또는 이어갈 요약이 필요하면 `/handoff`.
2. 압축된 뒤에는 `DOCS/STATUS.md`의 「답을 기다리는 질문」과 「진행 중」 칸, 그리고 지금 만지는 계획 문서만 다시 읽는다. 요약은 원본이 아니다 (교훈 L42). 기획과 코드 지도는 필요할 때만.
3. 큰 읽기(코드 전체, 웹 문서, 긴 로그, `tern ctl state`)는 서브에이전트에 맡기고 결과만 받는다 (교훈 L46, L50).
4. 코드 지도는 세션 시작에 읽지 않는다. 구조를 처음 파악해야 할 때만 explorer가 만들어 읽는다:
   ```bash
   python "{{TOOLS_DIR}}/code_mapper.py" . -o .claude/PROJECT_CONTEXT.md
   ```
   - 지도는 git에 넣지 않는다(금방 낡는다). `templates/project/gitignore.append`가 막는다.

### 4.1 `code_mapper.py`가 읽는 것과 한계

| 언어 | 방법 | 나오는 것 |
|---|---|---|
| Python | AST | 클래스, 공개 함수, 상속, import |
| GDScript `.gd` | 들여쓰기 파서 | `class_name` + `extends`가 클래스, 안쪽 `class X extends Y:`, `func`, `var`/`signal`, `preload()`/`load()` 경로가 의존 |
| C# `.cs` | 주석과 문자열을 가린 뒤 정규식 | class/struct/interface/record, 상속, `public`/`protected`/`internal` 메서드(`override`, `async`, 제네릭 포함), `using` |
| C/C++ | 중괄호 짝 + 정규식 | 클래스, 멤버 선언, 상속 |
| JS/TS, Java, Go, Rust 등 | 정규식 | 클래스, 함수 |

- 무시하는 폴더: 엔진 생성물 `Intermediate`, `Binaries`, `Saved`, `DerivedDataCache`, `Library`, `Temp`, `Logs`, `UserSettings`, `.godot`, `.import` 등.
- 한계: 컴파일러가 아니다.
  - C#: `private` 메서드(Unity `Update` 등)와 접근자 없는 인터페이스 멤버는 나오지 않는다. 중첩 제네릭이 깊으면 놓칠 수 있다. 축자 문자열(`@"..."`) 안 따옴표는 잘못 가릴 수 있다.
  - GDScript: `class_name` 없는 스크립트는 클래스가 아니라 모듈 함수로 나온다. 한 줄에 여러 문장은 읽지 않는다.
  - C++: 주석 안의 "class" 단어를 클래스로 읽을 수 있다.
  - 이름이 같은 클래스가 두 언어에 있으면 그림(mermaid)에서 하나로 합쳐진다.
- 시험(2026-11-08, OS 임시 폴더의 가짜 Unity/Godot 프로젝트): `Library/`, `.godot/` 파일은 빠지고, 주석 속 "class handles"와 문자열 속 "class Fake"는 클래스로 잡히지 않았다. C# `override`, `async Task<bool>`, 제네릭 메서드와 GDScript 안쪽 클래스, `preload` 의존(`player --> inventory`)이 나왔다.
  기존 Unreal C++ 프로젝트 소스에서는 원본 도구와 같은 내용이 나왔다(파일 정렬 순서만 다름).
