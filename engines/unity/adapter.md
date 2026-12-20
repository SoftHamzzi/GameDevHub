# Unity 어댑터 (`engines/unity/`)

이 폴더는 Unity 프로젝트에 이 키트를 설치할 때 쓰는 엔진 부분 전부다. 계약은 `engines/README.md`이고,
파일 목록(F1~F17)과 슬롯 형식(`<!-- NAME:BEGIN -->` / `<!-- NAME:END -->`)은 그 문서를 따른다.
부트스트랩 1단계에서 Lead는 이 파일을 처음부터 끝까지 읽는다.

> **확인 상태.** 이 어댑터의 Unity 사실은 공식 문서와 Unity CLI 문서에서 읽은 것이고, 실제 Unity 6.3
> 설치에서 돌려 본 것이 아니다(2026-11-08 기준, 키트 작성 기계에 Unity가 없다). 그래서 Unity 동작에 관한
> 줄에는 `미확인`과 출처 URL을 붙였다. 첫 Unity 프로젝트에서 확인한 줄은 `미확인`을 지우고 확인 날짜를
> 적는다(맨 아래 「빈 항목」 표의 「확인 방법」). 스크립트(`tools/*.py`)는 가짜 입력으로 실행을 확인했다.

## 1. 한눈에 보기

| 항목 | Unity 기본값 | 이유(짧게) | 자세히 |
|---|---|---|---|
| 언어 | C# (`.cs`), 주석 `//` | Unity의 유일한 게임 코드 언어 | [rules/unity-csharp.md](rules/unity-csharp.md) |
| 엔진 버전 | Unity 6.3 LTS (`6000.3.x`) | 2027년 12월까지 지원되는 최신 LTS. 6.0 LTS는 2026년 10월 지원 종료 | [build.md](build.md) |
| 빌드(=컴파일) | 열린 에디터에 `unity recompile` (Lead만) | Unity는 에디터가 스크립트를 스스로 다시 컴파일한다. 따로 "에디터 빌드"가 없다 | [build.md](build.md) |
| 에디터 조종 | 공식 Unity CLI(`unity`) + `com.unity.pipeline` 패키지, bash로 호출 | 셸이 있는 에이전트에겐 Unity 문서가 MCP보다 CLI를 권한다. 종료 코드와 JSON이 있다 | [editor-lifecycle.md](editor-lifecycle.md) |
| MCP | 기본 **없음**. 선택: `unity mcp`(공식, stdio) | MCP 도구는 모든 에이전트에게 열린다(에이전트별로 막을 수 없음). Lead와 QA는 bash로 같은 일을 한다 | [mcp.md](mcp.md) |
| 시험 | Unity Test Framework(NUnit), EditMode / PlayMode | Unity 기본 시험 도구, 결과는 NUnit 3 XML | [testing.md](testing.md) |
| 여러 플레이어 | Multiplayer Play Mode(MPPM) 2.0, 에디터 플레이어 최대 4 | 한 기계에서 4인 시험 | [testing.md](testing.md) |
| 수명 주기 | Lead만 열고 닫고 다시 컴파일. 하위 에이전트는 "not built" | 교훈 L21 | [editor-lifecycle.md](editor-lifecycle.md) |
| 가져오기(import) | FBX, Blender에서 `--preset unity` | Unity에서 가장 안정적인 모델 형식 | [import.md](import.md), [blender-export.md](blender-export.md) |
| 데이터 | ScriptableObject 에셋(`.asset`) | 코드와 분리된 YAML 텍스트 에셋, diff 가능 | [data-driven.md](data-driven.md) |
| 현지화 | `com.unity.localization` String Table Collection | Unity 공식 현지화, CSV 내보내기·가져오기 | [localization.md](localization.md) |
| 오디오 | AudioClip + Audio Random Container(Unity 6) | 변주 재생이 엔진에 내장 | [audio.md](audio.md) |
| 언어 서버 | OmniSharp. 대안 csharp-ls | 이름 `omnisharp`의 잘 알려진 기본값(`.cs`, `*.sln`)이 있어 경로만 주면 된다 | [lsp.md](lsp.md) |
| VFX | VFX Graph(GPU) / Particle System(CPU) | URP·HDRP 표준 | [vfx-graph.md](vfx-graph.md) |
| 화면 글자 em dash 검사 | 문자열 리터럴과 텍스트 YAML 줄 | 교훈: 화면 글자에 em dash 금지 규칙 | [text-regex.md](text-regex.md) |
| QA 함정 | 기록 없음(첫 프로젝트에서 채움) | 교훈 L25 형식으로 쌓는다 | [qa-quirks.md](qa-quirks.md) |
| 작업 트리 격리(`TASK_ISOLATION_ENABLED`) | **끔** | 아래 3.4 | 3.4절 |

