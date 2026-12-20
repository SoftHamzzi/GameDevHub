# Unreal Engine 어댑터

이 파일은 새 Unreal 프로젝트에 키트를 설치할 때 Lead가 **처음 읽는** 엔진 파일이다(부트스트랩 1단계).
계약은 `engines/README.md`(필수 파일 F1–F17, 슬롯 형식 §3, 자리표시자 §4)다. 여기에는 Unreal 값과 블록, 설치 순서만
둔다. 자세한 절차는 아래 표의 각 파일에 있다.


것은 `미확인`으로 적었다.

## (a) 한눈에 보기

| 항목 | Unreal 값 | 자세히 |
|---|---|---|
| 코드 언어, 빌드 | C++, UnrealBuildTool(`Build.bat`). 에디터는 Live Coding으로 늘 열려 있어 명령줄 빌드를 거부한다 | `build.md` |
| 에디터 수명 | Lead만 빌드·시작·종료·재시작. `tools/rebuild_editor.ps1` 한 번에 닫기→빌드→`-ModelContextProtocolStartServer`로 시작→MCP 포트 대기 | `editor-lifecycle.md` |
| 엔진 MCP | Epic 공식 `ModelContextProtocol` 플러그인(Experimental), `http://127.0.0.1:8000/mcp`, 루트 `.mcp.json` | `mcp.md` |
| 시험 | Automation Test(`IMPLEMENT_*_AUTOMATION_TEST`), MCP `AutomationTestToolset` 또는 헤드리스 `UnrealEditor-Cmd` | `testing.md` |
| QA 함정 | 배경 스로틀 약 3 fps, 마커 yaw 270, MCP 호출은 한 번에 하나, PIE는 한 세션만 | `qa-quirks.md` |
| 에셋 가져오기 | 헤드리스 Python 스크립트(`-run=pythonscript`), 생성과 `VERIFY_ONLY` 두 번, 덮어쓰기 거부 | `import.md` |
| 언어 서버 | clangd(zip 설치) + `compile_commands.json`(`-mode=GenerateClangDatabase`) + `.clangd` 두 줄 | `lsp-clangd.md` |
| VFX | Niagara. 공식 `NiagaraToolsets`. 명세 JSON이 원본 | `vfx-niagara.md` |
| 코드 관례 규칙 | `rules/ue-cpp.md` → 프로젝트의 설치된 규칙 폴더 | `rules/ue-cpp.md` |
| Blender 내보내기 | FBX, 1 단위 = 1 cm, +X 앞, Z 위, `UCX_` 충돌, `SOCKET_` | `blender-export.md` |
| 게임 글자 검사 | `TEXT(`/`LOCTEXT(`/`FText::FromString(` 안의 em dash | `text-regex.md` |
| 현지화 | Localization Dashboard 설정 파일 + `-run=GatherText` 명령줄 | `localization.md` |
| 데이터 주도 | DataTable(행 구조체) / DataAsset(`UPrimaryDataAsset`) + 검증 함수 + 시험 | `data-driven.md` |
| 소리 | WAV → `SoundWave`(`tools/import_audio.py`), 감쇠 에셋, 볼륨은 DataAsset | `audio.md` |
| 에이전트 블록 | 역할 틀 다섯 개 + `RULES.md` + Lead 수명 줄 | `agent-blocks.md` |
| 에이전트 이름 | `ue-explorer`, `ue-worker`, `heavy-worker`, `ue-qa`, `ue-reviewer` | `agent-blocks.md` |

## (b) 자리표시자 값

이름 정의의 원본은 루트 `PLACEHOLDERS.md`다. 이 표는 Unreal에서 넣을 값과 채우는 방법이다. 「단계」는 부트스트랩
단계 번호(`BOOTSTRAP.md`).

