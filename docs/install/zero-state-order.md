# 빈 PC 설치 순서와 사람이 눌러야 하는 곳

아무것도 없는 Windows PC에서 시작해서 키트가 프로젝트에 설치되기까지의 순서를 한 장으로 모았다. 「누가」 칸이 **사람**이면 사람이 직접 하고,
**AI**면 AI가 명령으로 한다. **AI + 사람 클릭**은 AI가 시작하고 중간에 사람만 누를 수 있는 창이 뜨는 단계다. AI는 그 지점에서 멈추고
무엇을 눌러야 하는지 한 줄로 말한다. 낱말(터미널, PowerShell, `winget`, UAC, PATH)은 [`windows-basics.md`](windows-basics.md).

순서는 세 덩어리다: **(가) 사람이 하는 준비 3개**, **(나) AI가 BOOTSTRAP으로 진행하는 설치**, **(다) 확인**. (나)는 별도의 「먼저 깔기」 단계가 아니라
[`BOOTSTRAP.md`](../../BOOTSTRAP.md)의 단계 안에서 일어난다. 이 폴더의 페이지들은 「BOOTSTRAP이 그 단계에서 할 일과, 그 안에서 사람이 멈추는 곳」을 설명한다.

## 1. 순서

### (가) 사람이 하는 준비 3개

| # | 누가 | 무엇 | 자세히 | 끝났는지 확인 |
|---|---|---|---|---|
| 1 | 사람 | AI 도구 하나를 설치하고 로그인한다. 어느 도구인지는 [`README.md`](README.md) 「어떤 AI 도구를 쓰나」 표 | 하네스 README 「처음부터」: [omp](../../harness/omp/README.md), [Mixdog](../../harness/mixdog/README.md), [Claude Code](../../harness/claude-code/README.md), [Codex CLI](../../harness/codex/README.md) | AI 도구 창에 대화 입력칸이 뜨고 한 줄 말에 답한다 |
| 2 | 사람 | 키트 zip을 **`C:/Tools/GameDevHub`** 에 푼다(짧은 영어 경로, 한글·공백·OneDrive 폴더 피함). 탐색기에서 zip 우클릭 → 「모두 압축 풀기」 → 위치 입력 | [`windows-basics.md`](windows-basics.md) 7절 | `C:/Tools/GameDevHub/BOOTSTRAP.md` 가 있다 |
| 3 | 사람 | AI에게 시작 문장을 붙여 넣는다: 「`C:/Tools/GameDevHub/BOOTSTRAP.md`대로 이 프로젝트를 세팅해 줘」. AI가 **먼저 엔진(Unreal, Unity, Godot)을 묻는다**: 엔진 설치가 0.2에서 먼저 일어나서다 | [`BOOTSTRAP.md`](../../BOOTSTRAP.md) 0.1 | AI가 엔진을 묻거나 준비물 확인 결과를 말한다 |

**2번의 함정(폴더 안의 폴더):** 탐색기로 풀면 `C:/Tools/GameDevHub/GameDevHub/BOOTSTRAP.md` 처럼 폴더가 한 겹 더 생길 수 있다(zip 안의 맨 위
폴더가 `GameDevHub` 이다). 그러면 안쪽 `GameDevHub` 의 내용을 `C:/Tools/GameDevHub` 로 옮겨 `C:/Tools/GameDevHub/BOOTSTRAP.md` 가 보이게 한다(Mixdog,
Claude Code README의 같은 경고). 확인 방법은 위 표의 마지막 칸이다. 안 되면 탐색기에서 `BOOTSTRAP.md` 를 검색해 그 폴더 경로를 AI에게 알려 준다.

### (나) AI가 BOOTSTRAP으로 진행한다 (사람은 멈춤 지점에서만)

