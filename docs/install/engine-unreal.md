# Unreal Engine 5.8 설치와 MCP 연결

Unreal Engine(언리얼 엔진, 줄여서 UE)은 Epic Games의 게임 엔진이다. 이 키트의 Unreal 값(버전, 경로, 도구)은 UE 5.8 기준이다
([`engines/unreal/adapter.md`](../../engines/unreal/adapter.md)). 먼저 [`windows-basics.md`](windows-basics.md)와
[`base-tools.md`](base-tools.md)(Git, Git LFS, Python, uv)를 끝낸다.

필요한 것 한눈에:

| 이름 | 이유 | 사람 클릭 |
|---|---|---|
| Epic 계정과 Epic Games Launcher | 엔진을 받는 프로그램 | 계정 만들기·로그인·EULA(사람) |
| Unreal Engine 5.8 | 엔진 본체 | 런처에서 설치 버튼(사람 또는 AI가 안내) |
| Visual Studio 2026(또는 2022) + C++ 작업 부하 | C++ 코드 컴파일러 | UAC, 필요하면 설치 창 선택 |
| `ModelContextProtocol` 플러그인 | AI가 열린 에디터를 보게 하는 연결(Experimental) | 없음(AI가 켬) |

컴퓨터 사양(UE 5.8 문서): 권장 Windows 11, 4코어 2.5 GHz 이상, 메모리 32 GB, 그래픽 메모리 8 GB 이상, DirectX 12 그래픽카드.
출처: https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine (2026-11-10 읽음).

## 1. Epic Games Launcher 설치와 로그인

- 누가: AI(설치), **사람(계정 만들기, 로그인, EULA 동의, CAPTCHA, 2단계 인증)**
- 설치:

  ```powershell
  winget install -e --id EpicGames.EpicGamesLauncher
  ```

  패키지 ID: https://winstall.app/apps/EpicGames.EpicGamesLauncher (2026-11-10, 최신 1.3.210.0). 공식 다운로드 쪽:
  https://epicgames.com/download
- 사람이 할 일: 런처를 열고 Epic 계정으로 로그인한다(계정이 없으면 만든다). 약관(EULA)이 나오면 읽고 동의한다. 메일·2단계 인증 코드는
  사람이 입력한다.
- 확인 방법: 런처 왼쪽에 「Unreal Engine」 탭이 보이고, 계정 이름이 왼쪽 아래에 보인다.
- 안 되면:
  - 로그인 창이 안 열림 → 방화벽·VPN을 끄고 런처를 다시 시작한다.
  - 설치 중 UAC → 「예」(`windows-basics.md` 4절).
  - winget이 실패하면 https://epicgames.com/download 에서 설치 파일을 받아 실행한다.

## 2. Unreal Engine 5.8 설치

- 누가: **사람이 런처에서 버튼을 누른다**(런처 화면을 AI가 조종하지 않는다. 필요하면 [`computer-use.md`](computer-use.md)).
- 할 일: 런처 → 「Unreal Engine」 탭 → 「라이브러리(Library)」 → 엔진 버전 추가(+) 또는 「설치(Install)」 → 버전 **5.8.x** 를 고른다 →
  설치 위치를 정한다(짧은 영어 경로 권장. 기본은 `C:\Program Files\Epic Games\UE_5.8`) → 설치. 이 화면의 정확한 버튼 이름은
  런처 판마다 다르다 `미확인`(이번 조사에서 런처를 열어 보지 않았다).
- 디스크: 런처가 설치 전에 크기를 보여 준다. 수십 GB다 `미확인`(정확한 값을 읽지 못했다).
- 확인 방법(AI):

  ```powershell
  Test-Path "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
  ```

  기대: `True`. 경로는 설치 위치에 따라 다르다. 이 값을 `{{UE_ROOT}}` 로 쓴다(`engines/unreal/adapter.md`).