| 자리표시자 | Unreal 값 / 채우는 방법 | 예 | 단계 |
|---|---|---|---|
| `{{ENGINE}}` | `Unreal Engine` | | 2 |
| `{{ENGINE_VERSION}}` | `.uproject`의 `"EngineAssociation"` 값. 확인: `python -c "import json;print(json.load(open('<uproject>'))['EngineAssociation'])"` | `5.8` | 2 |
| `{{ENGINE_LANGUAGE}}` | `C++` | | 2 |
| `{{ENGINE_ID}}` | `unreal`(키트 엔진 폴더 이름, `check_inventory.py --engine` 값) | | 2 |
| `{{ENGINE_PROJECT_FILE}}` | 저장소 루트 기준 `.uproject` 경로, 슬래시 `/` | `MyGame/MyGame.uproject` | 2 |
| `{{UE_PROJECT_DIR}}` | `{{ENGINE_PROJECT_FILE}}`의 폴더(저장소 루트 기준). `.uproject`가 루트에 있으면 `.` | `MyGame` | 2 |
| `{{UE_GAME_MODULE}}` | 게임 C++ 모듈 이름 = `.uproject` `"Modules"[0].Name` = `Source/` 아래 폴더 이름 | `MyGame` | 2 |
| `{{EDITOR_TARGET}}` | `Source/<Module>Editor.Target.cs`의 클래스 이름에서 `Target`을 뺀 것 | `MyGameEditor` | 2 |
| `{{UE_ROOT}}` | `Engine\` 폴더를 가진 엔진 설치 폴더. 확인: `Test-Path "<값>\Engine\Binaries\Win64\UnrealEditor.exe"` → `True`. 기계 경로 | `C:\Program Files\Epic Games\UE_5.8` | 2 |
| `{{UE_EDITOR_EXTRA_ARGS}}` | 에디터를 다시 띄울 때 덧붙일 인수. 기본 빈 값. 네트워크 시험을 Null 서브시스템으로 도는 프로젝트만 `-CustomConfig=Null -nosteam`(사용자 결정을 받아서). 복사한 `rebuild_editor.ps1`의 `-ExtraArgs` 기본값 | `` | 2 |
| `{{AGENT_PREFIX}}` | `ue` | | 4 |
| `{{SOURCE_GLOB}}` | `{{UE_PROJECT_DIR}}/Source/**`를 실제 값으로 | `MyGame/Source/**` | 5 |
| `{{SOURCE_EXT}}` | `.cpp,.h` | | 5 |
| `{{COMMENT_PREFIX}}` | `//` | | 5 |
| `{{TEXT_LITERAL_REGEX}}` | `` TEXT\([^)]*—\|LOCTEXT\([^)]*—\|FText::FromString\([^)]*— `` (표 안이라 `\|`; 실제 값은 `text-regex.md` §1. `LOCTEXT\(`가 `NSLOCTEXT(`도 잡는다. 한계는 같은 문서 §2) | | 5 |
| `{{GAME_TEXT_GLOBS}}` | `"{{UE_PROJECT_DIR}}/Source/**"`(따옴표 포함) | `"MyGame/Source/**"` | 5 |
| `{{ENGINE_MCP_URL}}` | `http://127.0.0.1:8000/mcp`(플러그인 기본 포트 8000. 바꿨으면 그 포트) | | 7 |
| `{{LSP_EXE}}` | clangd zip을 푼 곳의 `bin/clangd.exe` 절대 경로, 슬래시 `/`. WinGet 링크 금지(교훈 L15). 기계 경로 | `C:/Tools/clangd/clangd_23.1.0/bin/clangd.exe` | 7 |
| `{{MSVC_COMPAT_VERSION}}` | 설치된 MSVC `cl.exe` 버전의 앞 두 자리(`19.xx`). 확인: VS Developer 명령창에서 `cl` → 첫 줄 `Version 19.50.…` | `19.50` | 7 |
| `{{VS_COMPILER}}` | UBT `-Compiler=` 값. 설치된 Visual Studio 주 버전 이름 | `VisualStudio2026` | 7 |
| `{{ENGINE_TEST_FILTER}}` | 자동 시험 이름의 첫 마디 = 게임 모듈 이름(점 없음). 시험 이름은 `{{ENGINE_TEST_FILTER}}.<Area>.<Sub>.<Name>` | `MyGame` | 5 |
| `{{LEAD_BUILD_CMD}}` | 저장소 루트에서 실행하는 빌드 명령. 아래 형식에 실제 값을 넣어 한 줄로 | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/rebuild_editor.ps1 -Uproject MyGame/MyGame.uproject -QaDir MyGame/Saved/QA` | 6 |
| `{{BUG_INDEX_CMD}}` | `python "{{TOOLS_DIR}}/bug_index.py" --src {{UE_PROJECT_DIR}}/Source --ext .cpp,.h --comment //`를 실제 값으로 | `python tools/bug_index.py --src MyGame/Source --ext .cpp,.h --comment //` | 6 |
| `{{STATUS_CHECK_CMD}}` | `python "{{TOOLS_DIR}}/status_check.py"` 그대로(설정 파일 `status_check.json`은 도구 옆에 둘 때만). `--check` 없이 | `python tools/status_check.py` | 6 |
| `{{ENGINE_CODE_RULE}}` | `` `{{rule:ue-cpp}}` `` | | 4 |
| `{{DATA_ASSET_KINDS}}` | `DataTable/DataAsset` | | 4 |
| `{{TASK_ISOLATION_ENABLED}}` | `false`. 이유: (d)절 | | 4 |
| `{{PERF_TARGET}}` | 프로젝트 값(사용자 답, 2단계 질문 8). 엔진 폴더는 재는 방법만 준다(`testing.md` §7) | `LG gram-class laptop at 60 fps` | 2 |

`{{LEAD_BUILD_CMD}}` 형식:
`powershell -NoProfile -ExecutionPolicy Bypass -File {{TOOLS_DIR}}/rebuild_editor.ps1 -Uproject {{ENGINE_PROJECT_FILE}} -QaDir {{UE_PROJECT_DIR}}/Saved/QA`.
`rebuild_editor.ps1` 안의 `-UeRoot`, `-EditorTarget`, `-ExtraArgs` 기본값(`{{UE_ROOT}}`, `{{EDITOR_TARGET}}`, `{{UE_EDITOR_EXTRA_ARGS}}`)은 복사한 스크립트
안에서 5단계에 채운다. 그래서 명령에는 넣지 않는다.

## (c) 블록

형식은 `engines/README.md` §3(표시 줄 사이가 내용, 비면 두 표시 줄을 붙여 씀).

### ENGINE_MCP_BLOCK

Unreal MCP는 하네스 MCP 설정이 아니라 루트 `.mcp.json`에 둔다(아래 `ENGINE_ROOT_MCP_JSON`). 그래서 빈 블록이다.
이유: 예시 프로젝트에서 `.mcp.json`은 여러 AI 도구가 같이 읽는 공용 파일이었고,
MCP 다시 붙이기 뒤 `unreal-mcp`는 루트 파일에서 온다. 두 곳에 쓰면 같은 이름의 서버가
두 번 생긴다.

<!-- ENGINE_MCP_BLOCK:BEGIN -->
<!-- ENGINE_MCP_BLOCK:END -->

### ENGINE_ROOT_MCP_JSON

프로젝트 루트 `.mcp.json` 전체. 인증이 없는 로컬 HTTP다. 비밀 값이 없으니 저장소에 넣어도 된다.

<!-- ENGINE_ROOT_MCP_JSON:BEGIN -->
{
  "mcpServers": {
    "unreal-mcp": {
      "type": "http",
      "url": "{{ENGINE_MCP_URL}}"
    }
  }
}
<!-- ENGINE_ROOT_MCP_JSON:END -->

### LSP_BLOCK

하네스 LSP 설정의 서버 목록 안(형식 `harness/README.md` §5.1). `--clang-tidy`는 넣지 않는다(설정 파일이 없고, 켜면 UE 코드 잡음이 진단에 붙음).
`-j=4`는 메모리 때문(첫 색인 약 7분·최대 2.5 GB, 교훈 L24, `tern/06_중복_점검과_플러그인.md` 5장). 10분 쉬면 끄는
쉬는 시간 설정은 서버 안이 아니라 하네스 LSP 설정 틀에 있다(있을 때). `{{LSP_EXE}}`는 기계 경로라 하네스 LSP 설정을
커밋할지는 사용자가 정한다(`lsp-clangd.md` §6). 모양은 예시 프로젝트에서 LSP 설정에서 그대로 가져왔다(이 모양으로 clangd가 뜨는 것을
확인함, `tern/06` 5장).

<!-- LSP_BLOCK:BEGIN -->
    "clangd": {
      "command": "{{LSP_EXE}}",
      "args": ["--background-index", "-j=4", "--header-insertion=never"]
    }
<!-- LSP_BLOCK:END -->

### ENGINE_GITIGNORE_BLOCK

`.gitignore` 끝에 붙는다. `{{UE_PROJECT_DIR}}`는 5단계에서 채운다. `.uproject`가 저장소 루트에 있으면(값 `.`) 이
블록에서만 `{{UE_PROJECT_DIR}}/`를 `/`로 바꾼다(gitignore는 `./`를 이해하지 못한다. `/Binaries/`처럼 루트 기준이 된다).


<!-- ENGINE_GITIGNORE_BLOCK:BEGIN -->
# Unreal Engine: build output, caches, per-machine state
{{UE_PROJECT_DIR}}/Binaries/
{{UE_PROJECT_DIR}}/Plugins/**/Binaries/
{{UE_PROJECT_DIR}}/Build/
!{{UE_PROJECT_DIR}}/Build/*/
{{UE_PROJECT_DIR}}/Build/*/**
!{{UE_PROJECT_DIR}}/Build/*/PakBlacklist*.txt
!{{UE_PROJECT_DIR}}/Build/**/*.ico
{{UE_PROJECT_DIR}}/Intermediate/
{{UE_PROJECT_DIR}}/Plugins/**/Intermediate/
{{UE_PROJECT_DIR}}/DerivedDataCache/
{{UE_PROJECT_DIR}}/Saved/
{{UE_PROJECT_DIR}}/Backup/
UpgradeLog.htm
*_BuiltData.uasset

