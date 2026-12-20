# Windows 기본기: 터미널, PowerShell, winget, UAC, PATH

이 문서는 다른 설치 문서가 쓰는 낱말을 한 번에 설명한다. 이미 아는 사람은 건너뛰어도 된다. 다른 문서는 이 문서가 설명한
것만 안다고 가정한다.

## 1. 낱말 풀이

| 낱말 | 뜻 | 이 키트에서 |
|---|---|---|
| 터미널 | 글자로 명령을 입력하는 창. 마우스 대신 `명령 + Enter` 로 프로그램을 설치하고 실행한다 | AI 도구가 이 창 안에서 돌고, AI도 같은 창 방식으로 프로그램을 설치한다 |
| PowerShell | Windows에 들어 있는 터미널용 프로그램(셸). 이 키트의 명령은 PowerShell 기준이다 | 아래 2절에서 연다 |
| `winget` | Windows의 프로그램 설치 도구. 명령 한 줄로 설치한다. 정식 이름 Windows Package Manager | Git, Python 등을 설치한다 |
| UAC | 설치할 때 뜨는 파란 또는 노란 「이 앱이 장치를 변경하도록 허용하시겠습니까?」 창 | **사람이 「예」를 눌러야 한다.** AI는 대신 누를 수 없다 |
| PATH | 터미널이 프로그램을 찾는 폴더 목록. 목록에 없으면 설치해도 「명령을 찾을 수 없음」이 나온다 | 설치 뒤 **새 터미널**을 열어야 목록이 갱신된다 |
| 환경 변수 | 프로그램이 읽는 이름 붙은 설정값(`PATH`, `BLENDER_EXE` 등) | 비밀 값(API 키)은 파일이 아니라 환경 변수에만 둔다 |
| 관리자 권한 | 시스템 전체를 바꿀 수 있는 권한. UAC 「예」가 이것을 준다 | 평소 터미널은 일반 권한으로 연다. 필요할 때만 UAC가 뜬다 |
| LFS | Git Large File Storage. 큰 파일(모델, 텍스처)을 Git에 맞게 다루는 부가 기능 | 엔진 프로젝트에 필요하다. [`base-tools.md`](base-tools.md) 2절 |

## 2. PowerShell 열기

1. 키보드 Windows 키를 누르고 `powershell` 을 입력한다.
2. 「Windows PowerShell」(또는 「터미널」)을 클릭한다. 관리자 권한으로 열지 않는다(UAC가 필요할 때만 알아서 묻는다).
3. 검은색 또는 파란색 창이 뜨고 `PS <home>>` 같은 줄이 보이면 된다. 이 줄이 「명령을 기다리는 자리」다.

- 확인 방법: 아래 명령을 입력하고 Enter를 누르면 버전 번호가 한 줄 나온다.

  ```powershell
  $PSVersionTable.PSVersion
  ```

- 안 되면: 시작 메뉴에서 안 보이면 Windows 키 + R → `powershell` → Enter. 그래도 없으면 PC가 회사·학교 관리 PC라 막혀
  있을 수 있다. 그때는 관리자(IT 담당)에게 PowerShell 사용 가능 여부를 묻는다.

복사해서 붙여 넣기: 창 안에서 마우스 오른쪽 클릭이 붙여 넣기다(Ctrl+V도 대부분 된다). 줄 끝의 Enter를 눌러야 실행된다.

## 3. `winget` 확인

`winget` 은 Windows 11, 최근 Windows 10, Windows Server 2025에 「앱 설치 관리자(App Installer)」의 일부로 들어 있다.
Windows 10은 1809(빌드 17763) 이상이어야 한다. 출처: Microsoft
https://learn.microsoft.com/en-us/windows/package-manager/winget/ (2026-11-10 읽음).

```powershell
winget --version
```

- 확인 방법: `v1.x.x` 같은 버전이 한 줄 나온다(어떤 번호든 된다).
- 안 되면:
  - `winget` 을 인식할 수 없다고 나오면, Windows에 처음 로그인한 직후라 아직 등록이 안 됐을 수 있다. 같은 문서가 알려 주는
    등록 명령을 PowerShell에서 한 번 실행한다:
    `Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe` 그래도 안 되면
    Microsoft Store에서 「앱 설치 관리자」를 설치하거나 https://apps.microsoft.com/detail/9nblggh4nns1 에서 받는다.
  - 처음 `winget` 을 쓰면 약관 동의를 묻는다. `Y` 를 입력하고 Enter. 이 동의는 사람이 한다.

winget 명령 모양(이 키트 문서 전체에서 같다):

```powershell
winget install -e --id <패키지ID>
```

`-e` 는 정확히 그 ID만, `--id` 는 패키지 이름이다. 설치 중에 UAC 창이 뜨면 「예」를 누른다.

## 4. UAC(설치 허가 창)

