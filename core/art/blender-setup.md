# Blender 준비 (설치, 도우미, 스킬 팩)

3D 아트 파이프라인(`pipeline-overview.md`)을 켠 프로젝트에서 부트스트랩 6~7단계에 한 번 한다. 이 문서의 명령은
**Windows PowerShell 기준**(`$env:`, `Copy-Item`, `New-Item`은 Windows 전용)이고, POSIX 셸에서 다른 곳은 따로 적었다(POSIX 쪽은
실행해 보지 않아 미확인). 경로는 모두 `/` 를 쓴다(Python과 Blender는 Windows에서도 `/` 를 받는다).

검증 기록: 아래 명령 가운데 "(검증)" 표시가 있는 것은 키트를 만들 때 Blender 5.2.3 LTS, Python 3.11.9, Windows
11에서 실제로 돌려 출력까지 확인했다. 표시가 없는 것은 공식 문서 기준이다.

## 0. 큰 그림

```
에이전트 (AI 도구의 하위 에이전트)
   │  bash: {{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py [--name NAME] <start|run|shot|stop|view|headless>
   ▼
blender_agent.py  ── headless ──▶  blender -b ... (낮은 우선순위, 창 없음, 앞에서 실행, 종료 코드 전달)
   │ start/run/shot/stop
   ▼ TCP localhost:<첫 빈 포트, {{BLENDER_AGENT_PORT}}부터> (기본 9877)
창 없는 Blender (blender -b --command blender_mcp --port N) 안의 Blender Lab MCP 애드온 (bl_ext.user_default.mcp)
```

- 에이전트는 **MCP 서버로 Blender를 붙이지 않는다.** 도우미 `blender_agent.py` 하나로 Blender를 띄우고, 스크립트를
  보내고, 끈다. 이유: MCP 서버로 붙이면 Lead(사용자)만 연결을 다시 할 수 있고(하위 에이전트는 MCP를 다시 붙이지
  못한다), 누가 띄운 Blender인지 추적할 수 없다. 도우미는 자기가 띄운 PID와 개인 포트만 다룬다.