# IDE
.vs/
*.sln
*.suo
*.VC.db
*.VC.opendb
.vsconfig
.idea/

# Compiled files
*.obj
*.pch
*.dll
*.lib
*.exe
*.pdb

# clangd: machine-specific compile DB and index cache (lsp-clangd.md)
compile_commands.json
.cache/
<!-- ENGINE_GITIGNORE_BLOCK:END -->

### ENGINE_LFS_BLOCK

`.uasset`/`.umap`은 바이너리이고 병합할 수 없다. 큰 저장소를 피하려면 LFS에 넣는다. 사용자가 2단계 질문 9에서
LFS를 켜면 이 줄을 쓴다. 예: 예시 프로젝트에서 원본 아트 폴더만 LFS였고 `Content/`는 일반 git이었다. 나중에 옮기려면
`git lfs migrate`로 기록을 다시 써야 하니, 처음에 정한다.

<!-- ENGINE_LFS_BLOCK:BEGIN -->
{{UE_PROJECT_DIR}}/Content/**/*.uasset filter=lfs diff=lfs merge=lfs -text
{{UE_PROJECT_DIR}}/Content/**/*.umap filter=lfs diff=lfs merge=lfs -text
<!-- ENGINE_LFS_BLOCK:END -->

### BUILD_COMMANDS_BLOCK