- 설치 프로그램이 시스템 폴더를 바꿀 때 화면이 어두워지며 창이 뜬다. 게시자 이름(Microsoft, Git, Python Software Foundation 등)이
  기대한 것과 맞는지 보고 「예」를 누른다.
- 확인 방법: 창이 사라지고 터미널에 「성공적으로 설치되었습니다」 비슷한 문장이 나온다.
- 안 되면: 창이 안 보이면 작업 표시줄에서 깜빡이는 방패 아이콘을 눌러 본다. 몇 분 안에 누르지 않으면 설치가 실패하니
  그 명령을 다시 실행한다. 「아니오」를 눌렀다면 같은 명령을 다시 실행한다.
- 관리자 비밀번호를 묻는 창이 나오면 PC 주인 계정의 비밀번호를 사람이 입력한다. AI에게 비밀번호를 알려 주지 않는다.

## 5. PATH와 「새 터미널」

프로그램을 설치한 직후 같은 터미널에서 새 명령이 안 먹는 것이 가장 흔한 문제다. 터미널은 열릴 때의 PATH 목록을 그대로
들고 있기 때문이다.

- 해결: 터미널 창을 닫고 새로 연다. AI 도구도 닫았다가 다시 연다(AI 도구가 시작될 때의 PATH를 쓴다).
- 확인 방법: 설치한 프로그램의 버전 명령(예: `git --version`)이 버전을 출력한다.
- 안 되면: 새 터미널에서도 안 되면 PATH에 그 프로그램 폴더가 없다. 해당 문서의 「안 되면」이 폴더 위치를 알려 준다.
  PATH 편집은 설정 → 시스템 → 정보 → 고급 시스템 설정 → 환경 변수 → 사용자 변수 `Path` 에서 하지만, 이 키트에서는
  AI에게 맡기고 사람은 하지 않는 것을 권한다(잘못 지우면 다른 프로그램이 안 켜진다).

현재 PATH에서 프로그램을 찾는 명령:

```powershell
Get-Command git
```

찾으면 경로가 나오고, 못 찾으면 빨간 오류가 나온다.

## 5.1 환경 변수 영구 등록(사용자 범위)

```powershell
[Environment]::SetEnvironmentVariable("이름", "값", "User")
```

새 터미널부터 보인다. 비밀 값(키, 토큰)은 사람이 자기 창에서 직접 입력한다. 채팅에 붙여 넣지 않는다.

## 6. 인터넷 스크립트 설치 줄(`irm ... | iex`)

일부 도구(uv, Unity CLI, omp)는 `irm <주소> | iex` 한 줄로 설치한다. 뜻: 그 주소의 설치 스크립트를 내려받아(`irm`) 바로
실행한다(`iex`). 공식 사이트의 주소일 때만 쓴다. 이 키트 문서에 적힌 주소만 쓰고, 다른 사람이 보낸 주소는 쓰지 않는다.
먼저 내용을 보고 싶으면 `irm <주소> | more`.

- 안 되면: 「이 시스템에서 스크립트를 실행할 수 없습니다」(실행 정책) 오류가 나면, 각 도구 문서의 명령처럼
  `powershell -ExecutionPolicy ByPass -c "..."` 형태로 그 한 번만 허용해서 실행한다(uv 공식 문서 방식, `base-tools.md`).

## 7. 경로는 짧고 영어로

- 키트와 프로젝트는 `C:/Tools/GameDevHub`, `C:/Work/MyGame` 처럼 **짧고 영어/숫자만** 있는 경로에 둔다. 한글·공백·아주
  긴 경로는 일부 도구(특히 Unreal 빌드)에서 문제를 만든다(Windows 경로 길이 제한 260자: Python 문서
  https://docs.python.org/3.12/using/windows.html 「Removing the MAX_PATH Limitation」).
- 바탕 화면, 문서 폴더(OneDrive가 동기화하는 곳)는 피한다. 동기화가 큰 파일을 잠가서 빌드가 실패할 수 있다.

## 8. 디스크 여유 공간

미리 비워 둘 곳(대략. 정확한 값은 각 문서):

| 하는 일 | 필요한 디스크 |
|---|---|
| 기본 도구(Git, Python, uv) | 수 GB |
| 엔진 | Unreal 수십 GB `미확인`(런처가 설치 전에 크기를 보여 준다), Unity·Godot은 그보다 작다 `미확인` |
| Blender | 수 GB |
| agent-audio(소리) | **25 GB 이상 권장**, 모델만 약 7.36 GB(agent-audio 문서) |

C 드라이브가 부족하면 엔진·모델은 다른 드라이브에 둘 수 있다(`AGENT_AUDIO_HOME` 환경 변수 등, 각 문서).

## 확인 상태

- 2절 PowerShell 열기, 4절 UAC 설명: 일반 Windows 동작. 이 키트가 별도로 시험하지 않았다(미확인이 아니라 표준 동작).
- 3절 `winget`: Microsoft 문서 인용. 실제 빈 PC에서 `winget` 등록 명령을 돌려 보지 않았다 `미확인`.
