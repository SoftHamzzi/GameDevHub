# Unreal 빌드

누가 빌드하나: **Lead만**(`editor-lifecycle.md`). 이 문서는 빌드 명령, 결과 읽는 법, 실패했을 때 무엇을 보는지다.
작업자 에이전트는 빌드하지 않고 "not built"를 보고한다. 이유는 `editor-lifecycle.md` §1(교훈 L21).

## 1. 준비 (처음 한 번)

| 필요 | 확인 명령 | 기대 |
|---|---|---|
| 엔진 설치 | `Test-Path "{{UE_ROOT}}\Engine\Binaries\Win64\UnrealEditor.exe"` (PowerShell) | `True` |
| Visual Studio + "Game development with C++" 워크로드 | Visual Studio Installer에서 확인. 엔진 버전별 요구 VS·MSVC 버전은 Epic 문서 "Setting Up Visual Studio" | 설치됨 |
| C++ 프로젝트 | `.uproject`에 `"Modules"`가 있고 `Source/<Module>/`와 `Source/<Module>Editor.Target.cs`가 있다 | 있음 |

블루프린트만 있는 프로젝트(소스 없음)는 C++ 빌드가 없다. 이 키트의 시험·규칙은 C++ 프로젝트를 전제한다. 블루프린트로
시작했으면 에디터에서 C++ 클래스 하나를 추가해 C++ 프로젝트로 바꾼다(Tools > New C++ Class).

## 2. 명령

평소에는 `{{LEAD_BUILD_CMD}}` 하나다(닫기 → 빌드 → 열기 → MCP 대기). 아래는 그 안에서 도는 것과, 에디터를 닫은 채
빌드만 할 때 쓰는 것이다. 모두 저장소 루트에서, 절대 Windows 경로로.

```bash
# 1) 에디터 대상 빌드 (Lead의 기본 빌드). 성공하면 끝 근처에 'Result: Succeeded'.
"{{UE_ROOT}}/Engine/Build/BatchFiles/Build.bat" {{EDITOR_TARGET}} Win64 Development -Project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -WaitMutex

# 2) IDE 프로젝트 파일 다시 만들기: 모듈·소스 폴더를 추가했을 때, .sln을 쓰는 사람이 있을 때
"{{UE_ROOT}}/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe" -projectfiles -project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -game -engine

# 3) 게임 대상(에디터 아님) 빌드: 패키징 전 확인용
"{{UE_ROOT}}/Engine/Build/BatchFiles/Build.bat" {{UE_GAME_MODULE}} Win64 Development -Project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -WaitMutex
```

- `-WaitMutex`: 다른 UBT가 돌고 있으면 끝날 때까지 기다린다(동시에 두 빌드가 같은 `Intermediate`를 쓰지 않게).

- 3)의 대상 이름은 `Source/<이름>.Target.cs`의 이름이다. 게임 대상은 보통 모듈 이름과 같다. 다르면 그 파일 이름을 쓴다.

## 3. 결과 읽기

- 성공의 증거는 `Result: Succeeded` 줄 하나다. 계획 확인표의 빌드 행에는 이 줄과 명령을 증거로 적는다
  .
- 실패면 `Result: Failed`와 그 위의 ` error ` 줄들이 있다. 형식: `<파일>(<줄>): error C<번호>: <설명>`.
- 링크 오류(`LNK2019`, `LNK2001`)는 보통 다른 모듈 함수를 쓰면서 `<Module>.Build.cs`의 `PublicDependencyModuleNames`/
  `PrivateDependencyModuleNames`에 그 모듈을 넣지 않은 것이다. 함수가 있는 엔진 모듈 이름은 엔진 소스의 그 헤더가 있는
  폴더(`Engine/Source/Runtime/<Module>/`)에서 찾는다.
- 경고는 빌드를 막지 않는다. 다만 C4458/C4459(가림)는 이 프로젝트가 오류로 다루는 반복 실수다(`rules/ue-cpp.md`).

## 4. 자주 깨지는 것 (교훈 L23, 모두 작업 중 빌드를 깬 것)

`rules/ue-cpp.md` 「Build pitfalls」가 원본이다. 요약:

| 오류 | 원인 | 고치는 법 |
|---|---|---|
| C4458 / C4459 | 지역 변수가 멤버·전역을 가림 | 이름을 바꾼다 |
| C2027 / C2039 (UMG 타입) | 위젯 타입을 전방 선언만 하고 쓰기 | 그 위젯 헤더를 `.cpp`에서 include |
| `GetLifetimeReplicatedProps` 관련 C2065 / C2511 | `Net/UnrealNetwork.h` 없음, 선언과 인자 이름 다름 | include 추가, 인자 이름을 선언과 같게 |
| C2660 `TestTrue` / `TestNotNull` | 인자 하나만 줌 | (설명, 값) 두 개 |
| C1083 | 다른 엔진 버전의 헤더 경로를 추측 | `{{UE_ROOT}}/Engine/Source`에서 그 경로가 있는지 확인 |
| C3535 / C2440 | `auto*`로 `TObjectPtr` 값을 받음, 범위 for에 `{...}` 직접 | `.Get()` 또는 `T*` 명시, 원소 타입을 명시한 배열을 먼저 선언 |
| 링크 시 중복 정의 / 이상한 이름 충돌 | 유니티 빌드가 여러 `.cpp`를 합쳐 파일 범위 도우미 이름이 겹침 | 파일 고유 이름을 쓴다 |

## 5. 빌드 시간을 아끼는 법

- 작업자 여럿의 수정을 모아 **한 번** 빌드한다(`editor-lifecycle.md` §2).
- 헤더를 고치면 그 헤더를 include한 모든 `.cpp`가 다시 컴파일된다. 헤더에는 전방 선언, include는 `.cpp`에(규칙 파일).
- clangd(`lsp-clangd.md`)가 있으면 에이전트가 빌드 전에 컴파일 오류 대부분을 본다. 빌드 실패 횟수가 준다.

## 6. 빌드와 MCP

빌드는 에디터를 다시 시작하므로 MCP 세션이 끊긴다. 빌드 뒤 Lead가 첫 `list_toolsets` 호출로 다시 붙고, 실패할 때만 MCP 다시 붙이기(하네스 README)를 한다. 빌드 중에는 QA 에이전트가
일하지 않게 한다(세션이 끊겨 blocked로 끝난다).