| BOOTSTRAP | 누가 | 하는 일 | 사람이 멈추는 곳 | 페이지 |
|---|---|---|---|---|
| 0.2 준비물 확인 | AI(+사람 클릭) | Python 3.11+, Git(Git Bash), `winget` 이 있는지 보고 없으면 설치한다. 키트 스크립트와 4단계의 `install.py` 가 Python이어서 **4단계 전에** 있어야 한다 | UAC 「예」, 직접 설치할 때 Python의 PATH 체크박스 | [`base-tools.md`](base-tools.md) |
| 0.2 엔진 프로젝트 | **사람** | 엔진 프로젝트가 4단계 **전**에 있어야 한다: 엔진(Unreal 5.8 / Unity 6000.3 / Godot)을 설치하고 **사람이 프로젝트를 만든다**(Unreal 마법사, Unity Hub, Godot은 프로젝트 관리자) | 엔진 로그인·약관·설치 버튼, 프로젝트 만들기 | [`engine-unreal.md`](engine-unreal.md), [`engine-unity.md`](engine-unity.md), [`engine-godot.md`](engine-godot.md) 의 「프로젝트 만들기」 |
| 2 질문 | 사람 | 선택 항목(3D 아트, 소리, LFS 등)과 값을 번호로 답한다. 여기서 끄면 아래 아트·소리 설치가 빠진다 | 답하기 | [`BOOTSTRAP.md`](../../BOOTSTRAP.md) 2 |
| 3~5 | AI | 사용자 층, 프로젝트 층 복사, 값 채우기 | 하네스별 멈춤(아래 2절): 프로젝트 폴더 열기, 폴더 믿기 등 | 하네스 README |
| 6 도구 | AI + 사람 클릭 | 프로젝트에 도구 복사. 이어서 엔진 몫(Unreal 컴파일 환경, Unity CLI·Pipeline 패키지, Godot 확인), **3D 아트(Blender)**, **소리(agent-audio)** 를 설치한다 | Unity `unity auth login`; Blender는 UAC; agent-audio는 Hugging Face 계정·모델 약관·로그인 | [`engine-unreal.md`](engine-unreal.md) 5절, [`engine-unity.md`](engine-unity.md) 3절, [`art-blender.md`](art-blender.md), [`audio.md`](audio.md) |
| 7 MCP와 LSP | AI + 사람 클릭 | 하네스가 MCP 서버(엔진, agent-audio)를 연결한다. 연결을 새로 읽는다 | 연결 승인, ElevenLabs를 켤 때만 OAuth 「허용」 | 하네스 README 「MCP」, 「MCP 다시 붙이기」, [`audio.md`](audio.md) 「ElevenLabs」 |
| 8 로그인 | 사람 | 모델 계정, Unity, Hugging Face, ElevenLabs 로그인은 사람이 자기 터미널·브라우저에서 한다 | 로그인 | 하네스 README 「로그인」 |
| (선택) | 사람 | 컴퓨터·브라우저 사용 켜기. 마지막 수단 | 앱 설치와 토글 | [`computer-use.md`](computer-use.md) |

### (다) 확인

| BOOTSTRAP | 누가 | 하는 일 | 끝났는지 확인 |
|---|---|---|---|
| 9 확인 | AI(+사람이 세션 안에서 확인) | `verify` 블록, 하네스별 세션 확인(규칙, 가드, MCP 목록). 소리는 1초짜리를 실제로 만들어 본다 | 마지막 줄 `verify OK`, 하네스 README 「확인」 표 |
| 10~11 | AI | 첫 STATUS 카드, 이후 값 바꾸기 | `DOCS/STATUS.md` |

## 2. 사람이 눌러야 하는 곳 모음

AI는 아래 지점에서 멈추고 한 줄로 안내한다. 사람은 끝난 뒤 「했어요」라고 말하면 된다.

### 공통