## 2. 자리표시자 값

이름의 정의(뜻, 예, 비밀 여부)는 루트 `PLACEHOLDERS.md`가 원본이다. 이 표는 Unity에서 **무슨 값을 넣는지**와
**어떻게 알아내는지**만 적는다. "새"라고 표시한 이름은 Unity 어댑터가 새로 만든 것이고 정의는 루트
`PLACEHOLDERS.md`에 있다.

| 자리표시자 | Unity 값 / 채우는 방법 | 예 |
|---|---|---|
| `{{ENGINE}}` | `Unity` | `Unity` |
| `{{ENGINE_VERSION}}` | `ProjectSettings/ProjectVersion.txt`의 `m_EditorVersion` 값. 새 프로젝트면 사용자에게 묻고 기본은 최신 6.3 LTS | `6000.3.28f1` |
| `{{ENGINE_LANGUAGE}}` | `C#` | `C#` |
| `{{ENGINE_ID}}` | `unity`(키트 엔진 폴더 이름, `check_inventory.py --engine` 값) | `unity` |
| `{{ENGINE_PROJECT_FILE}}` | Unity에는 프로젝트 파일이 없다. 버전을 고정하는 `{{UNITY_PROJECT_DIR}}/ProjectSettings/ProjectVersion.txt`를 쓴다 | `ProjectSettings/ProjectVersion.txt` |
| `{{UNITY_PROJECT_DIR}}` (새) | 저장소 루트에서 Unity 프로젝트 폴더(그 안에 `Assets/`, `ProjectSettings/`)까지의 상대 경로. 루트 자체면 `.` | `.` 또는 `Game` |
| `{{UNITY_PROJECT_PATH}}` (자동) | 값 파일에 적지 않는다. `tools/render.py`가 `{{PROJECT_ROOT}}`와 `{{UNITY_PROJECT_DIR}}`로 만든다(`.`이면 `{{PROJECT_ROOT}}` 그대로라 끝에 `/.`이 붙지 않는다) | `C:/Work/MyGame` |
| `{{UNITY_BUILD_TARGET}}` (새) | 플레이어 빌드 대상(BOOTSTRAP 질문 14). 기본 `StandaloneWindows64`, 웹 게임은 `WebGL` | `StandaloneWindows64` |
| `{{UNITY_BUILD_OUTPUT}}` (새) | 플레이어 빌드 출력(질문 14). Windows는 `.exe` 파일, WebGL은 폴더. 기본 `{{PROJECT_ROOT}}/Builds/Win64/{{GAME_NAMESPACE}}.exe` | `C:/Work/MyGame/Builds/Win64/MyGame.exe` |
| `{{UNITY_SLN}}` (새) | 에디터가 만드는 솔루션 파일의 절대 경로: `{{UNITY_PROJECT_PATH}}/<프로젝트 폴더 이름>.sln`. 에디터를 한 번 연 뒤 `glob`로 확인 | `C:/Work/MyGame/MyGame.sln` |
| `{{GAME_NAMESPACE}}` (새) | 게임 C# 루트 네임스페이스이자 어셈블리 이름 앞부분. 사용자에게 묻는다(기본: `{{GAME_TITLE}}`에서 공백·기호를 뺀 PascalCase) | `MyGame` |
| `{{AGENT_PREFIX}}` | `unity` | `unity-worker` |
| `{{SOURCE_GLOB}}` | `{{UNITY_PROJECT_DIR}}`가 `.`이면 `Assets/**/*.cs`, 아니면 `<dir>/Assets/**/*.cs` (`./`로 시작하지 않게) | `Assets/**/*.cs` |
| `{{SOURCE_EXT}}` | `.cs` | `.cs` |
| `{{COMMENT_PREFIX}}` | `//` | `//` |
| `{{TEXT_LITERAL_REGEX}}` | [text-regex.md](text-regex.md) 1절의 정규식 한 줄을 그대로 | (길다) |
| `{{GAME_TEXT_GLOBS}}` | `{{SOURCE_GLOB}}` 값을 따옴표로 감싼 것. 씬·프리팹·UXML까지 넓히는 선택은 [text-regex.md](text-regex.md) 2절 | `"Assets/**/*.cs"` |
| `{{ENGINE_MCP_URL}}` | `해당 없음`(기본 MCP 없음). `unity mcp`를 켜면 명령 `unity mcp --project-path "{{UNITY_PROJECT_PATH}}"` | `해당 없음` |
| `{{LSP_EXE}}` | OmniSharp 실행 파일 절대 경로([lsp.md](lsp.md) 2절에서 설치). 슬래시(`/`)로 쓴다 | `C:/Tools/omnisharp/OmniSharp.exe` |
| `{{EDITOR_TARGET}}` | `해당 없음` (Unity에는 에디터 빌드 대상이 없다) | `해당 없음` |
| `{{UNITY_EXE}}` | 에디터 실행 파일 절대 경로. `unity editors -i --long`의 해당 버전 경로, 또는 Hub 기본 `C:/Program Files/Unity/Hub/Editor/<버전>/Editor/Unity.exe`. CLI가 없을 때의 batch 경로에만 쓴다 | `C:/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe` |
| `{{UNITY_CLI}}` (새) | Unity CLI 명령. `where unity`가 찾으면 `unity`, 아니면 그 절대 경로 | `unity` |
| `{{ENGINE_TEST_FILTER}}` | 이 프로젝트 시험만 고르는 이름 접두사: `{{GAME_NAMESPACE}}.Tests` (`unity test --filter`, `-testFilter`가 받는 값) | `MyGame.Tests` |
| `{{PERF_TARGET}}` | 프로젝트 값(사용자 답). 엔진 폴더는 측정 방법만 준다: [testing.md](testing.md) 9절(Profiler + 개발 빌드) | `GTX 1060, 1080p 60 fps` |
| `{{LEAD_BUILD_CMD}}` | `python "{{TOOLS_DIR}}/unity_lead_rebuild.py" --project "{{UNITY_PROJECT_PATH}}"` | |
| `{{BUG_INDEX_CMD}}` | `python "{{TOOLS_DIR}}/bug_index.py" --src "{{UNITY_PROJECT_DIR}}/Assets" --ext .cs --comment "//"` (`{{UNITY_PROJECT_DIR}}`가 `.`이면 `--src Assets`) | |
| `{{STATUS_CHECK_CMD}}` | `python "{{TOOLS_DIR}}/status_check.py"` (`--check` 없이) | |
| `{{ENGINE_CODE_RULE}}` | `` `{{rule:unity-csharp}}` `` (백틱 포함) | |
| `{{DATA_ASSET_KINDS}}` | `ScriptableObject assets (.asset)` | |
| `{{TASK_ISOLATION_ENABLED}}` | `false`: Library/ 캐시가 체크아웃마다 따로 생겨 매번 전체 재가져오기가 일어나고, 에디터 하나가 프로젝트 경로 하나를 잡으며, 씬·프리팹 YAML은 줄 단위 병합이 안 된다(3.4절, 교훈 L11) | `false` |

