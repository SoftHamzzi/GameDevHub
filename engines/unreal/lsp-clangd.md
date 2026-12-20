# clangd로 UE C++ 언어 서버 켜기

하네스의 LSP 도구가 C++에 clangd를 쓰면, 에이전트가 정의·참조를 정확히 찾고 고친 뒤 컴파일 오류를 **빌드 전에** 본다.
UE 프로젝트는 빌드가 Lead 몫이라(교훈 L21) 작업자가 빌드로 확인할 수 없으므로 효과가 크다. 예시 프로젝트에서 2026-11-08 시험
설치하고 유지하기로 했다(`tern/06_중복_점검과_플러그인.md` 5장, 교훈 L24).

비용: 첫 색인 약 7분(`-j=4`, CPU 4코어), 최대 메모리 2.5 GB, 색인 캐시 약 8 MB. 색인이 있으면 다시
켤 때 약 3초·최대 940 MB. 10분 쉬면 꺼진다.

## 1. clangd 설치 (zip, WinGet 아님)

1. https://github.com/clangd/clangd/releases 에서 최신 `clangd-windows-<버전>.zip`을 받는다.
2. 압축을 푼다. 예: `C:/Tools/clangd/clangd_<버전>/bin/clangd.exe`. 이 경로가 `{{LSP_EXE}}`다(슬래시 `/`).
3. 확인: `"<경로>/clangd.exe" --version` → `clangd version <버전>`.

