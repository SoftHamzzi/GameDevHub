# Unity 설치: Hub, 에디터, 라이선스, Unity CLI

Unity(유니티)는 Unity Technologies의 게임 엔진이다. 이 키트의 Unity 값은 **Unity 6.3 LTS(`6000.3.x`)** 기준이다
([`engines/unity/adapter.md`](../../engines/unity/adapter.md): 2027년 12월까지 지원되는 최신 LTS, 6.0 LTS는 2026년 10월 지원 종료).
이 판 정보는 키트 어댑터 문서에서 가져왔고 이번 조사에서 Unity 사이트로 다시 확인하지 못했다 `미확인`. 먼저
[`windows-basics.md`](windows-basics.md), [`base-tools.md`](base-tools.md)를 끝낸다.

| 이름 | 이유 | 사람 클릭 |
|---|---|---|
| Unity Hub | 에디터 설치·프로젝트·라이선스 관리 프로그램 | Unity 계정 로그인, 약관(사람) |
| Unity Editor 6.3 LTS | 엔진 본체 | 라이선스 활성화(사람) |
| Unity CLI(`unity`) | AI가 터미널에서 에디터를 조종하는 도구(키트의 기본 연결) | 없음 |
| (선택) CoplayDev MCP | CLI 대신 MCP로 에디터를 붙이고 싶을 때 | 없음 |

## 1. Unity Hub 설치와 로그인

- 누가: AI(설치), **사람(Unity 계정 만들기·로그인, 약관 동의, 2단계 인증)**
- 설치:

  ```powershell
  winget install -e --id Unity.UnityHub
  ```

  패키지 ID: https://winstall.app/apps/Unity.UnityHub (2026-11-10, 최신 3.22.5). 공식 다운로드: https://unity.com/unity-hub
- 사람이 할 일: Hub를 열고 「로그인」을 눌러 브라우저에서 Unity 계정으로 로그인한다(계정이 없으면 만든다). 약관이 나오면 읽고 동의한다.
- 확인 방법: Hub 오른쪽 위에 계정 이름이 보인다.
- 안 되면: 로그인 창이 빈 화면이면 기본 브라우저를 바꿔 다시 시도하거나 VPN을 끈다. UAC가 뜨면 「예」.

## 2. 에디터와 라이선스

- 누가: **사람(Hub 화면에서 클릭)**. AI는 CLI로 에디터 설치만 도울 수 있다(아래).
- 라이선스: Unity는 에디터를 쓰려면 라이선스를 활성화해야 한다. Hub에서 로그인한 뒤 개인(Personal) 등 해당하는 것을 고른다.
  어떤 조건에서 무료인지, 매출 상한이 있는지는 Unity 약관에 따른다. 정확한 메뉴 이름과 조건은 이번 조사에서 읽지 않았다 `미확인`;
  Hub가 안내하는 화면을 따르고 약관은 사람이 읽고 동의한다. CLI 쪽 로그인은 사람이 브라우저에서 한다: `unity auth login`
  (Unity CLI 문서가 이 명령을 적는다). 이어서 `unity license status` 가 유효한 라이선스를 보여야 한다(키트 어댑터 6.6, 실행해 보지 않았다 `미확인`).
- 에디터 설치(둘 중 하나):
  - Hub: 「Installs(설치)」 → 「Install Editor」 → **6000.3.x(LTS)** 의 가장 최신 → 설치. (버튼 이름은 Hub 판마다 다를 수 있다 `미확인`)
  - CLI(아래 3절 설치 뒤): `unity install lts` 는 「최신 LTS 에디터」를 설치한다(Unity CLI 문서). 새 LTS가 나오면 6.3이 아닐 수 있으니
    키트 값에 맞추려면 판을 직접 적는다: `unity install 6000.3.7f1` 처럼(문서의 예. 실제 마지막 번호는 Hub가 보여 주는 것을 쓴다).