- 안 되면:
  - 설치가 중간에 멈춤 → 런처의 다운로드 목록에서 「재개」. 디스크 여유를 확인한다.
  - 다른 위치에 설치됨 → 런처 라이브러리의 엔진 칸의 점 세 개 메뉴 → 「폴더 열기」 `미확인`, 또는 AI가
    `Get-ChildItem "C:\Program Files\Epic Games"` 로 찾는다.

### 5.8과 문서 판

Epic 문서 사이트는 주소 그대로 열면 최신 판(이 조사 때 5.9) 문서를 보여 준다. UE 5.8 내용을 볼 때는 문서 주소 끝에 `?application_version=5.8`
을 붙이거나 화면 위쪽의 판 선택을 5.8로 한다. 이 키트의 도구 이름과 값은 5.8에서 확인한 것이다(`engines/unreal/mcp.md` 머리말).

## 3. Visual Studio와 C++ 작업 부하

C++ 프로젝트를 쓰려면 Microsoft Visual Studio의 C++ 컴파일러가 필요하다. 블루프린트만 쓸 계획이어도 이 키트의 Unreal 설정(빌드
스크립트, C++ 시험)은 C++ 프로젝트를 전제한다.

판 호환(UE 5.8 문서, 2026-11-10 읽음,
https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine ):

| UE 5.8 | Visual Studio 2022 | Visual Studio 2026 |
|---|---|---|
| 지원 | 17.14 이상 | 18.0 이상. 문서가 「일반 개발에는 VS 2026을 쓰라」고 적는다 |

같은 문서의 최소·권장 소프트웨어: MSVC 최소 14.38 / 권장 14.50, Windows SDK 최소 10.0.22621.0 / 권장 10.0.26100 이상,
LLVM 최소 18.1.8 / 권장 20.1.8, VS 2026은 .NET 10.0.

이 키트의 값: `{{VS_COMPILER}}` = `VisualStudio2026`(`engines/unreal/adapter.md`). VS 2022를 쓰면 `VisualStudio2022` 로 바꾼다.

- 누가: AI(설치 명령), **사람(UAC, 설치 창에서 작업 부하 선택이 필요할 때)**
- 설치(Community 판, 개인·소규모는 무료이나 라이선스 조건은 Microsoft 약관을 확인한다 `미확인`):

  ```powershell
  winget install -e --id Microsoft.VisualStudio.Community
  ```

  패키지 ID: https://winstall.app/apps/Microsoft.VisualStudio.Community (「Visual Studio Community 2026」, 2026-11-10, 18.11.3).
- 사람이 할 일(Visual Studio Installer 창이 뜨면): 「워크로드(Workloads)」 탭에서 Epic 문서가 요구한 것을 켠다:
  - 「데스크톱 및 모바일」 아래: **.NET 데스크톱 개발**, **C++를 사용한 데스크톱 개발**, **.NET Multi-platform App UI 개발**
  - 「게임」 아래: **C++를 사용한 게임 개발**. 이것을 펼쳐 오른쪽 「설치 세부 정보」에서 **C++ 프로파일링 도구**,
    **C++ AddressSanitizer**, **Windows 10 또는 11 SDK(10.0.18362 이상)**, **Unreal Engine 설치 관리자** 를 켠다.
  - 「설치」를 누르고 끝날 때까지 기다린다(수 GB, 수십 분).
  - 이미 Visual Studio가 있다면: Visual Studio Installer → 최신 판 옆 「수정(Modify)」 → 위 항목을 켠다.
- AI가 명령으로 할 때: `winget install ... --override "--add <워크로드 ID> ..."` 형식이 가능하지만 이 키트가 워크로드 ID를 확인하지 못했다
  `미확인`. 확인 전에는 위 설치 창 선택을 쓴다.
- 확인 방법: Visual Studio Installer에서 설치된 판 옆에 위 워크로드 이름이 체크돼 있다. 또는 첫 빌드가 통과한다
  (`engines/unreal/build.md`).
- 안 되면:
  - 첫 Unreal C++ 프로젝트를 Visual Studio에서 열었을 때 솔루션 탐색기에 「구성 요소 누락」 경고가 뜨면 「설치」를 누른다
    (같은 Epic 문서).
  - 빌드가 `MSVC`·`Windows SDK` 버전 오류 → 위 최소 버전 표와 비교해 Installer에서 해당 구성 요소를 최신으로 맞춘다.
  - 디스크 부족 → 설치 위치를 다른 드라이브로(Installer 설정).