WinGet으로 설치하지 않는 이유(교훈 L15): WinGet은 실행 파일 링크를 만드는데, Tern 안의 PowerShell은 그 링크를 따라가지
못해 실행이 실패한다(예시 프로젝트에서 하네스 이슈 #15395, `wontfix`, 하네스 제한 기록). 실제 exe 경로를 쓴다.

## 2. 컴파일 DB 만들기 (`compile_commands.json`)

clangd는 파일마다 컴파일 옵션이 필요하다. UBT가 만든다. 빌드는 하지 않고 약 3초 걸린다. **Lead가** 저장소 루트에서:

```bash
"{{UE_ROOT}}/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe" -mode=GenerateClangDatabase \
  -project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" {{EDITOR_TARGET}} Win64 Development \
  -Compiler={{VS_COMPILER}} -OutputDir="{{PROJECT_ROOT}}"
```

- 예시 프로젝트에서 같은 명령을 엔진 동봉 dotnet으로 돌렸다:
  `"{{UE_ROOT}}/Engine/Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe" "{{UE_ROOT}}/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll" -mode=...`
  (UE 5.8의 dotnet 폴더 이름이 `10.0`. 엔진 버전마다 다르니 그 폴더를 열어 본다). `UnrealBuildTool.exe`는 같은 dll의 실행
  파일 포장이다.
- `-Compiler=`가 꼭 필요하다: 이 모드는 기본 컴파일러를 Clang으로 잡는다. 설치된 Visual Studio 이름을 준다(예시 프로젝트에서 PC는
  VS 18 → `VisualStudio2026`. `VisualStudio2022`는 실패했다).
- 기대: 저장소 루트에 `compile_commands.json`. 항목 수 ≈ 게임 모듈 `.cpp` 수 + 생성 파일 몇 개.
- 각 항목은 `cl.exe @<...>.rsp` 형태라 `Intermediate/`의 rsp 파일이 있어야 한다. 한 번도 빌드하지 않았거나 `Intermediate/`를
  지웠으면 먼저 빌드한다.
- **다시 만들 때:** `.cpp`를 추가·삭제했을 때, 모듈 의존성을 바꿨을 때, `Intermediate/`를 지웠을 때. 새 `.cpp`를 만든 작업
  묶음을 빌드한 뒤 Lead가 같이 돌린다. `미확인`(추정): DB 생성이 rsp 파일을 다시 써서 다음 에디터 빌드가 프로젝트 `.cpp`를
  다시 컴파일할 수 있다.

## 3. `.clangd` (저장소 루트)

```yaml
CompileFlags:
  Add: [-U_MSVC_TRADITIONAL, -fms-compatibility-version={{MSVC_COMPAT_VERSION}}]
```

왜 이 두 줄인가(교훈 L24, 하네스 제한 기록): 이것이 없으면 UE 파일마다 수십 개의 **가짜 오류**가 났다.

1. clang-cl이 `_MSVC_TRADITIONAL=1`을 정의해 UE `PreprocessorHelpers.h`가 옛 전처리기 경로로 가서 깨진다
   (`UE_PRIVATE_APPEND_VA_ARG_COUNT` 토큰 붙이기 오류). 그 뒤 `UCLASS` 상속이 깨지고 `GetOwner` 등 가짜 오류가 연쇄로 난다.
   `-U_MSVC_TRADITIONAL`이 그 정의를 지운다.
2. clangd가 MSVC 버전을 19.33으로 잡아 UE의 "MSVC 14.38 이상" `static_assert`에 걸린다. `-fms-compatibility-version`에 설치된
   `cl.exe` 버전을 준다(VS 개발자 명령창에서 `cl` 첫 줄 `Version 19.xx.…`의 `19.xx`).

결과: 두 파일을 `clangd --check`로 봤을 때 컴파일 오류 0.

쓰지 않는 include 경고가 시끄러우면 `.clangd`에 `Diagnostics: { UnusedIncludes: None }`을 더한다.

## 4. 하네스 LSP 설정에 등록

`adapter.md`의 `LSP_BLOCK`이 하네스 LSP 설정 틀에 들어간 결과(예: 서버 목록 `servers`와 쉬는 시간을 가진 틀, `harness/README.md` §5.1):

```json
{
  "servers": {
    "clangd": {
      "command": "C:/Tools/clangd/clangd_23.1.0/bin/clangd.exe",
      "args": ["--background-index", "-j=4", "--header-insertion=never"]
    }
  },
  "idleTimeoutMs": 600000
}
```

| 값 | 이유 |
|---|---|
| `--background-index` | 프로젝트 전체 색인. 다른 파일의 참조까지 찾는다 |
| `-j=4` | 기본(코어 수, 예 12)이면 색인 메모리가 수 GB를 넘을 수 있다 |
| `--header-insertion=never` | clangd가 자동으로 include를 넣지 않게. 헤더 규칙(전방 선언)은 `rules/ue-cpp.md`가 정한다 |
| `--clang-tidy` 없음 | 흔한 clangd 기본 설정에 있지만 `.clang-tidy` 설정이 없고, 켜면 진단마다 UE 코드 잡음이 붙는다 |
| `idleTimeoutMs: 600000` | 10분 쉬면 꺼서 메모리를 돌려준다 |
| `lsp.diagnosticsOnEdit` 안 켬 | 편집마다 진단을 받으면 느려진다. 원본 프로젝트의 선택을 기본값으로 둔 것이고, 새 프로젝트 사용자가 켜도 된다 |

## 5. 확인

1. AI 도구를 다시 시작한다(LSP 설정은 시작 때 읽는다).
2. 정의 찾기를 시험한다. 게임 모듈의 함수 하나를 골라:
   explorer 에이전트(또는 하네스 README 「LSP」의 한 번 실행 명령)에게:
   ```text
   Use the LSP tool to find the definition and all references of <Namespace>::<Function> in this repo. List file:line.
   ```
   기대: 정의 줄과 참조 줄이 나오고, `grep -rn "<Function>" {{UE_PROJECT_DIR}}/Source`의 결과와 같다. 첫 실행은 색인 때문에
   몇 분 걸릴 수 있다.
3. 가짜 오류 확인: `"{{LSP_EXE}}" --check="{{UE_PROJECT_DIR}}/Source/{{UE_GAME_MODULE}}/<큰 파일>.cpp"` 끝의 오류 수가 0(clangd 자체
   리팩터링 시험 실패 몇 건은 무시. 컴파일 오류 줄 `[...] error:`만 본다).

실패 처리:

| 증상 | 처리 |
|---|---|
| `UE_PRIVATE_APPEND_VA_ARG_COUNT`, `UCLASS` 연쇄 오류 | `.clangd`가 저장소 루트에 있는지, 첫 줄 들여쓰기(YAML) |
| `static_assert ... MSVC` | `{{MSVC_COMPAT_VERSION}}`이 설치된 `cl` 버전과 같은지 |
| `compile_commands.json`이 없다 / 파일이 "no compile command" | §2를 다시. 새 `.cpp`면 DB 재생성 |
| `.rsp` 파일 없음 | 한 번 빌드(`{{LEAD_BUILD_CMD}}`) 뒤 DB 재생성 |
| AI 도구가 clangd를 못 띄움 | `{{LSP_EXE}}`가 WinGet 링크가 아닌 실제 exe인지(교훈 L15), 경로 슬래시 |

## 6. 저장소에 넣을 것

- `compile_commands.json`, `.cache/`: **넣지 않는다**(이 PC의 절대 경로가 박혀 있다). `adapter.md`의 gitignore 블록에 있다.
- `.clangd`: 넣어도 된다(경로 없음). 다만 `{{MSVC_COMPAT_VERSION}}`은 PC마다 다를 수 있다.
- 하네스 LSP 설정 파일: clangd 경로가 기계 경로다. 넣을지는 사용자가 정한다. 넣지 않으면 `.gitignore`에
  그 파일을 더하고, 각 PC에서 만든다.