- 확인 방법: Hub의 Installs에 `6000.3.x` 가 보인다. 또는 `unity editors -i`(설치된 에디터 목록, Unity CLI 문서).
- 안 되면: 설치가 막히면 디스크 여유를 확인한다(6000.6.8f1 + WebGL 내려받기는 약 5 GB, 2026-11-10). 라이선스 오류면 Hub에서 로그아웃·로그인 후 다시 활성화한다.
- **사람 멈춤(UAC)**: AI가 Hub CLI(`"Unity Hub.exe" -- --headless install ...`)나 `unity install`로 설치해도, 내려받기가 끝나고 `C:/Program Files/Unity/Hub/Editor/`에
  설치를 시작하는 순간 Windows UAC 창이 뜬다(게시자 Unity Technologies). 약 2분 안에 사람이 「예」를 눌러야 한다. 시간이 지나면 Hub 로그(`%APPDATA%/UnityHub/logs/info-log.json`)에
  `Error: 1223 - 사용자가 작업을 취소했습니다`, CLI 출력에 `failed to install. Error given: Validation Failed`가 나오고 **Hub가 내려받은 파일을 지운다**
  (2026-11-10 SampleUnityProject 설치에서 확인). 그래서 AI는 먼저 `unity install <판> -c <changeset> -m <모듈> --accept-eula --download-only`로 받아 두고,
  사람이 PC 앞에 있다고 말한 뒤에 실제 설치를 시작한다(`unity install <판> -c <changeset> --accept-eula --resume`).
  CLI 1.0.0-beta.17에서 이 실제 설치는 **에디터만** 넣고 모듈은 건너뛰었다(결과 `completedUids`에 에디터 하나). 그러면 이어서
  `unity install-modules --editor-version <판> -m <모듈> --accept-eula`를 돌린다(UAC 한 번 더). 확인: `unity editors -i --long`의 modules 칸.
- **사람 멈춤(로그인)**: 에디터를 batchmode로 처음 열 때(업그레이드, 시험) 로그인한 계정이 없으면 종료 코드 198,
  로그에 `Access token is unavailable`, `'com.unity.editor.headless' was not found`, `No valid Unity Editor license found`가 나온다(2026-11-10 확인).
  **된 길(2026-11-10, Unity 6000.6.8f1)**: 사람이 Unity Hub에서 **로그인만** 했다. 따로 라이선스 화면을 찾거나 「Personal 추가」를 누를 필요가 없었다:
  로그인 직후 `unity auth status`가 `<이름> <메일>(으)로 로그인됨`, `unity license status`가 `Unity Personal  Assigned`(그리고 `Asset Store  Assigned`)를 보였고,
  그 상태로 batchmode를 다시 돌리면 된다. Hub 화면이 바뀌어 사람이 라이선스 메뉴를 못 찾아도 괜찮다: AI가 위 두 명령으로 확인한다.
  `unity license status`가 비어 있을 때만 `unity license activate`(CLI 명령 목록: `status`, `activate`, `return`, `server`)를 쓴다.
  CLI 쪽 로그인이 따로 필요하면 `unity auth login`(브라우저, 사람).
  확인된 결과: 로그인 뒤 같은 batchmode 업그레이드(`-accept-apiupdate -quit`)가 종료 코드 0, 로그에 `[Licensing::Client] Successfully updated license`.
- **옛 에디터 지우기(판을 올린 뒤)**: `unity uninstall <판> -y`는 AI 도구 셸(터미널 아님)에서 관리자 권한을 요청하지 못하고
  `관리자 암호가 필요하지만 이 실행에서는 암호를 요청할 수 없습니다 ... 아무것도 제거되지 않았습니다`로 멈춘다(2026-11-10). 된 길:
  `powershell -NoProfile -Command 'Start-Process -FilePath "C:\Program Files\Unity\Hub\Editor\<판>\Editor\Uninstall.exe" -ArgumentList "/S" -Verb RunAs -Wait'`
  (UAC 창에서 사람이 2분 안에 「예」. 놓치면 `The operation was canceled by the user`, 다시 돌린다). 확인: `unity editors -i`에 그 판이 없다.
  `<판>` 폴더에 Hub 메모 파일 둘(`metadata.hub.json`, `modules.json`, 약 40 KB)이 남는다. 관리자 권한이라 일반 셸로는 못 지우며 남겨도 Hub·CLI 목록에는 안 보인다.

