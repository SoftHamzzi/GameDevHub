# Blender 5.2 LTS와 Blender Lab MCP (3D 아트용)

> **언제 하나:** 이 페이지는 별도의 먼저 하는 설치가 아니라 **BOOTSTRAP 6단계**(3D 아트를 켠 경우)에서 AI가 하는 일과, 그 안에서 사람이 멈추는 곳(UAC 「예」)을 설명한다. 전체 순서는 [`zero-state-order.md`](zero-state-order.md).

Blender(블렌더)는 무료 3D 모델링 프로그램이다. 3D 아트 파이프라인(`core/art/pipeline-overview.md`)을 켤 때만 필요하다. 아트를 끄고
시작하면 이 문서는 건너뛴다(`--off art`). 먼저 [`base-tools.md`](base-tools.md)(Git, Python, uv)를 끝낸다.
이 문서는 [`core/art/blender-setup.md`](../../core/art/blender-setup.md)의 초보자용 순서판이다. 명령 하나하나의 이유와 스킬 팩 세부는 그쪽에 있다.

## 0. 이 키트가 Blender를 쓰는 방식

```
AI(에이전트)
   │  명령: tools/blender/blender_agent.py  start | run | shot | stop | view | headless
   ▼
blender_agent.py ──▶ 창 없는 Blender(blender -b ... --command blender_mcp --port N)
                       └ 그 안의 「Blender Lab MCP」 애드온(소켓 서버, 모듈 bl_ext.user_default.mcp)
```

