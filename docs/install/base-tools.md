# 기본 도구: Git, Git LFS, Python 3.12, uv, (필요할 때만) Node, ffmpeg

먼저 [`windows-basics.md`](windows-basics.md)의 터미널, `winget`, UAC, PATH 설명을 읽었다고 가정한다. 이 문서의 명령은
PowerShell에서 실행한다. AI 도구가 이미 돌고 있다면 AI가 이 명령을 대신 실행하고, 사람은 UAC 「예」만 누른다.

설치 순서: Git → Git LFS → Python 3.12 → uv → (Node, ffmpeg는 해당할 때만).

## 1. Git (Git Bash 포함)

Git은 파일의 변경 기록을 남기는 도구다. Windows용 Git에는 **Git Bash**(리눅스 같은 명령을 쓰는 터미널)가 들어 있고, AI 도구
일부가 이것을 셸로 쓴다(`harness/omp/README.md` 「준비물」의 `GIT_BASH` 값). 키트 자체는 zip이라 Git 없이 받지만, 엔진
프로젝트와 AI 작업 기록에 Git이 필요하다.

- 누가: AI(설치), 사람(UAC 「예」)
- 설치:

  ```powershell
  winget install -e --id Git.Git
  ```

  패키지 ID `Git.Git`: https://winstall.app/apps/Git.Git (2026-11-10 읽음, 그때 최신 2.56.0.4).
- 확인 방법: **새 터미널**을 열고

  ```powershell
  git --version
  Test-Path "C:\Program Files\Git\bin\bash.exe"
  ```

  기대: `git version 2.x.x...` 한 줄, 그리고 `True`.
- 안 되면:
  - `git` 을 인식할 수 없음 → 터미널을 닫고 새로 연다(PATH 갱신). 그래도 안 되면 `Get-Command git` 이 아무것도 안 주는지 확인하고
    `winget install -e --id Git.Git` 를 다시 실행한다.
  - `Test-Path` 가 `False` → Git이 다른 위치에 설치됐다. `where.exe git` 으로 경로를 찾고 그 폴더의 `..\bin\bash.exe` 를
    `GIT_BASH` 값으로 쓴다(AI가 한다).
  - 설치 중 질문이 많이 나오면 기본값(Next)을 모두 받아들여도 된다.
- (선택) 커밋에 쓸 이름과 메일은 사람이 정한다. AI는 대신 정하지 않는다:

  ```powershell
  git config --global user.name "<이름>"
  git config --global user.email "<메일>"
  ```

  이 키트의 규칙: 커밋, 푸시, PR은 사용자가 요청할 때만 한다.
  - 확인 방법: 아래 두 줄이 방금 넣은 이름과 메일을 한 줄씩 그대로 출력한다.

    ```powershell
    git config --global user.name
    git config --global user.email
    ```

  - 안 되면: 아무것도 출력되지 않으면 위 설정 명령이 실패했거나 따옴표가 빠진 것이다. 이름에 공백이 있으면 따옴표로 감싸 다시 실행한다.
    설정을 건너뛰면 사용자가 커밋을 요청하는 때 Git이 「Please tell me who you are」 오류를 낸다. 그때 이 두 줄을 한다(일반 Git 동작, 이 키트가 시험하지 않았다 `미확인`).

## 2. Git LFS (큰 파일용)

게임 프로젝트는 모델, 텍스처, 소리처럼 큰 파일이 많아서 Git만으로는 저장소가 부풀어 오른다. Git LFS가 큰 파일을 따로 보관한다.
엔진 프로젝트(특히 Unreal, `.gitattributes` 의 `filter=lfs`)에 필요하다. BOOTSTRAP의 `lfs` 절이 프로젝트에 LFS 규칙을
써 넣는다(`--off lfs` 로 끌 수 있다).

- 누가: AI(설치), 사람(UAC)
- 설치:

  ```powershell
  winget install -e --id GitHub.GitLFS
  git lfs install
  ```

  패키지 ID `GitHub.GitLFS`: https://winstall.app/apps/GitHub.GitLFS (2026-11-10, 최신 3.8.0). 다른 설치 방법과 설명:
  https://docs.github.com/en/repositories/working-with-files/managing-large-files/installing-git-large-file-storage
  (이 문서는 「Git과 별개의 프로그램을 따로 설치해야 한다」고 쓴다).