## 3. Unity CLI 설치

Unity CLI는 터미널에서 Unity를 조종하는 공식 도구다. 이 키트는 Unity 에디터를 **MCP가 아니라 이 CLI로 조종한다**(Unity 문서가
셸을 쓸 수 있으면 MCP 대신 CLI를 쓰라고 권한다: https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/integration-advanced.md ,
`engines/unity/mcp.md` 1절).

- 누가: AI
- 설치(둘 중 하나, Windows):

  ```powershell
  irm https://unity.com/install.ps1 | iex
  ```

  또는

  ```powershell
  winget install Unity.CLI
  ```

  출처: https://docs.unity.com/en-us/unity-cli/use-unity-cli (2026-11-06 갱신본, 2026-11-10 읽음). 첫 줄이 문서가 권하는 방법이다.
  Windows 10 21H1 이상이 필요하다.
- 확인 방법: **새 터미널**에서

  ```powershell
  unity --version
  ```

  기대: `1.0.0-beta.5` 같은 버전 줄(문서의 예. 번호는 시점마다 다르다).
- 안 되면: 명령이 없으면 새 터미널을 연다. 그래도 없으면 문서대로 설치 폴더를 PATH에 넣는다(AI가 한다). 키트 어댑터는 그래도 없을 때
  `{{UNITY_CLI}}` 에 절대 경로를 적으라고 한다(`engines/unity/adapter.md` 6.5). `unity doctor` 가 진단 정보를 출력한다(문서의 명령).
  설치 위치는 `UNITY_CLI_HOME` 환경 변수로 바꿀 수 있다.

CLI로 에디터를 **조종**하려면 프로젝트에 Unity Pipeline 패키지(`com.unity.pipeline`)도 들어가야 한다(같은 문서의 주의문). BOOTSTRAP의
Unity 절(`engines/unity/adapter.md` 6단계)이 한다. 이번 조사에서 실제 설치로 돌려 보지 않았다 `미확인`.

## 4. 프로젝트 만들기 (사람이 한다)

엔진 프로젝트는 **사람이** 만든다. 시점은 BOOTSTRAP **0.2 「엔진 프로젝트」 멈춤**(프로젝트에 키트를 설치하는 4단계 **전**)이다. Hub의 New project는
만들자마자 에디터를 **스스로 연다**. 그런데 Unity Pipeline 패키지(`com.unity.pipeline`, AI가 CLI로 에디터를 조종하게 해 주는 패키지)는 에디터가 닫힌 채로
넣는 것이 깔끔하다(`engines/unity/adapter.md` 6.8). 그래서 순서는 하나다:

1. **사람**: Unity Hub → 「New project」 → 에디터 판(키트 값 `ENGINE_VERSION`, 없으면 Hub가 권하는 최신 정식판) → 3D(Universal)나 2D(URP) 계열 템플릿
   (이름은 Hub 판마다 다르다 `미확인`) → 이름은 영어·숫자만, 위치는 짧은 경로 → 만들기.
2. **사람**: 에디터가 열리고 첫 가져오기(진행 막대)가 끝나면 **에디터 창을 닫는다**(메뉴 File → Exit 또는 창 닫기). 그리고 AI에게 「만들었어요」라고 말한다.
3. **AI**: 프로젝트 폴더에 `Temp/UnityLockfile`이 없는지 본다(있으면 에디터가 아직 열려 있다: 사람에게 닫아 달라고 한다). 이어서
   `unity pipeline install --project-path "<프로젝트 폴더>"`. 확인: `Packages/manifest.json`에 `com.unity.pipeline` 줄이 생긴다.
4. **AI(Lead)**: 에디터를 다시 여는 일은 키트 설치 뒤 BOOTSTRAP 9단계(`engines/unity/adapter.md` 9.1, `unity_lead_rebuild.py --open`)가 한다. 패키지를 가져오고
   컴파일이 끝나면 `unity status`가 `ready`. 그 전에 사람이 에디터를 다시 열어도 된다(패키지는 열 때 가져온다).

