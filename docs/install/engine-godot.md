# Godot 4.7 설치와 (선택) MCP

> **언제 하나:** 엔진 설치와 프로젝트 만들기는 BOOTSTRAP **0.2** 멈춤(4단계 전)에서, 엔진 도구 확인은 6단계에서 한다. 전체 순서는 [`zero-state-order.md`](zero-state-order.md).

Godot(고도)는 무료 오픈 소스 게임 엔진이다. 이 키트의 Godot 값은 **4.7 계열** 기준이다
([`engines/godot/adapter.md`](../../engines/godot/adapter.md)). 먼저 [`windows-basics.md`](windows-basics.md)와
[`base-tools.md`](base-tools.md)를 끝낸다. Godot은 설치 프로그램이 없고 **압축을 풀면 바로 실행**된다.

| 이름 | 이유 | 사람 클릭 |
|---|---|---|
| Godot 4.7.2 (일반판 또는 .NET판) | 엔진 본체 | 없음 |
| .NET SDK | **C#로 만들 때만**(.NET판) | UAC |
| Node.js | 선택 MCP를 쓸 때만 | UAC |

## 1. 어느 판을 받나

| 판 | 언제 | 비고 |
|---|---|---|
| 일반판(win64) | GDScript(Godot 자체 언어)로 만들 때. **처음이면 이것** | 파일 이름 예: `Godot_v4.7.2-stable_win64.exe`(키트 어댑터 표기, 압축을 푼 뒤 이름은 `미확인`) |
| .NET판(mono_win64) | C#로 만들 때 | **.NET SDK가 따로 필요**하다(Godot 다운로드 페이지) |
| 스토어 판(Steam, itch, Epic) | 쓰지 않는다 | 스토어 판에는 .NET/C# 지원이 없다(Godot 다운로드 페이지) |

2026-11-10 기준 Godot 공식 다운로드 페이지의 최신 안정판은 **4.7.2**(2026-08-18)다. 출처: https://godotengine.org/download/windows/ .
다른 4.x에서는 명령줄 옵션 이름이 달라질 수 있다(`engines/godot/adapter.md`).

요구 사양(같은 페이지): 권장 Vulkan 1.0 호환 그래픽, 최소 OpenGL 3.3 / OpenGL ES 3.0 호환.

## 2. 내려받아 풀기

- 누가: AI. 사람은 없음. 윈도 보안 창(SmartScreen)이 뜨면 사람이 「추가 정보 → 실행」(Godot 실행 파일은 Prehensile Tales B.V.가 코드
  서명했다고 다운로드 페이지가 밝힌다).
- 명령(일반판, 위치 `C:/Tools/Godot` 예):

  ```powershell
  New-Item -ItemType Directory -Force C:/Tools/Godot | Out-Null
  Invoke-WebRequest -Uri "https://downloads.godotengine.org/?version=4.7.2&flavor=stable&slug=win64.exe.zip&platform=windows.64" -OutFile C:/Tools/Godot/godot.zip
  Expand-Archive C:/Tools/Godot/godot.zip -DestinationPath C:/Tools/Godot -Force
  Get-ChildItem C:/Tools/Godot
  ```

  주소는 Godot 다운로드 페이지의 「(Windows) Godot Engine 4.7.2」 링크 그대로다. 이 `Invoke-WebRequest` 가 그 주소의 리디렉션을 따라가
  파일을 받는지는 이번에 실행해 보지 않았다 `미확인`. 안 되면 아래 「안 되면」.
  .NET판은 `slug=mono_win64.zip` (같은 페이지).
- 확인 방법:

  ```powershell
  & "C:/Tools/Godot/Godot_v4.7.2-stable_win64.exe" --version
  ```

  기대: `4.7.2.stable.official.<해시>` 꼴 한 줄(키트 어댑터의 예상, `미확인`). 실제 파일 이름이 다르면 `Get-ChildItem` 결과의 이름을 쓴다.
  이 경로가 `{{GODOT_EXE}}` 값이다(콘솔 판 `_console.exe` 가 아니라 본 실행 파일, `engines/godot/adapter.md`).