| 어디서 | 무엇을 | 끝났는지 어떻게 아나 | 안 되면 | 관련 문서 |
|---|---|---|---|---|
| 모든 설치 창(UAC) | 「이 앱이 장치를 변경하도록 허용하시겠습니까?」에서 **예**. 게시자 이름 확인 | 창이 사라지고 설치가 이어진다 | 작업 표시줄의 깜빡이는 방패를 누른다. 시간이 지났으면 AI가 명령을 다시 실행한다 | [`windows-basics.md`](windows-basics.md) 4절 |
| `winget` 처음 실행 | 사용 약관 동의(`Y`) | 설치가 이어진다 | `winget` 을 못 찾으면 App Installer 설치 | [`windows-basics.md`](windows-basics.md) 3절 |
| Python 직접 설치(winget 실패 때) | 「Add python.exe to PATH」 체크 후 Install Now | 새 터미널에서 `python --version` | 설치 프로그램 「Modify」 | [`base-tools.md`](base-tools.md) 3절 |
| BOOTSTRAP 0.2 엔진 프로젝트 | 엔진에서 **프로젝트를 만든다**: Unreal 새 프로젝트 마법사(C++), Unity Hub New project(6000.3.x, 열리면 에디터 창을 닫는다), Godot 프로젝트 관리자 | `.uproject` + `Source/`, 또는 `ProjectSettings/ProjectVersion.txt`, 또는 `project.godot` 이 있다 | 각 엔진 페이지 「프로젝트 만들기」의 안 되면 | [`engine-unreal.md`](engine-unreal.md) 4절, [`engine-unity.md`](engine-unity.md) 4절, [`engine-godot.md`](engine-godot.md) 4절 |
| Epic Games Launcher | 계정 만들기·로그인, EULA, 엔진 5.8 설치 버튼 | 라이브러리에 5.8 엔진이 보인다 | [`engine-unreal.md`](engine-unreal.md) 1~2절 | |
| Visual Studio Installer | C++ 작업 부하와 구성 요소 선택, 설치 | Installer에서 워크로드가 체크됨 | [`engine-unreal.md`](engine-unreal.md) 3절 | |
| Unity Hub, `unity auth login` | Unity 계정 로그인, 약관, 라이선스 활성화, 에디터 설치 | Hub에 `6000.3.x`, `unity license status` 가 유효 | [`engine-unity.md`](engine-unity.md) 1~2절 | |
| (Godot) 보안 경고 | SmartScreen의 「추가 정보 → 실행」, 필요하면 「차단 해제」 | Godot 프로젝트 관리자가 뜬다 | [`engine-godot.md`](engine-godot.md) 2절 | |
| Hugging Face (소리) | 계정, 모델 약관 동의, 필요하면 `uvx hf auth login`(사람이 자기 터미널에서, 브라우저에서 코드 승인) | `--runtime-only` 가 인증 오류 없이 진행 | [`audio.md`](audio.md) 3절 | |
| Blender Lab 저장소 | (자동 접근이 막히면) 브라우저로 캡차 통과 후 zip 받기 | `mcp/`, `addon/` 폴더가 보인다 | [`art-blender.md`](art-blender.md) 2절 | |
| ElevenLabs(선택) | 계정, 유료 요금제, OAuth 「허용」 또는 API 키를 자기 터미널에서 환경 변수로 | MCP 목록에 연결됨 | [`audio.md`](audio.md) 「ElevenLabs」 | |
| 컴퓨터·브라우저 사용(선택) | Mixdog Desktop 앱 Extensions, Claude Desktop·ChatGPT 앱 설치와 토글, OS 권한 | 각 문서의 확인 방법 | [`computer-use.md`](computer-use.md) | |

### 하네스별 (2번 「AI 도구 로그인」과 BOOTSTRAP 3~7단계에서)