- 확인 방법:

  ```powershell
  git lfs version
  ```

  기대: `git-lfs/3.x.x (...)` 한 줄. `git lfs install` 은 `Git LFS initialized.` 를 출력한다 `미확인`(이 키트가 이번에
  돌려 보지 않았다. 출력 문구는 버전마다 다를 수 있다).
- 안 되면:
  - `git: 'lfs' is not a git command` → Git LFS 설치 뒤 새 터미널에서 다시. 그래도 안 되면 Git보다 **나중에** 설치했는지
    확인하고 `git lfs install` 을 다시 실행한다.
  - 「Could not find Git; can not register Git LFS」 → Git이 PATH에 없는 상태다. 1절을 먼저 끝낸다
    (https://github.com/git-lfs/git-lfs/issues/5147 에 같은 사례가 있다).

## 3. Python 3.12

Python은 키트의 도구 스크립트(`tools/*.py`, 후처리, 상태 점검)와 agent-audio를 돌리는 언어 프로그램이다. 키트 스크립트는
Python **3.11 이상**이면 된다(`harness/README.md` §7). agent-audio의 소리 런타임은 별도 환경에서 Python 3.12를 쓴다
(agent-audio `INSTALL_AGENT.md` 3절). 그래서 3.12를 깐다.

- 누가: AI(설치), 사람(UAC가 뜨면 「예」)
- 설치(권장):

  ```powershell
  winget install -e --id Python.Python.3.12
  ```

  패키지 ID `Python.Python.3.12`: https://winstall.app/apps/Python.Python.3.12 (2026-11-10, 그때 최신 3.12.10).
- 확인 방법: **새 터미널**에서

  ```powershell
  python --version
  ```

  기대: `Python 3.12.x`.
- 안 되면:
  - `Python was not found; run without arguments to install from the Microsoft Store` 같은 문장 → Windows의 가짜 `python`
    바로가기가 먼저 잡힌 것이다. 시작 → 「앱 실행 별칭 관리(Manage App Execution Aliases)」에서 `python.exe`,
    `python3.exe`(App Installer) 항목을 끈다(Python 문서 https://docs.python.org/3.12/using/windows.html 4.2절이 이 별칭을
    설명한다).
  - 설치는 됐는데 `python` 이 안 나옴 → winget의 Python 설치가 PATH를 자동으로 넣는지는 이 키트가 확인하지 못했다 `미확인`.
    `py --version`(Python Launcher)이 되면 그것을 쓴다. 안 되면 아래 「직접 설치」로 한다.
  - **Microsoft Store 판 Python은 쓰지 않는다**: Store 판은 `TEMP` 같은 공용 위치에 쓰기를 가로채서(같은 문서 4.2.1절)
    도구 일부가 이상하게 동작한다. winget의 `Python.Python.3.12` 는 일반 설치 프로그램이다.
- 직접 설치(winget이 안 될 때, 사람이 한다): https://www.python.org/downloads/windows/ 에서 3.12.x 「Windows installer
  (64-bit)」를 받아 실행한다. 첫 화면 **맨 아래의 「Add python.exe to PATH」 체크박스를 반드시 켠 뒤** 「Install Now」를 누른다.
  이 체크박스가 빠지면 터미널이 `python` 을 못 찾는다(같은 문서 4.1절: 이 옵션이 `PATH` 에 설치 폴더를 넣는다).
  - 확인 방법: 새 터미널에서 `python --version`.
  - 안 되면: 설치 프로그램을 다시 실행해 「Modify」(수정) → 「Add Python to environment variables」를 켠다.

agent-audio가 3.12를 요구하므로 3.12로 둔다. agent-audio가 3.13 이상도 받는지는 확인하지 않았다 `미확인`.

## 4. uv (Python 도구 관리자)

`uv` 는 Python 패키지와 프로그램을 빠르게 설치하고 실행하는 도구다. agent-audio 설치(`uv sync --frozen`)에 필요하다.

- 누가: AI. 사람은 필요 없음(UAC 없이 사용자 폴더에 설치된다)
- 설치(공식 독립 설치 스크립트):

  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

  출처: https://docs.astral.sh/uv/getting-started/installation/ (2026-11-10 읽음). 같은 문서의 winget 대안:

  ```powershell
  winget install --id=astral-sh.uv -e
  ```

  독립 설치 스크립트는 `~/.local/bin`(Windows는 `%USERPROFILE%\.local\bin`)에 `uv.exe` 를 둔다(같은 문서의 제거 절).
- 확인 방법: **새 터미널**에서

  ```powershell
  uv --version
  ```

  기대: `uv 0.x.x` 같은 한 줄(번호는 시점마다 다르다).
- 안 되면:
  - 명령을 못 찾음 → 새 터미널을 연다. 그래도 안 되면 `$env:USERPROFILE\.local\bin\uv.exe --version` 으로 파일이 있는지 본다.
    있으면 PATH에 `%USERPROFILE%\.local\bin` 이 없는 것이니 AI에게 맡겨 추가한다(`windows-basics.md` 5절).
  - 「스크립트를 실행할 수 없음」 → 위 명령처럼 `-ExecutionPolicy ByPass` 로 실행했는지 확인한다.
  - 회사·학교 네트워크가 `astral.sh` 를 막음 → 위 winget 방식을 쓴다.

## 5. Node.js (필요할 때만)

Node.js는 JavaScript 프로그램을 돌리는 프로그램이다. 이 키트의 **기본 설치에는 필요 없다.** 다음을 켤 때만 설치한다:

| 켤 때 | 이유 |
|---|---|
| Godot 선택 MCP(`@coding-solo/godot-mcp`) | `npx` 로 실행한다(`engines/godot/mcp.md` 3절, 최소 Node 18 `미확인`) |
| 일부 AI 도구를 npm으로 설치하는 길 | 해당 하네스 README 「처음부터」가 알려 준다 |

- 설치: `winget install -e --id OpenJS.NodeJS.LTS` (https://winstall.app/apps/OpenJS.NodeJS.LTS, 2026-11-10, 그때 24.22.1)
- 확인 방법: 새 터미널에서 `node --version`, `npx --version`. 기대: `v24...` 와 버전 번호.
- 안 되면: 새 터미널. 그래도 안 되면 `Get-Command node`. Windows에서 `npx` 가 AI 도구에서 안 뜨면 `cmd /c npx` 방식과
  실제 `node.exe` 경로를 쓴다(`engines/godot/mcp.md` 4절, `미확인`).

## 6. ffmpeg (캡처 GIF, ElevenLabs MP3 변환에만)

ffmpeg는 영상·소리 파일을 바꾸는 도구다. 게임 플레이 캡처를 GIF로 만들거나(`tools/frames_to_gif.py`), ElevenLabs가 준 MP3를
WAV로 바꿀 때만 필요하다.

- 설치: `winget search ffmpeg` 로 패키지 ID를 확인한 뒤 `winget install -e --id <ID>` . 이 키트가 ID를 확인하지 못했다
  `미확인`(공식 사이트 https://ffmpeg.org/download.html 의 Windows 빌드 링크로도 받을 수 있다).
- 확인 방법: 새 터미널에서 `ffmpeg -version`. 기대: `ffmpeg version ...` 첫 줄.
- 안 되면: 새 터미널, PATH 확인(`windows-basics.md` 5절).

## 7. 한 번에 확인

모두 설치한 뒤 새 터미널에서 한 번에:

```powershell
git --version; git lfs version; python --version; uv --version
```

네 줄에 버전이 나오면 끝이다. 안 나오는 줄이 있으면 해당 절의 「안 되면」으로 간다.

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| uv 설치 명령(`irm https://astral.sh/uv/install.ps1 \| iex`, winget `astral-sh.uv`) | https://docs.astral.sh/uv/getting-started/installation/ | 문서 확인(2026-11-10). 이 PC에서 실행하지 않음 |
| winget 패키지 ID(Git, GitLFS, Python 3.12, Node LTS) | winstall.app 각 패키지 쪽, 2026-11-10 | 목록 확인. 실제 설치는 안 함 |
| Python 설치 옵션(PATH 체크박스, Store 판 제약) | https://docs.python.org/3.12/using/windows.html | 문서 확인 |
| agent-audio가 Python 3.11+(앱)과 3.12(런타임)를 요구 | agent-audio `INSTALL_AGENT.md` 3절 | 문서 확인 |
| winget Python이 PATH를 넣는지, ffmpeg winget ID | | `미확인` |