- 안 되면:
  - 내려받기가 HTML만 받음 → 브라우저로 https://godotengine.org/download/windows/ 에서 「Godot Engine 4.7.2」를 눌러 받은 zip을
    `C:/Tools/Godot` 에 푼다(사람 클릭).
  - 실행이 막힘 → 압축 해제된 파일의 속성에서 「차단 해제」를 켠다(인터넷에서 받은 파일).
  - `--version` 이 아무것도 출력하지 않음 → 위의 본 실행 파일인지 확인한다. 콘솔 판(`_console.exe`)은 출력 방식이 다르다.

## 3. (.NET판만) .NET SDK

- 설치: https://dotnet.microsoft.com/download 에서 SDK를 받는다(Godot 다운로드 페이지가 이 주소를 알려 준다). 필요한 SDK 판 번호는 이번에
  확인하지 않았다 `미확인`(Godot 4.7 문서의 C# 요구 사항을 본다).
- 확인 방법: `dotnet --version` 이 버전 번호를 출력한다.
- 안 되면: 새 터미널. 그래도 안 되면 SDK(런타임 아님)를 받았는지 확인한다.

## 4. 첫 실행

프로젝트 만들기와 키트 설치는 [`BOOTSTRAP.md`](../../BOOTSTRAP.md)가 진행한다. 사람이 직접 Godot을 열어 볼 때: `Godot_v4.7.2-stable_win64.exe`
를 더블클릭 → 프로젝트 관리자가 뜬다. 에디터를 AI가 열고 닫는 방식은 `engines/godot/editor-lifecycle.md`.
- 확인 방법: 프로젝트 관리자(새 프로젝트, 가져오기 버튼)가 뜬다.
- 안 되면: 창이 안 뜨면 2절의 확인 명령으로 버전이 나오는지 본다. 그래픽 오류면 그래픽 드라이버를 업데이트한다(Vulkan 1.0 권장 사양, 1절).

## 5. (선택) Godot MCP

**기본은 엔진 MCP 없음**이다. Godot에는 Unreal 같은 공식 MCP가 없고, AI는 명령줄 도구(`tools/godot/*.py`)로 같은 일을 한다
(`engines/godot/mcp.md` 1절, 2026-11 조사). 사용자가 원할 때만 커뮤니티 서버 `Coding-Solo/godot-mcp`(MIT)를 **Lead 전용**으로 켠다.

- 필요: Node.js(최소 18 `미확인`) — [`base-tools.md`](base-tools.md) 5절.
- 설정 줄(`npx -y @coding-solo/godot-mcp`, 환경 변수 `GODOT_PATH`에 `{{GODOT_EXE}}`)과 규칙은 `engines/godot/mcp.md` 3~4절.
- 확인 방법: AI 도구에서 MCP 서버를 다시 붙인 뒤(하네스 README 「MCP 다시 붙이기」) MCP 목록에 `godot` 이 보이고 도구 목록이 나온다
  (예상, `미확인`).
- 안 되면: Windows에서 `npx` 가 안 뜨면 `cmd /c npx ...` 형태나 실제 `node.exe` 경로로 바꾼다(`engines/godot/mcp.md` 4절, `미확인`).
  AI 도구의 MCP 오류 로그에서 서버 시작 오류를 읽는다.

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| 최신 안정판 4.7.2(2026-08-18), 판·요구 사양·서명, 다운로드 링크 | https://godotengine.org/download/windows/ | 페이지 확인(2026-11-10) |
| 압축 풀면 바로 실행(설치 없음) | 같은 페이지 「Instructions」 | 페이지 확인 |
| 공식 MCP 없음, 커뮤니티 서버 설정 | `engines/godot/mcp.md`(2026-11) | 키트 조사. 서버 동작 `미확인` |
| `Invoke-WebRequest` 로 받기, 압축 해제 뒤 파일 이름, .NET SDK 판 | | `미확인` |