`CLAUDE.md` 「Build commands」 절 본문. 사람과 Lead가 보는 참고용이다. 에이전트는 빌드하지 않는다.

<!-- BUILD_COMMANDS_BLOCK:BEGIN -->
Engine: Unreal Engine {{ENGINE_VERSION}} at `{{UE_ROOT}}`. Project file: `{{ENGINE_PROJECT_FILE}}`.
Only the Lead builds. The editor normally runs with Live Coding, which refuses command-line builds, so the
normal path is the rebuild script (closes the editor, builds, restarts it with the MCP server):

```bash
{{LEAD_BUILD_CMD}}
```

Other commands (editor closed):

```bash
# Paths are absolute Windows paths (C:/...), as used in the verified project.
# regenerate IDE project files after adding modules or source folders
"{{UE_ROOT}}/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe" -projectfiles -project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -game -engine
# build the editor target only (prints 'Result: Succeeded' on success)
"{{UE_ROOT}}/Engine/Build/BatchFiles/Build.bat" {{EDITOR_TARGET}} Win64 Development -Project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -WaitMutex
# refresh the clangd compile database after adding .cpp files (lsp-clangd.md)
"{{UE_ROOT}}/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe" -mode=GenerateClangDatabase -project="{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" {{EDITOR_TARGET}} Win64 Development -Compiler={{VS_COMPILER}} -OutputDir="{{PROJECT_ROOT}}"
```
<!-- BUILD_COMMANDS_BLOCK:END -->