## 4. 프로젝트 만들기 (사람이 한다)

엔진 프로젝트는 **사람이** 만든다. 시점은 BOOTSTRAP **0.2 「엔진 프로젝트」 멈춤**(프로젝트에 키트를 설치하는 4단계 **전**)이다. AI가 이 멈춤에서
「Unreal 프로젝트를 만들어 주세요」라고 말하면 다음을 한다([`BOOTSTRAP.md`](../../BOOTSTRAP.md) 0.2 표). Lead(AI)는 에디터를 시작하지 않는다.

- 누가: **사람**(에디터의 새 프로젝트 마법사)
- 할 일: Epic Games Launcher → 「Unreal Engine」 → 5.8 엔진 「실행(Launch)」 → 프로젝트 브라우저에서 「게임」 → 「빈 프로젝트」 → **프로젝트 기본값에서
  「C++」** 를 고르고(블루프린트가 아님), 이름은 영어·숫자만, 위치는 짧은 영어 경로 → 만들기. 첫 열기는 셰이더 컴파일로 수십 분까지 걸릴 수 있다
  (`engines/unreal/mcp.md` 실패 표가 420초 상한을 둔다). 만든 뒤 AI에게 「만들었어요, 폴더는 …」라고 말한다. 마법사 화면의 정확한 글자는 5.8에서 열어
  보지 않았다 `미확인`.
- 확인 방법: 프로젝트 폴더에 `<이름>.uproject` 가 있고 `Source/<모듈>/` 폴더가 있다(C++ 프로젝트). AI가 두 경로를 확인한다.
- 안 되면: 「Visual Studio가 필요합니다」 비슷한 창이 뜨면 3절을 마치지 않은 것이다. 열 때 모듈 컴파일 오류가 나면 3절의 버전 표를 본다.
  `Source/` 가 없으면 블루프린트 프로젝트로 만든 것이다. C++ 프로젝트로 다시 만든다.

## 5. ModelContextProtocol 플러그인과 포트

AI가 열린 에디터를 보고(액터, 에셋), 자동 시험을 돌리고, 화면을 찍는 통로다. Epic 공식 플러그인이고 **Experimental**(실험 단계)이다.
이 키트는 UE 5.8 설치 폴더에서 직접 확인했다(`engines/unreal/mcp.md` 1절, 2026-11-08). 공식 API 색인:
https://dev.epicgames.com/documentation/en-us/unreal-engine/API/PluginIndex/ModelContextProtocol

| 항목 | 값 |
|---|---|
| 플러그인 위치 | `Engine/Plugins/Experimental/ModelContextProtocol` (UE 5.8 설치 폴더) |
| 켜는 방법 | `.uproject` 의 `"Plugins"` 에 `ModelContextProtocol`, `AllToolsets` 를 `"Enabled": true` 로 넣는다 |
| 서버 주소 | `http://127.0.0.1:8000/mcp` (로컬, 인증 없음) |
| 포트 바꾸기 | 에디터 명령줄 `-ModelContextProtocolPort=<n>` 와 루트 `.mcp.json` 을 함께 |
| 자동 시작 | 설정 `bAutoStartServer` 기본은 꺼짐. 빌드 스크립트가 에디터를 `-ModelContextProtocolStartServer` 로 켠다 |

- 누가: AI(BOOTSTRAP 6~7단계: `.uproject` 편집, `.mcp.json` 작성, 에디터 빌드·시작. 정확한 단계 번호는 `engines/unreal/adapter.md`). **에디터 시작·종료·다시 빌드는 Lead만** 한다
  (하위 에이전트는 하지 않는다, 키트 규칙).