- 2를 건너뛰어 에디터가 열린 채로 3을 했다면: `STATUS_PIPELINE_LOAD_PENDING`이 나온다. 사람이 에디터 창을 한 번 클릭(포커스)하면 패키지를 가져온다.
- 명령으로 만드는 방법도 있다: `unity projects create ... --no-cloud`(`--no-cloud` 는 Unity 계정 프로젝트를 만들지 않는 옵션, Unity CLI 문서). 나머지 인수는
  `unity projects create --help` 로 본다 `미확인`. 이 길은 에디터를 열지 않으므로 2가 없다.
- 확인 방법: 프로젝트 폴더에 `Assets`, `ProjectSettings`(그 안의 `ProjectVersion.txt`), `Packages` 폴더가 생긴다. AI는 `ProjectVersion.txt` 의 판이 키트 값
  `ENGINE_VERSION`과 같은지 본다.
- 안 되면: 라이선스 오류면 2절. 에디터 판이 다르면 3절의 `unity install` 로 맞는 판을 설치하고 Hub에서 그 판으로 다시 만든다.

## 5. (선택) CoplayDev `unity-mcp`

- 언제: Unity 6.0 미만이어서 Pipeline 패키지를 못 쓰거나 공식 CLI를 못 쓸 때의 대안이다. 기본으로 쓰지 않는다. 이유: 이 서버는 모든
  에이전트에게 쓰기 도구를 연다(`engines/unity/mcp.md` 4절).
- 저장소: https://github.com/CoplayDev/unity-mcp (MIT, 키트가 README만 읽음). 설치는 두 조각이다: Unity 패키지(Package Manager에서 git URL)와
  Python 서버(`uvx --from mcpforunityserver mcp-for-unity --transport stdio`, `uvx` 는 uv에 들어 있다).
- 텔레메트리(사용 정보 전송)가 기본 켜짐: 서버 환경 변수 `DISABLE_TELEMETRY=1` 로 끈다.
- 확인 방법: MCP 목록에 `unity-coplay` 가 보이고 도구 목록이 나온다. 전부 `미확인`(README만 읽음, 이번에도 실제 연결 안 함).
- 안 되면: `engines/unity/mcp.md` 4절의 설정 줄과 비교하고, Unity에서 패키지가 컴파일 오류 없이 불러와졌는지 콘솔을 본다.

## 6. Unity 공식 스킬 (기본 켜짐, 끌 수 있음)

Unity Technologies가 AI 도구용으로 내는 스킬이다(`unity-cli`, `unity-pipeline`, `ui`, `new-unity-project` 등 34개). 키트는 Unity를 고르면
**기본으로** 설치하고, 사용자가 싫다고 하면 건너뛴다(`.hub/values.json`에 `"OFFICIAL_SKILLS": "off"`). 라이선스가 Unity Companion License라서 키트 zip에
넣지 않고 설치할 때 받는다. 받는 곳은 **그 게임 프로젝트의 AI 도구 스킬 폴더**다: 이 PC의 다른 프로젝트(예: Unreal 게임)에는 Unity 스킬이 보이지 않는다.
설치기가 그 폴더에 `.gitignore`를 같이 써서 Unity 스킬은 git에 올라가지 않는다(게임을 공개해도 섞이지 않는다. 다른 PC에서 받은 저장소는 설치기를 다시 돌린다).
자세한 근거와 키트 규칙과 부딪히는 곳: [`engines/unity/official-skills.md`](../../engines/unity/official-skills.md).

- 누가: AI(설치, 먼저 사용자에게 한 줄 알림), 사람(Mixdog에서 승인이 뜰 때만)
- 필요한 것: 3절의 Unity CLI, Python. Node는 필요 없다.
- 설치(게임 프로젝트 폴더에서, 쓰는 AI 도구 이름만 바꾼다. `$KIT`은 키트 폴더):

  ```powershell
  python "$KIT/engines/unity/tools/install_official_skills.py" --harness <아래 표의 이름>
  ```