### ENGINE_EXTERNAL_SKILLS

프로젝트 `.hub/external-skills.md` 1절 본문이다. 근거와 규칙 충돌표는 [epic-skills.md](epic-skills.md).

<!-- ENGINE_EXTERNAL_SKILLS:BEGIN -->
Unreal은 기본으로 설치하는 외부 스킬이 없다. Epic이 내는 **Claude Code 전용 플러그인**을 **선택**으로 권한다(사용자가 원할 때만).

- 이름과 출처: `unreal-engine-skills-for-claude-code`, `https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin`, 라이선스 MIT(Epic Games).
  Claude Code 공식 마켓 `claude-plugins-official`에 올라 있다.
- 들어 있는 것: 스킬 `unreal-mcp`(MCP로 에디터를 조종하는 방법), 보조 스킬 `create-toolset`, `unreal-skill`, SessionStart 훅 하나(저장소를
  Unreal 프로젝트로 알리는 짧은 안내를 세션 시작에 넣는다). MCP 서버 설정 파일(`.mcp.json`)은 **넣지 않는다**.
- 키트와의 관계: 키트는 이미 Epic `ModelContextProtocol` 플러그인을 루트 `.mcp.json`(`unreal-mcp`, 포트 8000)과 [mcp.md](mcp.md)로 연결한다. 이 플러그인은 그
  연결을 대신하지 않고 **호출 방법 글(스킬)**만 더한다. 그래서 켜도 `.mcp.json`은 키트 것을 그대로 쓴다.
- Windows 주의: SessionStart 훅이 `bash`를 부른다. `bash`가 PATH에 없으면(Git for Windows 기본 설치는 `bash`를 PATH에 넣지 않는다 `미확인`) 훅만 안 돌고
  MCP 도구는 그대로 된다. 확인: `where bash`.
- 키트 규칙이 먼저인 곳: 이 스킬은 「Live Coding 컴파일을 에디터에서 직접 돌려라」, 「여러 에이전트가 한 에디터를 써도 된다」, 「`ModelContextProtocol.StartServer`나
  `GenerateClientConfig`를 실행하라」, 「`execute_tool_script`로 파이썬을 돌려라」라고 안내한다. 키트는 빌드·에디터 시작·재시작을 Lead만 하고(MCP 서버는
  `-ModelContextProtocolStartServer`로 켠다, 교훈 L22), 한 에디터는 한 번에 한 에이전트만 쓰며, **`GenerateClientConfig`는 실행하지 않는다**(키트 `.mcp.json`에는
  agent-audio 항목도 있어 덮어쓰면 잃는다). explorer는 읽기 도구만, 쓰기·파이썬 실행은 Lead가 승인한 범위에서만이다([mcp.md](mcp.md) 4, 7절).