| 하네스 | 사람이 멈추는 곳 | 끝났는지 어떻게 아나 | 안 되면 | 관련 문서 |
|---|---|---|---|---|
| **Mixdog** | (1) 설치 파일을 받아 더블클릭, 파란 「Windows의 PC 보호」(SmartScreen) 창에서 **추가 정보 → 실행**. (2) 로그인(ChatGPT, Claude, Grok, Muse Code 중 하나 또는 API 키는 그 화면에만). (3) **프로젝트 폴더를 연다**(폴더 열기). (4) 설정 프롬프트가 묻는 **「이 워크플로를 기본 워크플로로 둘지」 결정**(기계 전체 설정) | 시작 메뉴에 Mixdog, Settings → Providers에 로그인 표시, 대화 창 위에 폴더 이름, `status workflow` | 하네스 README 「처음부터」·「설정 프롬프트」의 안 되면 | [`harness/mixdog/README.md`](../../harness/mixdog/README.md) |
| **Claude Code** | (1) `claude` 첫 실행의 테마 선택, 로그인에서 계정 종류를 고르고 브라우저에서 **「Authorize」**. (2) **「이 폴더를 믿는가」(Yes, I trust this folder)**. (3) 프로젝트 첫 실행의 **MCP 승인**(`unreal-mcp`, `agent-audio` 켜기) | `/status` 에 계정, `claude mcp list` 에 `✓ Connected`(승인 전에는 `Pending approval`) | `claude mcp reset-project-choices` 후 다시 켠다 | [`harness/claude-code/README.md`](../../harness/claude-code/README.md) 「처음부터」·「MCP」 |
| **Codex CLI** | (1) `codex` 로그인(브라우저에서 허용). (2) **폴더 Trust**(「믿는다」). (3) **Windows 샌드박스 설정 창**(뜨면 허용, 관리자 확인에 「예」). (4) 새 훅은 사람이 `/hooks` 에서 **검토하고 믿는다** | `codex login status`, `/status`, 명령이 sandbox 오류 없이 돈다, `/hooks` 에 훅 둘 | 믿지 않으면 `.codex/` 설정·훅·규칙이 안 읽힌다 | [`harness/codex/README.md`](../../harness/codex/README.md) 「처음부터」·「가드」 |
| **omp** | `omp login anthropic` 의 브라우저 로그인 | `omp usage` 가 계정 한도 표를 보여 준다 | | [`harness/omp/README.md`](../../harness/omp/README.md) 「처음부터」 |

위 하네스 칸은 각 하네스 README의 「처음부터」에서 가져온 것이다. 그 README에 아직 `미확인` 으로 적힌 창 문구가 있으면 거기를 따른다.

비밀 값(비밀번호, API 키, 토큰)은 사람이 **자기 창에서 직접** 입력한다. 채팅, 파일, 저장소 어디에도 붙여 넣지 않는다.

## 3. 환경 변수와 값이 남는 곳

| 이름 | 값 | 누가 정하나 | 문서 |
|---|---|---|---|
| `BLENDER_EXE` | Blender 실행 파일 경로 | AI(사용자 환경 변수로 등록) | [`art-blender.md`](art-blender.md) 1절 |
| `AGENT_AUDIO_HOME` | agent-audio 데이터(모델, 만든 소리) 폴더. 키트 기본 `C:/Tools/agent-audio-data`(agent-audio 자체 기본은 `~/.agent-audio`). **설치 전에** 정한다 | AI가 사용자 환경 변수로 등록한다(사람 클릭 없음) | [`audio.md`](audio.md) 0절 |
| `ELEVENLABS_API_KEY` | ElevenLabs 키(선택, 로컬 서버 방식) | **사람만**(키 값은 AI에게 주지 않는다) | [`audio.md`](audio.md) 「ElevenLabs」 |
| `HF_TOKEN` | Hugging Face 토큰(선택. `uvx hf auth login` 대신) | **사람만** | [`audio.md`](audio.md) 3절 |
| 엔진 경로(`{{UE_ROOT}}`, `{{GODOT_EXE}}` 등) | 설치 위치 | AI가 찾아 `.hub/values.json` 에 | [`PLACEHOLDERS.md`](../../PLACEHOLDERS.md) |

기본 경로(이 키트의 문서가 쓰는 예): `C:/Tools/GameDevHub`(키트), `C:/Tools/agent-audio`(소리 도구), `C:/Tools/blender_mcp_venv` 와
`C:/Tools/blender_mcp_src`(Blender 도우미), 프로젝트는 `C:/Work/<게임이름>` 같은 짧은 영어 경로. 다른 곳을 써도 되지만 모든 경로가 키트 값에 적히므로
한 번 정하면 옮기지 않는다.

## 4. 막혔을 때

1. 증상의 **정확한 문장**을 AI에게 붙여 준다(비밀 값은 지우고).
2. 해당 단계 문서의 「안 되면」을 먼저 본다.
3. 새 터미널을 연다(PATH는 새 터미널에서만 갱신된다, [`windows-basics.md`](windows-basics.md) 5절).
4. 같은 오류가 두 번 나오면 AI는 멈추고 시도한 것과 결정적인 오류 문장을 알린다. 시간 제한이나 경로만 바꿔 되풀이하지 않는다.