| AI 도구 | `--harness` | 스킬이 놓이는 곳 | 도구 안에서 확인 |
|---|---|---|---|
| Claude Code | `claude-code` | 프로젝트 `.claude/skills/` | 새 세션 `/skills`에 `unity-cli` |
| Codex CLI | `codex` | 프로젝트 `.agents/skills/` | 새 세션 `/skills`에 `unity-cli` |
| omp | `omp` | 프로젝트 `.omp/skills/` | 새 세션 `read skill://unity-cli` |
| Mixdog | `mixdog` | **사용자 폴더** `~/.GameDevHub/unity-official-skills/skills/`(옆에 `plugin.json`). Mixdog는 추가 스킬을 플러그인으로만 읽기 때문이다. 이어서 Mixdog에 `add_plugin`, `set_extension_scope`로 이 프로젝트에만 켠다 | `status skills`에 `unity-cli` |

- 확인 방법: 같은 명령 끝에 `--verify`를 붙이면 `official-skills OK (N skills, commit fb5e63e2f3, ...)`가 나온다. 그리고 위 표의 「도구 안에서 확인」.
  둘 다 맞아야 「통과」다. 확인 기록: [`engines/unity/official-skills.md`](../../engines/unity/official-skills.md) 6절.
- 안 되면: `download failed`는 인터넷, 회사 프록시(`HTTPS_PROXY`)를 본다. `exists and is not from this installer`는 같은 이름의 다른 폴더나 직접 만든
  `.gitignore`가 있다는 뜻이다(폴더면 사본을 둔 뒤 `--force`, `.gitignore`면 그 줄을 옮겨 두고 다시). `project folder not found`면 게임 프로젝트 폴더에서 돌리거나
  `--project <폴더>`를 붙인다. 새 세션인데 목록에 없으면 폴더 이름을 위 표와 비교한다.
- 스킬이 일하려면 3절 Unity CLI, 프로젝트의 Unity Pipeline 패키지(어댑터 6.8), 열린 에디터가 있어야 한다. 에디터는 Lead(메인 AI)만 연다. 스킬이 「직접 열어라」고 해도
  하위 에이전트는 열지 않는다(키트 규칙이 먼저).
- 업데이트: 고정 커밋은 키트가 정한다. 새 판을 원하면 키트를 새로 받고 같은 명령을 다시 돌린다. 자동 갱신 플러그인 길(Claude Code, Codex)도 있으나 고정이 안 된다(`engines/unity/official-skills.md` 3절).

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| Unity CLI 설치 줄(`irm https://unity.com/install.ps1 \| iex`, winget `Unity.CLI`) | https://docs.unity.com/en-us/unity-cli/use-unity-cli | 문서 확인(2026-11-10). 실행하지 않음 |
| `unity install lts`, `unity editors -i`, `unity doctor`, `UNITY_CLI_HOME` | 같은 문서 | 문서 확인 |
| Pipeline 패키지가 있어야 에디터 조종 가능 | 같은 문서 | 문서 확인 |
| Unity Hub winget ID | winstall.app 2026-11-10 | 목록 확인 |
| Unity 6.3 LTS가 현재 권장 LTS | 키트 어댑터(2026-11-08 작성) | 이번에 `미확인` |
| 라이선스 메뉴 이름과 무료 조건, 에디터 용량, CoplayDev 설치 | | `미확인` |
| Unity 공식 스킬 저장소, 라이선스, 고정 커밋 `fb5e63e2f3`, 설치 명령(플러그인, `npx skills`) | https://github.com/Unity-Technologies/unity-agent-plugin , https://github.com/Unity-Technologies/skills (2026-11-10 읽음) | 문서 확인. GitHub API는 403이라 커밋은 피드로 읽음 |
| 설치기 `install_official_skills.py`(받기, 복사, 표시 파일, 프로젝트 `.gitignore`) | `engines/unity/tools/test_install_official_skills.py` 시험 10개(네트워크 없이 가짜 zip), 실제 설치(SampleUnityProject, omp, 2026-11-10) | 시험 통과. omp는 실제 다운로드와 스킬 목록까지 확인(`engines/unity/official-skills.md` 6절). Claude Code, Codex, Mixdog가 스킬을 읽는지는 `미확인` |
| Claude Code 마켓에서 커밋 고정, `npx skills add`의 버전 고정 | | `미확인` |