- 설치와 확인(하네스마다 다르다):

{{HARNESS_UNREAL_EPIC_PLUGIN}}

- 확인 상태: 플러그인 이름, 설치 명령, 라이선스, 훅의 `bash` 요구는 2026-11-10에 저장소 README로 읽었다. 이 PC에서 설치해 보지 않았다 `미확인`.
<!-- ENGINE_EXTERNAL_SKILLS:END -->

## (d) 버전 관리, 병합할 수 없는 파일, 작업 트리 격리

- `.uasset`/`.umap`은 바이너리라 두 사람이(두 에이전트가) 같은 에셋을 고치면 한쪽을 버려야 한다. 그래서 병렬 작업은
  **파일 소유를 나눈다**: 한 지시서가 한 에셋 묶음을 갖고, 같은 에셋을 두 에이전트에게 주지 않는다. 에셋 변경은
  스크립트(`import.md`)로 하므로, 같은 에셋을 다시 만들어야 할 때도 스크립트를 다시 돌리면 된다.
- 작업 트리 격리 끔(`{{TASK_ISOLATION_ENABLED}}` = `false`). 이유(교훈 L11): 하네스의 격리 작업 공간은 저장소
  스냅숏을 만드는데, UE 저장소는 LFS 원본 아트와 `Content/`로 1 GiB 한도를 넘었다.
  게다가 격리해도 `.uasset`은 병합이 안 돼 이득이 없다. 대신 지시서마다 겹치지 않는 파일 목록을 준다.
- 에디터가 연 에셋은 에디터가 잠그고 저장할 때 덮어쓴다. 헤드리스 에셋 스크립트와 현지화 명령은 **에디터를 닫고**
  Lead가 돌린다(`editor-lifecycle.md` §4).
- `Saved/`, `Intermediate/`, `DerivedDataCache/`는 무시한다(위 gitignore). QA 기록은 `Saved/QA/`에 두고 계획 문서에는
  요약과 경로만 적는다. 오래 남겨야 할 증거는 `DOCS/`로 옮긴다.

## (e) 설치 체크리스트 (부트스트랩 6–9단계의 Unreal 부분)

앞 단계(1–5: 읽기, 질문, 사용자 층, 프로젝트 층 복사와 렌더, 자리표시자 채우기)는 `BOOTSTRAP.md`가 한다. 이 엔진에서
4단계에서 하네스 어댑터가 이 엔진 몫으로 하는 일: `rules/ue-cpp.md` 설치, `agent-blocks.md`로 역할 렌더
(`AGENT_PREFIX` = `ue`), `blender-export.md`의 `ENGINE_EXPORT_RULES`(아트를 켰을 때), 위 블록들.

### 6단계: 도구

1. `engines/unreal/tools/rebuild_editor.ps1`, `wait_log.py`, `capture_gif.py`(그리고 시험 `test_wait_log.py`), 소리를 켰을 때 `import_audio.py`를 `{{TOOLS_DIR}}/`로 복사한다.
2. 복사한 `rebuild_editor.ps1`의 `'{{UE_ROOT}}'`, `'{{EDITOR_TARGET}}'`, `'{{UE_EDITOR_EXTRA_ARGS}}'` 기본값을 채운다. `wait_log.py`, `capture_gif.py`와 `frames_to_gif.py`도 `{{TOOLS_DIR}}/`에 있는지 본다(공통 도구와 함께 복사됨).
3. 확인(에디터가 닫혀 있거나 닫혀도 되는 때, **Lead가**):
   ```bash
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/rebuild_editor.ps1 -Uproject MyGame/MyGame.uproject -QaDir MyGame/Saved/QA
   ```
   기대 출력: Build.bat이 고른 줄(` error `가 든 줄, 성공이면 없음)과 `Result: Succeeded`, 그리고 마지막 줄
   `EDITOR READY pid=<n> mcp=127.0.0.1:8000. Now make a first unreal-mcp call (list_toolsets) ...` 종료 코드 0.
   실패 처리는 `editor-lifecycle.md` §3 표.