- 도우미는 공식 **Blender Lab MCP**(https://projects.blender.org/lab/blender_mcp)의 두 조각을 빌려 쓴다: Blender 안의
  애드온(소켓 서버)과, 그 소켓에 말하는 파이썬 패키지 `blmcp`. ahujasid의 `blender-mcp` 와는 다른 물건이다.

## 1. Blender 설치와 `BLENDER_EXE`

1. Blender **5.1 이상**을 설치한다(Blender Lab MCP 애드온의 `blender_version_min = "5.1.0"`). 받는 곳:
   https://www.blender.org/download/ (LTS 권장). Steam 판도 된다.
2. 실행 파일 경로를 `{{BLENDER_EXE}}` 로 정한다. 예: `C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`,
   macOS `/Applications/Blender.app/Contents/MacOS/Blender`, Linux `/usr/bin/blender`.
3. 사용자 환경 변수로 영구 등록한다(새 터미널부터 보인다. AI 도구도 다시 시작해야 읽는다).

   ```powershell
   [Environment]::SetEnvironmentVariable("BLENDER_EXE", "{{BLENDER_EXE}}", "User")
   ```

   POSIX: `~/.bashrc` 또는 `~/.zshrc` 에 `export BLENDER_EXE="{{BLENDER_EXE}}"`.

4. 확인 (검증):

   ```bash
   python {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --version
   ```

   기대 출력 첫 줄: `Blender 5.2.3 LTS (hash ... built ...)` 처럼 판 번호.

| 실패 | 뜻 | 처리 |
|---|---|---|
| `ERROR: env BLENDER_EXE is not set; set it to the Blender executable (core/art/blender-setup.md step 1)` | 환경 변수가 이 프로세스에 없음 | 3번을 하고 터미널(또는 AI 도구)을 다시 연다 |
| `FileNotFoundError` / `지정된 파일을 찾을 수 없습니다` | 경로가 틀림 | 탐색기에서 `blender.exe` 를 찾아 경로를 다시 넣는다 |
| 판 번호가 5.1 미만 | 애드온이 안 깔린다 | Blender를 올린다 |

Blender 경로는 기계마다 다르므로 키트와 프로젝트 저장소에는 값을 적지 않는다. `BLENDER_EXE` 환경 변수에만 둔다.

## 2. `blmcp` 가 든 venv (`{{BLENDER_VENV_PYTHON}}`)

`start`, `run`, `shot`, `stop` 은 `blmcp` 패키지가 필요하다. `headless` 와 `view` 는 아무 Python 3.11+ 로 돈다.

1. venv 만들기(위치는 아무 곳, 저장소 밖 권장. 예 `C:/Tools/blender_mcp_venv`):

   ```powershell
   python -m venv {{BLENDER_VENV_DIR}}
   ```

   `{{BLENDER_VENV_PYTHON}}` = Windows `{{BLENDER_VENV_DIR}}/Scripts/python.exe`, POSIX `{{BLENDER_VENV_DIR}}/bin/python`.
2. 패키지 설치(공식 README의 방법, git 필요):

   ```powershell
   {{BLENDER_VENV_PYTHON}} -m pip install "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp"
   ```

   또는 저장소를 받아 두고 설치(애드온 빌드에도 저장소가 필요하므로 이 방법을 권한다):

   ```powershell
   git clone https://projects.blender.org/lab/blender_mcp.git {{BLENDER_MCP_SRC}}
   {{BLENDER_VENV_PYTHON}} -m pip install {{BLENDER_MCP_SRC}}/mcp
   ```

3. 확인 (검증):

   ```powershell
   {{BLENDER_VENV_PYTHON}} -c "import blmcp, sys; print(blmcp.__file__, sys.version.split()[0])"
   ```

   기대: `...\site-packages\blmcp\__init__.py 3.11.9` 처럼 경로와 판.

| 실패 | 처리 |
|---|---|
| `ModuleNotFoundError: No module named 'blmcp'` | 2번을 venv의 python으로 다시 한다(전역 python에 깔지 않았는지 확인) |
| 도우미가 `blmcp` ImportError 안내를 냄 | 도우미를 venv python으로 실행했는지 확인 |

## 3. Blender Lab MCP 애드온 (`bl_ext.user_default.mcp`)

도우미는 애드온 모듈 이름을 `bl_ext.user_default.mcp` 로 고정해 쓴다. 그래서 애드온은 **User Default 저장소에
"디스크에서 설치"** 해야 한다(원격 저장소 `https://lab.blender.org/` 에서 받으면 모듈 이름이 달라진다).

1. 애드온 묶음 만들기 (검증, `{{BLENDER_MCP_SRC}}` 는 2번에서 받은 저장소):

   ```powershell
   python {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --command extension build --source-dir {{BLENDER_MCP_SRC}}/addon/blender_mcp_addon --output-dir $env:TEMP
   ```

   기대 끝 줄: `created: "...\mcp-1.0.0.zip", 18157` (판과 크기는 바뀔 수 있다).

2. 설치하고 켜기:

   ```powershell
   python {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --command extension install-file -r user_default -e $env:TEMP/mcp-1.0.0.zip
   ```

   GUI로 할 때: Blender → Edit → Preferences → Get Extensions → 오른쪽 위 ▾ → Install from Disk → zip 선택, 저장소
   User Default, 설치 뒤 켬.

3. 확인 (검증):

   ```powershell
   python {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --python-expr "import addon_utils; print('MCP_ADDON', addon_utils.check('bl_ext.user_default.mcp'))"
   ```

   기대: `MCP_ADDON (True, True)` (설치됨, 켜짐). `python .../blender_agent.py headless --command extension list` 의
   `Repository: "User Default"` 아래에 `mcp [installed]` 가 보여도 된다.

애드온의 포트는 도우미가 띄울 때 `{{BLENDER_AGENT_PORT}}` 로 바꾼다. 애드온 기본 포트 9876은 사용자가 자기 Blender에서
MCP를 쓸 때의 포트일 수 있어 일부러 피한다.

### 3.1 선택: Blender MCP 서버를 사람이 직접 쓰고 싶을 때

키트 템플릿에는 Blender MCP 서버 항목이 **없다.** 에이전트는 쓰지 않는다(위 §0). 사용자가 자기 Blender를 다른 MCP
클라이언트로 조종하고 싶다면 같은 venv의 `blender-mcp` 실행 파일(`{{BLENDER_VENV_DIR}}/Scripts/blender-mcp.exe`,
환경 변수 `BLENDER_PATH`)을 그 클라이언트에 등록한다. 이것은 프로젝트 설정이 아니라 개인 설정이고, 프로젝트의
MCP 설정에 넣지 않는다. 이유: 예시 프로젝트에서 꺼진 채 둔 항목을 아무도 쓰지 않아 지웠다(키트 작성 때 사용자 결정).

## 4. EL4CTEO Blender 스킬 팩 (복사 설치, 숨김)

모델러 에이전트의 Blender **기법**(how)은 EL4CTEO 팩(Blender 기법을 가르치는 MIT 라이선스 공개 스킬 모음)이 가르친다(`modeling-method.md` 머리말). 키트는 팩을 담지 않는다
(라이선스와 크기). 아래대로 설치한다.


- 다른 팩(예: arjun988/blender-skills)은 쓰지 않는다. 이유: 시험된 스크립트 없이 설명문뿐이고, 94개 스킬이 매 요청에
  붙고, 코드 실행 전 `.blend` 저장, 외부 에셋 가져오기, 3D 생성 서비스 호출을 시켜 프로젝트 규칙과 충돌한다.
  EL4CTEO는 시험된 bpy 스크립트(`mesh_stats.py`, `make_lods.py`, `export_asset.py`, `review_shots.py`, `qa_check.py`,
  `bind_mesh.py`, `stress_poses.py`)가 있고 헤드리스 `blender -b` 로 돈다.

### 4.1 복사

```powershell
git clone https://github.com/el4cteo/blender-skills.git $env:TEMP/el4cteo
New-Item -ItemType Directory -Force {{BLENDER_SKILLS_DIR}}/.. | Out-Null
Copy-Item -Recurse $env:TEMP/el4cteo/skills {{BLENDER_SKILLS_DIR}}
Copy-Item $env:TEMP/el4cteo/LICENSE {{BLENDER_SKILLS_DIR}}/../LICENSE
```

- `{{BLENDER_SKILLS_DIR}}` 예: `C:/Tools/skills-packs/EL4CTEO-blender-skills/skills` (저장소 밖, 모든
  프로젝트가 같은 복사본을 쓴다).
- **복사만. 정션·심볼릭 링크 금지**(교훈 L14). 원본 프로젝트에서 링크된 플러그인·팩 때문에 AI 도구가 시작하다
  죽은 일과 링크된 플러그인 업그레이드가 EPERM으로 실패한 일이 있었다(`docs/lessons.md` L14).
- 팩의 `install/` 스크립트와 `pip install` 은 실행하지 않는다. 필요한 것은 `skills/` 와 `LICENSE` 뿐이다.
- 복사가 끝나면 받은 커밋 해시(`git -C $env:TEMP/el4cteo rev-parse HEAD`)를 팩 폴더의 `LOCAL_CHANGES.md` 첫 줄에 적는다.

### 4.2 Roblox 전용 내용 지우기 (선택, 사용자 허락 뒤)

Roblox를 대상으로 하지 않는 프로젝트라면 Roblox 전용 문장을 지워 모델러가 엉뚱한 프리셋을 고르지 않게 한다. 예시 프로젝트에서
지운 목록(같은 커밋 기준):

- `skills/blender-export-pipelines/references/roblox.md` 파일 전체
- `blender-workflow-recipes`: 「## 4. Roblox」 절 전체, 설명의 "Roblox props/accessories/avatars"
- `blender-export-pipelines`: 설명의 Roblox 부분, `roblox.md` 링크 줄
- `blender-core`: 라우팅 표 두 줄의 Roblox 단어
- `blender-character-rigging`: 설명의 "Roblox R15", 「Roblox R15」 항목
- `blender-clothing`: `roblox.md` 를 가리키는 문장, Roblox 겹옷 케이지 문장(다른 엔진 문장은 남김)
- `blender-facial-shapekeys`: 설명의 "Roblox dynamic heads", 같은 이름 항목
- `blender-game-optimization`: 설명의 Roblox, 예산 표의 Roblox 행, LOD 규칙의 Roblox 항목
- `blender-pbr-materials`: 엔진 표의 Roblox SurfaceAppearance 행
- `blender-retopology-uv`: 텍셀 밀도 표의 Roblox 행, 「Roblox」 UV 항목
- `blender-weather-fx/references/realtime-engines.md`: 「Roblox」 엔진 항목
- `blender-scene-setup`: 실제 크기 참고의 Roblox stud 문장

남기는 것: 스크립트(`*.py`)의 `roblox` 프리셋(코드를 고치면 팩의 시험과 어긋난다. 쓰지 않으면 영향 없다), 여러 엔진을
함께 적은 문장 안의 Roblox 단어.

지운 목록을 `LOCAL_CHANGES.md` 에 적는다. 원본을 다시 받아 덮어쓰면 수정이 사라지므로 그때 이 목록대로 다시 지운다.

### 4.3 등록과 숨김

팩을 **이 프로젝트에만** 스킬 폴더로 등록하고 스킬 목록에서는 숨긴다. 등록 방법(설정 키, 숨김 방법, 숨긴 스킬을 읽는 법)은
하네스 README 「설치되는 파일」이 정한다(설정 틀의 `optional:art` 절).

- **프로젝트 설정에만** 등록한다. 전역 설정에 두면 Blender를 안 쓰는 프로젝트에도 붙는다.
- 스킬 목록에서 숨긴다(교훈 L13). 이유: 28개 스킬의 설명이 매 요청에 약 10,000자씩 붙는다. 숨겨도 모델러는 이름으로 읽을
  수 있고, 모델러는 `blender-core` 를 미리 읽은 채로 시작한다(역할 머리말 `preload-skills`).

확인: 새 세션의 스킬 목록 화면에서 `blender-core` 등이 숨김(수동)으로 보인다. Lead의 시스템 프롬프트 스킬 목록에는
`blender-*` 가 없어야 한다.

### 4.4 팩 기본값과 프로젝트 규칙이 다른 곳

팩 기본값(1 m 단위, -Y 앞, `//export/` 폴더, 엔진 프리셋)은 쓰지 않는다. 모델러는 `ENGINE_EXPORT_RULES`
(`pipeline-overview.md` §4)대로 크기와 축을 명시하고 다시 불러오기로 증명한다. 팩 스킬이 말하는 `look` 도구는 없다.
`shot` 명령이나 렌더 스크립트로 대신한다.

## 5. 도우미 사용 규칙과 이유

도우미 파일: `tools/blender/blender_agent.py` → 부트스트랩 6단계에서 `{{BLENDER_TOOLS_DIR}}/blender_agent.py` 로 복사.
명령 요약(자세한 사용법은 파일 머리말과 `core/skills/blender-modeler-ref/SKILL.md` 「Tools」):

| 명령 | 하는 일 | 필요한 python |
|---|---|---|
| `[--name NAME] start [file.blend]` | 창 없는 Blender(`blender -b file --command blender_mcp --port N`)를 띄우고 이름·PID·포트를 `<OS temp>/blender_agent_<NAME>.json` 에 저장. N은 `BLENDER_AGENT_PORT`(기본 9877)부터 첫 빈 포트. 30초 안에 소켓이 안 열리면 실패 | venv |
| `[--name NAME] run script.py` | 그 Blender 안에서 스크립트 실행. `result = {...}` (dict)가 돌아온다 | venv |
| `[--name NAME] shot out.png [front\|back\|left\|right\|top\|3/4]` | 장면을 Workbench 1280x960으로 렌더(장면 카메라가 없으면 모든 메시를 담는 임시 카메라, 기본 3/4) | venv |
| `[--name NAME] stop` | 파일 경로가 있으면 저장 → 종료 → PID가 끝나길 기다림. 안 끝나면 **그 PID만** 강제 종료하고 `FALLBACK` 출력 | venv |
| `view file.blend` | 사용자가 볼 수 있게 평범한 GUI로 열기(서버 없음, 추적 안 함). **창을 띄우는 유일한 명령** | 아무거나 |
| `headless ARGS...` | `blender -b ARGS...` 를 낮은 우선순위로 창 없이 앞에서 실행하고 출력과 종료 코드를 그대로 돌려줌 | 아무거나 |

| 규칙 | 이유 |
|---|---|
| **사용자의 Blender는 건드리지 않는다.** 도우미는 이름으로 지정한 자기 Blender의 PID와 개인 포트만 다룬다. 프로세스 이름으로 끄지 않는다(`Stop-Process -Name`, `taskkill /IM`, `pkill` 금지) | 이름으로 끄면 사용자가 열어 둔 Blender와 저장 안 한 작업이 날아간다 |
| **인스턴스는 이름으로 구분한다.** 모델러는 자기 에이전트 ID처럼 유일한 `--name`을 쓴다. 이름 없이 `run`/`shot`/`stop`은 하나만 떠 있을 때만 되고, 여럿이면 거절한다 | 병렬 모델러가 서로의 Blender에 스크립트를 보내거나 끄지 않게 한다 |
| **창이 뜨지 않는다.** `start`와 `headless`는 창과 콘솔 없이 배경으로 돈다(Windows `CREATE_NO_WINDOW`). `view`만 창을 연다. 사용자가 3D 모델을 보고 싶다고 할 때만, 브리프에 있을 때만 `view`를 쓴다 | 에이전트 작업이 사용자의 화면과 포커스를 빼앗지 않게 |
| **낮은 우선순위.** Windows는 BELOW_NORMAL(자식 프로세스도 물려받음), POSIX는 `nice 10`. `start`·`headless`와 `view`를 뺀 모든 자식에 적용 | Blender가 CPU를 다 쓰면 사용자의 터미널 입력이 느려진다(Tern 입력 지연 사례). 이 때문에 맨 `blender -b` 대신 반드시 `headless` 를 쓴다 |
| 개인 포트 시작값 `BLENDER_AGENT_PORT`(기본 9877). 사용자 Blender의 MCP 포트(애드온 기본 9876)를 쓰지 않는다 | 사용자의 Blender에 명령이 들어가는 것을 막는다 |
| 상태 파일이 이름마다 따로(`blender_agent_<NAME>.json`: pid, port) | 두 모델러나 두 프로젝트가 동시에 써도 서로의 Blender를 끄지 않는다 |
| 보고 전에 `stop`. 사용자가 볼 결과는 `stop` 뒤 `view <file.blend>` 로 연다 | 에이전트가 끝난 뒤에도 Blender가 남아 자원을 먹지 않게, 사용자는 저장된 파일을 보게 |
| `start` 가 실패하면 모델러는 blocked로 보고한다 | 다른 방법(맨 `blender`, 다른 포트 임의 선택)으로 우회하면 위 규칙이 깨진다 |
| Blender CPU 사용을 더 줄이려면 `headless` 인수에 `--threads <N>` 을 붙인다 | 렌더·빌드 중 사용자 기계가 버벅일 때 |

### 5.1 처음 한 번 해 볼 확인 (사람이 Lead와 함께)

Blender 창은 뜨지 않는다(배경 실행). 하위 에이전트는 이 확인을 하지 않는다. 이 새 방식(`blender -b ... --command blender_mcp`)은
원본 프로젝트에서 쓰던 것을 옮겼고, 키트 문서에 맞춰 이 확인을 한 번 돌려 보기 전까지는 **미확인**이다.

```powershell
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py --name check start
#   기대: started check pid <N> port 9877
"import bpy`nresult = {'objects': len(bpy.data.objects)}" | Set-Content $env:TEMP/probe.py
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py --name check run $env:TEMP/probe.py
#   기대: {"objects": 3} 처럼 dict 한 줄
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py --name check shot $env:TEMP/probe.png
#   기대: 그 경로가 한 줄로 나오고 PNG(1280x960)가 생긴다
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py --name check stop
#   기대: saved: unsaved (no file path) / stopped pid <N>
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py --name check stop
#   기대: no agent Blender running   (검증)
```

| 실패 | 처리 |
|---|---|
| `port 9877 is already in use by another program` | 시작 포트는 이미 쓰이면 다음 빈 포트로 넘어간다. 이 오류는 나오지 않는 것이 정상. 시작 포트를 바꾸려면 `BLENDER_AGENT_PORT`(사용자 환경 변수) |
| `agent Blender already running (...)` / `agent Blender 'NAME' already running` | 이름 없이 띄웠는데 이미 있거나 같은 이름이 있다. 다른 이름을 쓰거나, 주인이 `stop` |
| `several agent Blenders running (...)` | `run`/`shot`/`stop` 앞에 `--name NAME`을 붙인다 |
| `did not answer on port ... within 30 s` | 애드온이 안 켜짐(§3 확인), 또는 Blender 첫 실행 화면에서 멈춤. `stop` 후 §3을 다시 |
| `Blender exited early` | Blender 판이 낮거나 경로가 틀림(§1) |

## 6. 모델러에게 필요한 환경 한눈에

| 무엇 | 값 | 어디에 |
|---|---|---|
| `BLENDER_EXE` | `{{BLENDER_EXE}}` | 사용자 환경 변수 |
| `BLENDER_AGENT_PORT` | 기본 9877(바꿀 때만) | 사용자 환경 변수 |
| `STYLE_TOKENS` | `{{STYLE_TOKENS_PATH}}`(선택, `--tokens` 대신) | 사용자 환경 변수 또는 명령 인수 |
| `GAMEDEV_ENGINE` | `{{ENGINE_ID}}`(선택, `--engine` 대신) | 사용자 환경 변수 또는 명령 인수 |
| venv python | `{{BLENDER_VENV_PYTHON}}` | 에이전트 파일과 참고 스킬의 명령 |
| 도구 폴더 | `{{BLENDER_TOOLS_DIR}}` | 같은 곳 |
| 스킬 팩 | `{{BLENDER_SKILLS_DIR}}` | 프로젝트의 하네스 설정(4.3) |