`{{PROJECT_ROOT}}`, `{{TOOLS_DIR}}`, `{{GAME_TITLE}}`, `{{SOURCE_ART_DIR}}`, `{{SOURCE_AUDIO_DIR}}`,
`{{NETWORK_MODEL}}`은 엔진 무관 이름이라 루트 `PLACEHOLDERS.md`에서 채운다. Unity 쪽 권장값:
`{{TOOLS_DIR}}` = 저장소 루트의 `Tools/` (Unity 프로젝트 **밖**. `Assets/` 안에 `.py`를 두면 Unity가 에셋으로
가져와 `.meta`를 만든다).

## 3. 버전 관리

### 3.1 Unity 프로젝트 설정 (처음 한 번, 사용자 또는 Lead가 에디터에서)

- **Edit > Project Settings > Editor > Asset Serialization Mode = Force Text.** 씬·프리팹·에셋이 YAML 텍스트로
  저장돼 diff와 Smart Merge가 된다. Unity 6 기본값이 Force Text다(미확인,
  https://docs.unity.com/en-us/engine/6000.0/manual/get-started/project-configuration/version-control/smart-merge.md).
- **Version Control Mode = Visible Meta Files.** `.meta`가 보이는 파일로 남아 git에 들어간다. `.meta`에는 GUID가
  있어서, 잃어버리면 그 에셋을 가리키는 모든 참조가 끊긴다. 그래서 `.meta`는 항상 짝 파일과 같이 커밋·이동·삭제한다.

### 3.2 `.gitignore` 블록

출처: GitHub 공식 템플릿 https://raw.githubusercontent.com/github/gitignore/main/Unity.gitignore (2026-11-08에 읽음).
`{{UNITY_PROJECT_DIR}}`가 `.`이 아니면 앞의 `/`를 `/<dir>/`로 바꾼다(부트스트랩 5단계). 언어 서버 파일
(`*.csproj`, `*.sln`)도 여기 들어간다: 에디터가 매번 다시 만드는 파일이기 때문이다.

## ENGINE_GITIGNORE_BLOCK

<!-- ENGINE_GITIGNORE_BLOCK:BEGIN -->
# Unity (engines/unity/adapter.md; source: github/gitignore Unity.gitignore)
/[Ll]ibrary/
/[Tt]emp/
/[Oo]bj/
/[Bb]uild/
/[Bb]uilds/
/[Ll]ogs/
/[Uu]ser[Ss]ettings/
/[Mm]emory[Cc]aptures/
/[Rr]ecordings/
/[Aa]ssets/AssetStoreTools*
/[Aa]ssets/_Recovery/
/[Aa]ssets/**/*.blend1
# IDE / language-server files the Editor regenerates
.vs/
.idea/
*.csproj
*.unityproj
*.sln
*.slnx
*.suo
*.tmp
*.user
*.userprefs
*.pidb
*.booproj
*.svd
*.pdb
*.mdb
*.opendb
*.VC.db
*.pidb.meta
*.pdb.meta
*.mdb.meta
# Build and crash artefacts
sysinfo.txt
mono_crash.*
*.apk
*.aab
*.unitypackage
*.unitypackage.meta
*.app
crashlytics-build.properties
# Addressables build output
/[Aa]ssets/[Ss]treamingAssets/aa.meta
/[Aa]ssets/[Ss]treamingAssets/aa/*
<!-- ENGINE_GITIGNORE_BLOCK:END -->

### 3.3 LFS 블록과 병합 안 되는 파일

`{{SOURCE_ART_DIR}}`(Blender 원본 등)의 LFS 패턴은 core가 이미 넣는다. 이 블록은 **`Assets/` 안의 큰 바이너리**만
더한다. 지키는 것:

- `.unity`, `.prefab`, `.asset`, `.mat`, `.anim`, `.controller`, `.meta`는 **LFS에 넣지 않는다.** 텍스트 YAML이고,
  Smart Merge(UnityYAMLMerge)가 git의 병합 도구로 읽어야 하기 때문이다(LFS 포인터는 병합할 수 없다). 출처:
  Unity CLI version-control 참조 https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/version-control.md
- 이미 커밋된 바이너리를 LFS로 옮길 때는 `unity vcs git migrate-lfs`가 이 저장소에 맞는 명령을 **출력만** 한다.
  역사를 다시 쓰는 일이므로 사용자 확인 후 사람이 실행한다(미확인, 같은 출처).

## ENGINE_LFS_BLOCK

<!-- ENGINE_LFS_BLOCK:BEGIN -->
# Unity binary assets inside Assets/ (engines/unity/adapter.md)
*.fbx filter=lfs diff=lfs merge=lfs -text
*.png filter=lfs diff=lfs merge=lfs -text
*.tga filter=lfs diff=lfs merge=lfs -text
*.psd filter=lfs diff=lfs merge=lfs -text
*.exr filter=lfs diff=lfs merge=lfs -text
*.wav filter=lfs diff=lfs merge=lfs -text
*.ogg filter=lfs diff=lfs merge=lfs -text
*.ttf filter=lfs diff=lfs merge=lfs -text
*.otf filter=lfs diff=lfs merge=lfs -text
# Unity YAML stays text so UnityYAMLMerge can merge it
*.unity merge=unityyamlmerge eol=lf
*.prefab merge=unityyamlmerge eol=lf
*.asset merge=unityyamlmerge eol=lf
*.meta merge=unityyamlmerge eol=lf
<!-- ENGINE_LFS_BLOCK:END -->

`merge=unityyamlmerge` 줄은 git 설정에 그 이름의 병합 도구가 있어야 동작한다. 설정은 Lead가 한 번:

```bash
unity vcs merge-setup --project-path "{{UNITY_PROJECT_PATH}}"
unity vcs merge-setup --check --project-path "{{UNITY_PROJECT_PATH}}"
```

- 예상 출력: `--check`가 종료 코드 0(할 일 없음). 4면 아직 남은 설정이 있다는 뜻이니 첫 명령을 다시 본다(미확인,
  위 version-control 출처).
- CLI가 없으면 수동: `git config merge.unityyamlmerge.driver "'<에디터 폴더>/Data/Tools/UnityYAMLMerge.exe' merge -p %O %B %A %A"`
  (`<에디터 폴더>` = `{{UNITY_EXE}}`가 들어 있는 `Editor` 폴더)
  (미확인, https://docs.unity.com/en-us/engine/6000.0/manual/get-started/project-configuration/version-control/smart-merge.md).
- 그래도 씬·프리팹 충돌은 **사람이 판단**한다. 같은 씬·프리팹을 두 에이전트에게 동시에 맡기지 않는다(브리핑에서 파일 소유를 나눈다).

병합할 수 없는(또는 사실상 못 하는) 파일: `.unity`(씬), `.prefab`, `ProjectSettings/*.asset`, `Packages/packages-lock.json`,
Lighting 데이터(`LightingData.asset`), 모든 바이너리. 이 파일은 한 작업에 한 명만 고친다.

### 3.4 하위 에이전트 작업 트리 격리 권고: 끔

작업 트리 격리(하네스 설정, 하네스 README 「역할과 모델」)는 하위 에이전트마다 작업 트리 복사본을 준다. Unity에서는 끈다. 이유:

1. **Library/ 캐시.** Unity는 프로젝트 폴더마다 `Library/`에 가져온 에셋 캐시를 만든다. 복사본마다 처음부터
   다시 가져오므로 수 분~수십 분이 걸리고 수 GB를 쓴다.
2. **에디터 하나 = 프로젝트 경로 하나.** Lead가 연 에디터는 원본 경로만 본다. 복사본에서 한 변경은 에디터·QA가 보지 못한다.
3. **병합.** 복사본의 결과를 합칠 때 씬·프리팹 YAML 충돌이 생긴다. Smart Merge가 있어도 같은 오브젝트를 둘이
   고치면 사람이 골라야 한다.

교훈 L11(Unreal: 저장소+LFS가 스냅숏 한도 1 GiB를 넘고 `.uasset`은 병합 불가 → 격리 끔, 병렬 브리핑은 파일을
겹치지 않게)은 "Unity는 텍스트 에셋이라 격리가 될 수도 있다"는 추론을 남겼다. 위 1, 2번 때문에 Unity도 끄는 것이
기본이다. 대신 브리핑에서 **파일 소유를 겹치지 않게** 나눠 병렬로 돌린다(L11과 같은 방식).

## 4. 설치 점검표 (부트스트랩 6~9단계)

순서대로 한다. 각 줄에 예상 결과와 실패 시 할 일이 있다. Lead가 하는 일(에디터 열기·닫기·컴파일)은 Lead만 한다.

### 6단계: 도구

| # | 할 일 | 예상 결과 | 실패하면 |
|---|---|---|---|
| 6.1 | `engines/unity/tools/*.py`를 `{{TOOLS_DIR}}/`로 복사 | `{{TOOLS_DIR}}/unity_lead_rebuild.py` 등 7개(공식 스킬 설치기 `install_official_skills.py`와 그 시험 포함) | 경로 확인 |
| 6.2 | `engines/unity/tools/*.cs` 두 개를 `{{UNITY_PROJECT_DIR}}/Assets/Editor/Kit/`로, 부트스트랩 시험 두 파일을 `{{UNITY_PROJECT_DIR}}/Assets/Tests/EditMode/`로 복사(BOOTSTRAP 6단계 블록이 한다, testing.md 4.1절) | `ColliderNamingPostprocessor.cs`, `AudioImportPostprocessor.cs`, `{{GAME_NAMESPACE}}.Tests.EditMode.asmdef`, `KitBootstrapTests.cs` | `Editor` 폴더 이름이 정확해야 플레이어 빌드에서 빠진다 |
| 6.3 | `python "{{TOOLS_DIR}}/parse_nunit.py" --help` 등 6개 `--help`(BOOTSTRAP 9단계 목록) | 각 `usage:` 로 시작, 종료 0 | Python 3.11+ 확인(`python --version`) |
| 6.4 | `{{BUG_INDEX_CMD}} --check` | 계획이 비어 있으면 종료 0 | `--src` 폴더가 없으면 종료 2: `{{UNITY_PROJECT_DIR}}` 값 확인 |
| 6.5 | Unity CLI 설치. **Windows 전용 길**: `winget install Unity.CLI` 또는 PowerShell `irm https://unity.com/install.ps1 \| iex`. macOS·Linux: 출처의 Unity CLI 설치 안내에 그 OS 방법이 있으면 그것을 쓴다(**미확인**: 키트는 Windows 밖에서 확인하지 않았다) | `unity --version`이 버전 출력 | PATH 갱신을 위해 새 터미널(AI 도구의 셸)에서 다시. 그래도 없으면 `{{UNITY_CLI}}`에 절대 경로 |
| 6.6 | `unity auth login` (사용자가 브라우저에서) 후 `unity license status` | 유효한 라이선스 표시 | 라이선스 없음이면 사용자가 Hub에서 Personal 활성화. 키·계정 정보는 어디에도 적지 않는다 |
| 6.7 | 에디터 설치 확인: `unity editors -i` (`unity editors list`는 없는 명령: CLI 1.0.0-beta.17에서 `알 수 없는 명령 'list'`, 2026-11-10 확인) | `{{ENGINE_VERSION}}` 줄 | `unity install {{ENGINE_VERSION}}` (수 GB, 사용자 확인 후) |
| 6.8 | **에디터를 처음 열기 전에** `unity pipeline install --project-path "{{UNITY_PROJECT_PATH}}"` | `Packages/manifest.json`에 `com.unity.pipeline` | 열린 에디터에 넣었다면 `STATUS_PIPELINE_LOAD_PENDING`: 사용자가 에디터 창을 한 번 클릭(포커스)한다 |
| 6.9 | Unity 공식 스킬 설치(기본 켜짐, 끄는 법은 아래 `ENGINE_EXTERNAL_SKILLS`). 프로젝트의 `.hub/external-skills.md` 1절을 따른다 | 설치기 끝 줄 `official-skills OK (N skills, commit fb5e63e2f3, ...)`와 하네스별 확인 | omp는 2026-11-10 SampleUnityProject에서 확인(34개). 다른 하네스는 미확인. 세부와 규칙 충돌표: [official-skills.md](official-skills.md) |

출처(6.5~6.8): https://docs.unity.com/en-us/unity-cli/reference/editor-project-commands.md ,
https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/SKILL.md (미확인: 이 기계에서 실행하지 않음).

### 7단계: MCP와 LSP

| # | 할 일 | 예상 결과 | 실패하면 |
|---|---|---|---|
| 7.1 | 하네스 MCP 설정: 아래 `ENGINE_MCP_BLOCK`(기본 빈 블록). 엔진 MCP를 켜려면 [mcp.md](mcp.md) 3절 | Unity 항목 없음이 정상 | 다른 MCP(agent-audio 등)는 core 문서대로, 하나씩 쓰임새를 보고 판단(교훈 L16) |
| 7.2 | OmniSharp 설치와 하네스 LSP 설정의 `LSP_BLOCK` | [lsp.md](lsp.md) 4절의 확인 출력 | lsp.md 5절 |
| 7.3 | 에디터에서 Preferences > External Tools > External Script Editor 지정 후 "Regenerate project files" (Lead가 사용자에게 부탁) | `{{UNITY_SLN}}` 생성 | lsp.md 3절 |

## ENGINE_MCP_BLOCK

기본은 빈 블록이다. 이유는 [mcp.md](mcp.md) 1절. 켜는 경우의 정확한 줄도 mcp.md 3절에 있다.

<!-- ENGINE_MCP_BLOCK:BEGIN -->
<!-- ENGINE_MCP_BLOCK:END -->

## ENGINE_ROOT_MCP_JSON

Unity는 루트 `.mcp.json`을 쓰지 않는다(빈 블록).

<!-- ENGINE_ROOT_MCP_JSON:BEGIN -->
<!-- ENGINE_ROOT_MCP_JSON:END -->

## LSP_BLOCK

멤버 이름 `omnisharp`는 잘 알려진 기본값(`.cs`, 루트 표시 `*.sln`)을 뜻한다(`fileTypes`, `rootMarkers`를 생략한 멤버, `harness/README.md` §5.1).
여기서는 실행 파일 경로만 실제 경로로 바꾼다(PATH의 이름에 기대지 않는다: 교훈 L15). 인자는 OmniSharp 기본 인자를
그대로 적는다(`$PID`는 LSP 클라이언트의 프로세스 번호 자리, `harness/README.md` §5.1).

<!-- LSP_BLOCK:BEGIN -->
    "omnisharp": {
      "command": "{{LSP_EXE}}",
      "args": ["-z", "--hostPID", "$PID", "--encoding", "utf-8", "--languageserver"]
    }
<!-- LSP_BLOCK:END -->

## ENGINE_EXTERNAL_SKILLS

프로젝트 `.hub/external-skills.md` 1절 본문이다. 근거와 전체 표는 [official-skills.md](official-skills.md).

<!-- ENGINE_EXTERNAL_SKILLS:BEGIN -->
Unity 공식 스킬(Unity Technologies, 라이선스 Unity Companion License)을 **기본으로 설치한다**. 끄려면 위 `OFFICIAL_SKILLS`.

- 출처: `https://github.com/Unity-Technologies/unity-agent-plugin`의 `skills/` 폴더, 커밋 `fb5e63e2f37ae4c9dbb2b6ba7de5e83d24bdf498`
  (2026-11-06, 플러그인 0.1.9-beta로 고정). 같은 스킬이 `Unity-Technologies/skills`(`npx skills add`)에도 있다. 키트는 Node 없이 고정 커밋을
  받는 설치기 `$KIT/engines/unity/tools/install_official_skills.py`를 쓴다(복사, 심볼릭 링크 아님: Windows).
- 라이선스: Unity Companion License(Unity 프로젝트에서 쓰는 조건). 그래서 키트 zip에 넣지 않고, **이 프로젝트의 하네스 스킬 폴더**에 받는다
  (사용자 폴더에 깔면 이 PC의 다른 프로젝트에도 보인다. Mixdog만 예외로 사용자 폴더 플러그인). 설치기가 그 폴더에 `.gitignore`를 써서 Unity 스킬은
  커밋되지 않는다. 새로 클론한 PC는 설치기를 다시 돌린다. 게임 저장소를 공개할 때 이 스킬 폴더를 넣지 않는다.
- 필요한 것: Unity CLI(`unity --version`, 어댑터 6.5), 프로젝트의 `com.unity.pipeline` 패키지(6.8, Unity 6+), 에디터가 열려 있을 때 에디터를 조종하는 스킬이
  동작한다. 에디터는 Lead만 연다.
- 설치와 확인(하네스마다 다르다):

{{HARNESS_UNITY_SKILLS_INSTALL}}

- 스킬이 키트 규칙과 부딪히는 곳(키트 규칙이 이긴다):

| 스킬이 시키는 것 | 키트가 하는 것 |
|---|---|
| `unity-cli`, `unity-pipeline`: 「에디터가 열려 있으면 직접 조종하라」, `unity open`, `recompile`, `build`, `run`, `unity editors install` | 에디터 시작·종료·컴파일·빌드는 **Lead만**. 하위 에이전트는 `editor-lifecycle.md` 6절 표의 명령만 쓴다. 에디터가 없으면 blocked로 보고한다 |
| `new-unity-project`(「기본 경로로 진행」), `craft-game-floors`(미술 스타일, 메뉴, 소리), `setup-multiplayer-services`(호스팅 방식), `build-live-game`, `implement-in-app-purchases` | 후보로만 읽는다. 네트워크 방식, 결제, 서비스, 미술은 사용자가 고른다(설계 문서의 `미정`은 채우지 않는다) |
| 같은 스킬들이 제안하는 가격, 확률, 보상, 비용 곡선 | 밸런스 수치는 사람이 정한다. DataAsset에 넣지 않고 `미정`으로 둔다 |
| `unity bug`(로그를 Unity로 보낸다), `unity plugin install <id>`(카탈로그 플러그인), `unity skill install`, `unity setup <도구>`, `unity mcp configure`, `unity self-update` | 사용자가 시킬 때만. `unity mcp configure`는 쓰지 않는다([mcp.md](mcp.md) 3절). 스킬 설치는 위 설치기가 한다 |
| 스킬이 `Assets/`나 `Packages/manifest.json`을 고치라고 함 | 코드·텍스트 에셋은 worker가 파일로, 패키지와 에디터 쪽 변경은 Lead 승인 뒤. 큰 변경 전에 커밋한다(Unity README의 권고와 같다) |

- 확인 상태: 설치 명령과 고정 커밋은 2026-11-10에 Unity 문서와 저장소로 읽었다. omp는 2026-11-10 실제 프로젝트에서 설치와 스킬 목록까지 확인했다
  (`official-skills.md` 6절). Claude Code, Codex, Mixdog에서 하네스가 스킬을 읽는지는 `미확인`: 처음 설치한 프로젝트가 아래 확인을 돌리고 6절에 적는다.
<!-- ENGINE_EXTERNAL_SKILLS:END -->

### 8단계: 로그인

엔진 쪽 추가 로그인은 6.6의 `unity auth login` 하나다. 사용자가 직접 입력하고, 토큰은 Unity CLI의 저장소에만
남는다. 키트·프로젝트 파일에는 아무것도 적지 않는다.

### 9단계: 확인 (Lead)

| # | 명령 | 예상 결과 | 실패하면 |
|---|---|---|---|
| 9.1 | `{{LEAD_BUILD_CMD}} --open` | `$ unity status ...`, `$ unity open ...`, 마지막 줄 `REBUILD OK: compiled (N warning(s))`, 종료 0 | 종료 3 `NOT READY`: 대화상자(`unity command editor dialog`), "Enter Safe Mode?"(사용자가 답함), 패키지 미로딩(창 포커스). 종료 1: 컴파일 오류 목록을 worker에게 |
| 9.2 | `unity status --project-path "{{UNITY_PROJECT_PATH}}" --format json` | `data.items[0].state`가 `ready` | editor-lifecycle.md 5절 |
| 9.3 | `unity command editor status --project-path "..."` | `playMode`가 `stopped` | 사용자가 플레이 중이면 끝날 때까지 기다린다 |
| 9.4 | 부트스트랩 시험 하나(6단계가 설치, testing.md 4.1절)를 돌린다. 에디터가 열려 있으므로(9.1~9.3) `{{AGENT_PREFIX}}-qa`에게 에디터 경로(testing.md 5.2절)로 위임한다. 에디터를 열 수 없을 때만 Lead가 직접 `python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode EditMode --filter "{{ENGINE_TEST_FILTER}}"` (5.1절, batch 에디터를 띄우므로 Lead만) | 시험 1개 통과(`unity_test.py`면 `PASSED: 1 passed ...`). 미확인: 실제 설치에서 돌리지 않음 | testing.md 5절. 컴파일 오류면 asmdef와 `.cs` 네임스페이스가 `{{ENGINE_TEST_FILTER}}`로 시작하는지 |

## BUILD_COMMANDS_BLOCK

`CLAUDE.md` 「Build commands」 절 본문이다.

<!-- BUILD_COMMANDS_BLOCK:BEGIN -->
Engine: Unity {{ENGINE_VERSION}} (pinned in `{{UNITY_PROJECT_DIR}}/ProjectSettings/ProjectVersion.txt`).
Unity project folder: `{{UNITY_PROJECT_DIR}}` (holds `Assets/`, `Packages/`, `ProjectSettings/`).
Unity has no separate editor build: the open Editor recompiles C# itself. The Lead alone runs these;
subagents report "not built" (`{{rule:unity-csharp}}`, `{{HARNESS_SHARED_RULES_FILE}}`).

```bash
# Compile check in the running Editor (Lead only). Exit 0 ok, 1 compile errors, 3 no ready Editor.
{{LEAD_BUILD_CMD}}
# Same, opening the Editor first when none is running (Lead only)
{{LEAD_BUILD_CMD}} --open
# Restart the Editor after package or project-setting changes (Lead only; saves first)
{{LEAD_BUILD_CMD}} --mode restart --save
# Editor state (anyone may read)
unity status --project-path "{{UNITY_PROJECT_PATH}}" --format json
# Tests with NO Editor open on the project (Lead only: starts a batch Editor): EditMode, then PlayMode
python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode EditMode --filter "{{ENGINE_TEST_FILTER}}"
python "{{TOOLS_DIR}}/unity_test.py" --project "{{UNITY_PROJECT_PATH}}" --mode PlayMode --filter "{{ENGINE_TEST_FILTER}}"
# Player build, only when a plan asks for one (Lead only)
python "{{TOOLS_DIR}}/unity_build.py" --project "{{UNITY_PROJECT_PATH}}" --target {{UNITY_BUILD_TARGET}} --output "{{UNITY_BUILD_OUTPUT}}"
```
<!-- BUILD_COMMANDS_BLOCK:END -->

`ENGINE_LIFECYCLE_LINES`(Lead `AGENTS.md`의 「Editor lifecycle (Lead only)」 줄)는 계약대로
[agent-blocks.md](agent-blocks.md)에 있다.

## 5. 빈 항목

실제 Unity 설치에서 확인하지 못한 것과, 프로젝트가 정해야 하는 것. 확인하면 해당 문서의 `미확인`을 지우고 이 표에서
줄을 지운다.

| 항목 | 지금 상태 | 확인 방법 | 문서 |
|---|---|---|---|
| Unity CLI 명령 전체(`recompile`, `status --until-ready --timeout`, `close`, `command editor save_all`, `command test run`) | 공식 CLI 문서와 Unity skills 저장소 참조로만 확인 | 첫 프로젝트에서 9단계를 실행하고 출력 저장 | build.md, editor-lifecycle.md |
| `unity command test run` 매개변수 이름(모드, 필터, 결과 파일) | 모름 | `unity command --detail full --format json`에서 `test run` 항목 읽기 | testing.md 5절 |
| `ColliderNamingPostprocessor.cs`, `AudioImportPostprocessor.cs` 컴파일·동작 | 문서 API로만 작성 | 6.2 복사 후 9.1 컴파일, 시험 FBX 하나 가져오기 | import.md, audio.md |
| Audio Random Container를 스크립트로 만들기 | 6.3 스크립트 참조에 공개 API 페이지 없음(404) | 에디터 메뉴로 만들고, 스크립트 방법이 있으면 기록 | audio.md |
| OmniSharp가 Unity 생성 `.sln`을 여는지 | 모름 | lsp.md 4절 | lsp.md |
| `{{TEXT_LITERAL_REGEX}}`가 Unity YAML의 `\u2014` 이스케이프를 실제로 잡는지 | Python·JS 정규식으로는 시험함. Unity가 YAML에 비ASCII를 이스케이프하는지는 모름 | 한글·em dash가 든 TMP 텍스트를 저장하고 `.prefab`을 grep | text-regex.md |
| 네트워크 프레임워크 | 기본 제안 Netcode for GameObjects. 프로젝트가 정함 | 설계·계획에서 결정 | rules/unity-csharp.md 3절 |
| `{{PERF_TARGET}}` | 프로젝트 값 | 사용자에게 묻는다 | testing.md 9절 |
| QA 함정 | 기록 없음 | qa-quirks.md 2절 방식으로 쌓는다 | qa-quirks.md |