### 7단계: MCP와 LSP

1. 엔진 플러그인 켜기와 `.mcp.json`: `mcp.md` §2–§3(플러그인 `ModelContextProtocol`, `AllToolsets`).
2. Lead가 `unreal-mcp`의 `list_toolsets`를 부른다. 그 호출이 실패하면 MCP 다시 붙이기(하네스 README 「MCP 다시 붙이기」). 확인: 응답에
   `AutomationTestToolset.AutomationTestToolset`, `EditorToolset.EditorAppToolset`, `ConfigSettingsToolset.ConfigSettingsToolset`
   이 목록에 있다.
3. clangd: `lsp-clangd.md` 전체(설치, DB 생성, `.clangd`, 하네스 LSP 설정, 확인).

### 8단계: 로그인

Unreal 몫 없음(엔진 MCP는 인증 없는 로컬 서버).

### 9단계: 확인 (Unreal 부분)

| 확인 | 명령 / 행동 | 기대 |
|---|---|---|
| 빌드 한 번 | 6단계 3번 | `Result: Succeeded`, `EDITOR READY` |
| MCP 연결 | 첫 `list_toolsets`(실패하면 MCP 다시 붙이기 뒤 다시) | 위 세 도구 모음이 보인다 |
| 자동 시험 실행 | `ue-qa`에게 지시: `DiscoverTests` → `ListTests {nameFilter: "{{ENGINE_TEST_FILTER}}"}` | 목록이 나온다(시험이 아직 없으면 0개, 오류 아님) |
| 규칙 전달 | `ue-explorer` 시험 실행: "`ue-cpp` 규칙의 첫 줄과 공통 규칙의 Editor lifecycle 줄을 그대로 인용하라" | 영어로 두 줄을 인용한다 |
| 글자 규칙 | 설치된 `no-em-dash-in-game-text` 규칙의 정규식이 `{{TEXT_LITERAL_REGEX}}` 값으로 채워졌다 | `BOOTSTRAP.md` 9.1의 1번(자리표시자 없음)과 어댑터 `--check` |
| clangd | `lsp-clangd.md` §5 | 정의 위치가 `grep` 결과와 같다 |

## (f) 빈 항목

계약(`engines/README.md` §2)의 항목 중 Unreal에서 비었거나 대체한 것.

| 항목 | 상태 | 이유 / 대신 할 일 |
|---|---|---|
| `ENGINE_MCP_BLOCK` | 비움 | 루트 `.mcp.json`(`ENGINE_ROOT_MCP_JSON`)에 둔다 |
| 여러 플레이어 PIE를 MCP로 시작 | 없음 | `StartPIE`는 한 세션만. 여러 플레이어는 C++ 자동 시험이 `ULevelEditorPlaySettings`를 바꿔 시작한다(`testing.md` §4) |
| 지정 시간 VFX 캡처 도구 | 없음 | `CaptureViewport`는 현재 화면만. 필요하면 만든다(`vfx-niagara.md` §5) |
| 데디케이티드 서버 빌드 | 다루지 않음 | 예시 프로젝트에서 리슨 서버만 썼다. 필요하면 `<Game>Server.Target.cs`와 소스 빌드 엔진이 필요하다. `미확인`: https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-dedicated-servers-in-unreal-engine |
| macOS·Linux | 다루지 않음 | 모든 명령은 Windows에서만 확인했다 |