- 사람이 할 일: AI 도구에서 MCP 서버를 다시 붙이라는 안내가 나오면 따른다(하네스 README 「MCP 다시 붙이기」). 예: omp는 `/mcp reload`.
- 확인 방법: 에디터가 뜬 뒤 `list_toolsets` 호출 결과에 `AutomationTestToolset.AutomationTestToolset`,
  `EditorToolset.EditorAppToolset`, `ConfigSettingsToolset.ConfigSettingsToolset`, `SlateInspectorToolset.SlateInspectorToolset`
  이 있다(`engines/unreal/mcp.md` 5절). 포트만 볼 때: `Test-NetConnection 127.0.0.1 -Port 8000` → `TcpTestSucceeded : True`.
- 안 되면: `engines/unreal/mcp.md` 2절 「실패 처리」 표가 증상별로 있다(포트 8000 안 열림, `/mcp reload` 뒤 서버 없음, 세션 끊김).
  포트 8000을 다른 프로그램이 쓰면 `netstat -ano | findstr :8000` 로 주인을 찾는다.

## 6. (선택) Epic의 Claude Code 플러그인

Epic이 낸 「에디터를 MCP로 조종하는 방법」 스킬 묶음이다(MIT, Claude Code 전용). **기본으로 설치하지 않는다.** 원하는 사람만 깐다.
키트는 이미 5절의 MCP 연결을 하고 있으므로 이 플러그인은 연결이 아니라 **사용 설명 글**만 더한다. 근거, 키트 규칙과 부딪히는 문장, 다른 도구에서 글만 쓰는 법:
[`engines/unreal/epic-skills.md`](../../engines/unreal/epic-skills.md).

- 누가: AI(설치 명령은 사용자가 원할 때만 실행), 사람(원할지 정한다)
- 대상: Claude Code만. Codex, omp, Mixdog에서는 설치하지 않는다.
- 설치: Claude Code 안에서 `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official`. 마켓이 없다고 하면 먼저
  `/plugin marketplace add anthropics/claude-plugins-official`.
- **하지 말 것**: 에디터 콘솔의 `ModelContextProtocol.GenerateClientConfig ClaudeCode`. README가 권하지만, 키트의 루트 `.mcp.json`을 덮어써 소리 도구(`agent-audio`)
  항목이 사라진다. 키트 `.mcp.json`을 그대로 쓴다.
- Windows: 세션 시작 훅이 `bash`를 요구한다(Git Bash 또는 WSL). 새 터미널에서 `where bash`가 경로를 내면 훅이 돌고, 없으면 훅만 안 돈다(MCP 도구와 스킬은 그대로, README).
  키트가 까는 Git for Windows가 `bash`를 PATH에 넣는지는 확인하지 못했다 `미확인`.
- 확인 방법: `/plugin`의 Installed 탭에 플러그인이 있고, `/mcp`에 키트의 `unreal-mcp`가 그대로 있다. 설치해 보지 않았다 `미확인`.
- 안 되면: 마켓 오류면 사용자에게 오류 문장을 알리고 플러그인 없이 진행한다(키트는 이것이 없어도 동작한다).

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| UE 5.8 ↔ VS 2022 17.14+ / VS 2026 18.0+, MSVC·SDK 최소 | UE 5.8 문서(위 주소) 2026-11-10 | 문서 확인 |
| 필요한 VS 작업 부하와 구성 요소 | 같은 문서 | 문서 확인. 이 PC에서 설치해 보지 않음 |
| 하드웨어 권장 | UE 5.8 하드웨어 문서 | 문서 확인 |
| MCP 플러그인 위치·포트 8000·플래그 | `engines/unreal/mcp.md`(UE 5.8 설치 폴더, 예시 프로젝트에서 실사용) | 키트가 직접 확인(2026-11-08) |
| Epic 런처 winget ID | winstall.app 2026-11-10 | 목록 확인 |
| 런처 버튼 이름, 엔진 설치 용량, VS 워크로드 ID | | `미확인` |
| Epic Claude Code 플러그인(MIT, 설치 명령, 훅의 bash 요구, `.mcp.json` 없음) | https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin README (2026-11-10 읽음) | 문서 확인. 설치해 보지 않음 `미확인` |