- **「Blender Lab MCP」** 는 Blender 공식 Lab 프로젝트(https://projects.blender.org/lab/blender_mcp)다. 두 조각으로 이뤄진다: Blender 안에서 도는
  **애드온**(명령을 받는 소켓 서버)과, 그 소켓에 말하는 파이썬 패키지 **`blmcp`**.
- AI 에이전트는 이것을 **MCP 서버로 연결하지 않는다.** 대신 도우미 스크립트 `blender_agent.py` 가 자기가 띄운 Blender 하나(이름과
  개인 포트 9877부터)만 다룬다. 이유: 여러 에이전트가 서로의 Blender를 끄지 않게, 사용자가 열어 둔 Blender를 건드리지 않게
  (`core/art/blender-setup.md` 0, 5절).
- `blender_agent.py` 는 키트 안 `tools/blender/blender_agent.py` 에 있다. BOOTSTRAP 6단계가 프로젝트의 도구 폴더로 복사한다. 이 문서의 확인에서는
  키트 폴더(예 `C:/Tools/GameDevHub`)의 것을 그대로 쓴다.
- ahujasid의 `blender-mcp` 는 **다른 물건**이다. 키트의 프로젝트 MCP 설정에는 Blender 서버 항목이 없다.

필요한 것:

| 이름 | 이유 | 사람 클릭 |
|---|---|---|
| Blender 5.1 이상(5.2 LTS 권장) | 3D 프로그램 본체. 애드온이 5.1 이상을 요구한다 | UAC |
| `BLENDER_EXE` 환경 변수 | AI가 Blender 실행 파일을 찾는 곳 | 없음 |
| Python venv + `blmcp` | 도우미 `start/run/shot/stop` 이 필요 | 없음 |
| Blender Lab MCP 애드온 | Blender 안의 소켓 서버 | 없음(명령으로 설치) |

## 1. Blender 설치

- 누가: AI(설치 명령은 선택), **사람(UAC, 직접 받아 설치할 때)**
- 어느 판: **5.2 LTS**. 2026-11-10 기준 Blender 공식 LTS 페이지가 5.2 LTS(마지막 갱신 5.2.3, 2026-10-22)와 4.5 LTS를 지원 중이라고
  밝힌다. 출처: https://www.blender.org/download/lts/ . 키트는 5.1 이상을 요구하므로 4.5 LTS는 안 된다.
- 설치(사람이 직접): https://www.blender.org/download/lts/ 에서 5.2 LTS를 받아 설치한다(Steam 판도 된다).
- 설치(명령): `winget install -e --id BlenderFoundation.Blender` 패키지가 있다(https://winget.tech/app/blender). 이 패키지가 지금 **5.2 LTS**를
  주는지는 확인하지 못했다 `미확인`. 설치 뒤 아래 확인에서 판 번호가 5.1 미만이면 위 직접 설치로 바꾼다.
- `BLENDER_EXE` 등록(AI): 실행 파일 경로(기본 `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`)를 사용자 환경 변수로:

  ```powershell
  [Environment]::SetEnvironmentVariable("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe", "User")
  ```

- 확인 방법: **새 터미널**(AI 도구도 다시 시작)에서

  ```powershell
  python C:/Tools/GameDevHub/tools/blender/blender_agent.py headless --version
  ```

  기대 첫 줄: `Blender 5.2.3 LTS (hash ... built ...)` 처럼 판 번호가 5.1 이상.
- 안 되면:
  - `ERROR: env BLENDER_EXE is not set ...` → 환경 변수를 위 명령으로 등록하고 터미널·AI 도구를 다시 연다.
  - `FileNotFoundError` / 「지정된 파일을 찾을 수 없습니다」 → 경로가 틀림. 탐색기에서 `blender.exe` 를 찾아 경로를 다시 등록한다.
  - 판 번호가 5.1 미만 → 5.2 LTS로 다시 설치한다.

## 2. `blmcp` 가 든 venv

venv(가상 환경)는 다른 프로그램과 섞이지 않는 파이썬 전용 폴더다.

- 누가: AI. 사람은 없음. (Git이 필요하다: `base-tools.md` 1절)
- 명령(위치는 짧은 영어 경로, 예 `C:/Tools`):

  ```powershell
  python -m venv C:/Tools/blender_mcp_venv
  git clone https://projects.blender.org/lab/blender_mcp.git C:/Tools/blender_mcp_src
  C:/Tools/blender_mcp_venv/Scripts/python.exe -m pip install C:/Tools/blender_mcp_src/mcp
  ```

  `{{BLENDER_VENV_PYTHON}}` = `C:/Tools/blender_mcp_venv/Scripts/python.exe`, `{{BLENDER_MCP_SRC}}` = `C:/Tools/blender_mcp_src`
  (`PLACEHOLDERS.md`). 저장소는 애드온 빌드에도 쓰므로 받아 둔다.
- 확인 방법:

  ```powershell
  C:/Tools/blender_mcp_venv/Scripts/python.exe -c "import blmcp, sys; print(blmcp.__file__, sys.version.split()[0])"
  ```

  기대: `...\site-packages\blmcp\__init__.py 3.12.x` 처럼 경로와 판(키트 작성 때 3.11.9에서 같은 확인을 했다).
- 안 되면:
  - `git clone` 이 실패(403, Cloudflare 차단 화면) → 이 주소는 봇 차단이 걸린 적이 있다(이번 조사에서 자동 접근이 403이었다 `미확인`:
    키트 작성자의 PC에서는 클론이 됐다). 브라우저로 https://projects.blender.org/lab/blender_mcp 에 들어가 사람 확인(캡차) 뒤 zip을 내려받아
    `C:/Tools/blender_mcp_src` 에 풀면 같은 구조가 된다(`mcp/`, `addon/` 폴더가 있어야 한다).
  - `ModuleNotFoundError: No module named 'blmcp'` → pip를 **venv의 python으로** 다시 실행했는지 확인한다.

## 3. 애드온 만들고 설치하기

도우미는 애드온 모듈 이름을 `bl_ext.user_default.mcp` 로 고정해 쓴다. 그래서 **User Default 저장소에 「디스크에서 설치」** 해야 한다.

- 누가: AI
- 명령(순서대로):

  ```powershell
  python C:/Tools/GameDevHub/tools/blender/blender_agent.py headless --command extension build --source-dir C:/Tools/blender_mcp_src/addon/blender_mcp_addon --output-dir $env:TEMP
  python C:/Tools/GameDevHub/tools/blender/blender_agent.py headless --command extension install-file -r user_default -e $env:TEMP/mcp-1.0.0.zip
  ```

  첫 명령의 끝 줄: `created: "...\mcp-1.0.0.zip", 18157`(판과 크기는 바뀔 수 있다. 그 zip 이름을 두 번째 명령에 쓴다).
- 확인 방법:

  ```powershell
  python C:/Tools/GameDevHub/tools/blender/blender_agent.py headless --python-expr "import addon_utils; print('MCP_ADDON', addon_utils.check('bl_ext.user_default.mcp'))"
  ```

  기대: `MCP_ADDON (True, True)` (설치됨, 켜짐). 이 세 명령은 키트 작성 때 Blender 5.2.3 LTS, Windows 11에서 실제로 돌려 확인했다.
- 안 되면:
  - `MCP_ADDON (False, False)` → 두 번째 명령이 실패한 것. `-r user_default` 저장소 이름이 맞는지, zip 경로가 맞는지 본다.
  - 화면으로 하고 싶으면(사람): Blender → Edit → Preferences → Get Extensions → 오른쪽 위 ▾ → Install from Disk → zip 선택, 저장소 User Default,
    설치 뒤 켠다.
  - 애드온의 기본 포트 9876은 사용자가 자기 Blender에서 MCP를 쓸 때의 포트일 수 있어 일부러 피한다. 도우미는 9877부터 쓴다.

## 4. 한 번 돌려 보기(스모크 테스트)

Blender 창은 뜨지 않는다(배경 실행). 이 새 방식(`blender -b ... --command blender_mcp`)은 원본 프로젝트에서 쓰던 것을 옮긴 것이라, 이 확인을
빈 PC에서 한 번 돌려 보기 전까지는 **미확인**이다(`core/art/blender-setup.md` 5.1절).

- 누가: AI(Lead와 함께). 하위 에이전트는 하지 않는다.
- 명령:

  ```powershell
  $py = "C:/Tools/blender_mcp_venv/Scripts/python.exe"; $ba = "C:/Tools/GameDevHub/tools/blender/blender_agent.py"
  & $py $ba --name check start
  "import bpy`nresult = {'objects': len(bpy.data.objects)}" | Set-Content $env:TEMP/probe.py
  & $py $ba --name check run $env:TEMP/probe.py
  & $py $ba --name check shot $env:TEMP/probe.png
  & $py $ba --name check stop
  ```

- 확인 방법: `started check pid <N> port 9877` → `{"objects": 3}` 같은 dict 한 줄 → PNG 경로 한 줄과 1280x960 이미지 → `stopped pid <N>`.
  같은 `stop` 을 한 번 더 부르면 `no agent Blender running`.
- 안 되면(자주 나오는 것):
  - `did not answer on port ... within 30 s` → 애드온이 안 켜졌다(3절 확인) 또는 Blender가 첫 실행 화면에서 멈췄다. `stop` 후 3절을 다시.
  - `Blender exited early` → Blender 판이 낮거나 `BLENDER_EXE` 경로가 틀렸다(1절).
  - `agent Blender already running` → 같은 이름이 이미 있다. 다른 `--name` 을 쓰거나 `stop`.
  - 그 밖의 표: `core/art/blender-setup.md` 5.1절. `start` 가 계속 실패하면 모델러는 막힘으로 보고한다(다른 방법으로 우회하지 않는다).

## 5. (선택) Blender 스킬 팩

모델러 에이전트의 Blender 기법은 EL4CTEO 스킬 팩(MIT)이 가르친다. **스킬 팩이란** AI가 읽는 작은 설명서(`SKILL.md`)와 시험된 Blender 스크립트 묶음이고,
EL4CTEO는 그것을 만든 사람(GitHub `el4cteo/blender-skills`)이다. 키트는 팩을 담지 않으니 따로 내려받아 복사한다. 순서와 이유(복사만, 링크
금지, 프로젝트 설정에만 등록, 스킬 목록에서 숨김)는 [`core/art/blender-setup.md`](../../core/art/blender-setup.md) 4절과 하네스 README 「설치되는 파일」에 있다.
BOOTSTRAP 6~7단계에서 AI가 한다.

- 확인 방법: 팩을 쓰기로 했다면 BOOTSTRAP 9단계 `verify` 가 통과하고 하네스 README 「확인」의 스킬 목록에 팩 스킬이 보인다. 안 쓰면 건너뛰어도 된다.
- 안 되면: 팩 폴더 경로(`BLENDER_SKILLS_DIR` 값)가 틀리면 `core/art/blender-setup.md` 4절의 표를 따른다. 팩은 링크가 아니라 복사로 설치한다.

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| 5.2 LTS(5.2.3, 2026-10-22), 4.5 LTS가 현재 LTS | https://www.blender.org/download/lts/ | 페이지 확인(2026-11-10) |
| 애드온이 Blender 5.1 이상 요구 | `core/art/blender-setup.md`(애드온의 `blender_version_min = "5.1.0"`) | 키트 확인 |
| 1~3절 명령(`headless --version`, 애드온 빌드·설치·확인) | `core/art/blender-setup.md`에 「검증」 표시 | 키트 작성 PC에서 확인. 빈 PC에서는 `미확인` |
| 4절 스모크 테스트(start/run/shot/stop) | 같은 문서 5.1절 | `미확인`(원본 프로젝트의 방식을 옮김) |
| winget `BlenderFoundation.Blender` 가 5.2 LTS를 줌, Lab 저장소 익명 접근 | | `미확인`(저장소는 자동 접근이 Cloudflare 403) |
