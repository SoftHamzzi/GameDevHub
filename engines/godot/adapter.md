# Godot 어댑터 (Godot 4.x, GDScript 또는 C#)

부트스트랩 1단계에서 이 파일을 먼저 읽는다. 엔진 계약은 `engines/README.md`이고, 이 파일은 그 F1이다.

## 확인 상태 (먼저 읽기)

- 이 어댑터는 **조사 기반**이다. 작성할 때 이 기계에 Godot이 설치되어 있지 않았다. 그래서 Godot이 실제로
  그렇게 동작하는지 확인한 줄은 하나도 없다. 문서마다 `미확인` + 출처 URL을 그 줄에 붙였다.
- 확인한 것: `tools/*.py` 여섯 개는 Python 3.11.9에서 `--help`, 그리고 가짜 Godot 실행 파일(인자를 받아 Godot처럼
  출력·종료 코드를 흉내 내는 스크립트)과 표본 JUnit XML로 돌려 봤다. 즉 **스크립트의 판정 논리**는 확인했고,
  **실제 Godot이 그 인자에 그렇게 반응하는지**는 미확인이다.
- 기준 버전: Godot 4.7 문서(https://docs.godotengine.org/en/stable/, 2026-11 기준 stable = 4.7). 조사 당시 최신
  유지 보수판은 4.7.2(키트 작성 때 엔진 조사, 2026-11). 다른 4.x에서는 명령줄 옵션 이름이 바뀌었을 수 있다.
- 첫 실제 프로젝트에서 할 일: `adapter.md` 「설치 순서」 9단계의 확인을 하나씩 돌리고, 맞은 줄의 `미확인`을 지우고,
  틀린 줄은 고친 뒤 `qa-quirks.md`나 `rules/godot-gdscript.md`에 기록한다.

## 빈 항목 표

계약(`engines/README.md` §2)의 항목 중 Godot에 그 개념이 없거나 기본으로 비운 것.

| 항목 | 상태 | 이유와 대신 하는 일 |
|---|---|---|
| `{{ENGINE_MCP_BLOCK}}`, `{{ENGINE_ROOT_MCP_JSON}}` | 빈 블록(기본) | 공식 Godot MCP가 없다. 커뮤니티 서버는 명령줄을 감쌀 뿐이고 에디터를 띄울 수 있어 Lead 전용 수명 주기(교훈 L21)를 깬다. 대신 `tools/*.py`. 자세히 `mcp.md` |
| `{{EDITOR_TARGET}}` | `해당 없음` | Godot은 에디터를 빌드하지 않는다(배포된 실행 파일을 쓴다). C#도 솔루션 빌드이지 에디터 대상이 아니다 |
| F7 `qa-quirks.md`의 함정 목록 | 「기록 없음」 | 실제 QA를 아직 안 돌렸다. 기록 방법만 있다 |
| F11 규칙 파일의 「반복 빌드 실수」 | 빈 절 + 기록 규칙 | 교훈 L23의 목록은 실제 실수에서만 생긴다. 지어내지 않는다 |
| C# 언어 서버 | 기본 없음 | Godot 에디터 LSP는 GDScript 전용. C#은 선택 사항(`lsp.md` §5) |

## 한눈에 보기

| 영역 | Godot 기본값 | 이유 | 상세 |
|---|---|---|---|
| 언어 | GDScript(기본) 또는 C# | GDScript는 에디터만 있으면 되고 빌드가 없다. C#은 .NET 판 Godot + .NET SDK가 필요하고 웹 내보내기가 안 된다(미확인, https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html) | `rules/godot-gdscript.md` |
| 빌드 | 없음. 대신 Lead의 가져오기 새로 고침 `godot_editor.py refresh`(`--import`, C#이면 `--build-solutions`) | 새 `class_name`·에셋은 캐시를 다시 만들어야 보인다 | `build.md` |
| 문법 검사 | `godot_check.py` = `--check-only --script` | 하위 에이전트가 돌려도 되는 "컴파일 확인" | `build.md` §3 |
| 시험 | gdUnit4, 헤드리스, JUnit XML → `run_tests.py`가 판정 | 종료 코드가 구분되고 C#도 같은 틀 | `testing.md` |
| MCP | 없음(선택: 커뮤니티 서버) | 공식 없음, 명령줄이 더 안전 | `mcp.md` |
| 수명 주기 | 에디터 열기·닫기·새로 고침·내보내기·LSP 재시작은 Lead만 | 교훈 L21 + `.godot/` 캐시 경합 | `editor-lifecycle.md` |
| 다인 플레이 | `run_instances.py`(서버 1 + 클라이언트 N−1, 창 바둑판) | 에디터의 Customize Run Instances를 명령줄로 | `testing.md` §5 |
| 가져오기 | glTF 2.0(`.glb`), 1 단위 = 1 m, Y 위, 모델 앞 = +Z | Godot 권장 형식 | `import.md`, `blender-export.md` |
| 데이터 | `class_name X extends Resource` + `.tres` | 텍스트라 diff·병합 가능, 서버·클라이언트 같은 파일 | `data-driven.md` |
| 현지화 | CSV 번역 표 + `tr("KEY")` | 엔진 기본 기능, 도구 불필요 | `localization.md` |
| 소리 | WAV 복사 + `smpl` 반복 정보 + `AudioStreamRandomizer` `.tres` | 반복·무작위 재생을 데이터로 | `audio.md` |
| VFX | `GPUParticles3D` + `ParticleProcessMaterial` | 엔진 기본 | `vfx-particles.md` |
| 언어 서버 | 에디터 안 GDScript LSP(TCP 6005) + `godot_lsp_bridge.py`(stdio) | 하네스 LSP 설정은 stdio 서버만 띄운다 | `lsp.md` |

## 파일 표

| 계약 | 파일 | 내용 |
|---|---|---|
| F1 | `adapter.md` | 이 파일 |
| F2 | `agent-blocks.md` | 역할 블록 5개 + `ENGINE_RULE_LINES` + `ENGINE_LIFECYCLE_LINES` |
| F3 | `build.md` | 새로 고침, 문법 검사, C# 빌드, 내보내기 |
| F4 | `editor-lifecycle.md` | Lead 전용 일, 시작·종료·준비 확인 |
| F5 | `mcp.md` | MCP 없음의 이유, 선택 서버 설치법 |
| F6 | `testing.md` | gdUnit4(기본), GUT(대안), 다인 플레이, 지연, 시나리오·평가기 |
| F7 | `qa-quirks.md` | 기록 없음 + 기록 방법 |
| F8 | `import.md` | 3D, 텍스처, 소리, 가져오기 스크립트 |
| F9 | `lsp.md` | GDScript LSP와 다리 스크립트 |
| F10 | `vfx-particles.md` | 파티클 파이프라인 |
| F11 | `rules/godot-gdscript.md` | 설치된 규칙 폴더로 갈 규칙(GDScript + C# 절) |
| F12 | `blender-export.md` | `ENGINE_EXPORT_RULES` 블록 |
| F13 | `text-regex.md` | em dash 정규식 |
| F14 | `localization.md` | 번역 표 |
| F15 | `data-driven.md` | Resource 데이터 |
| F16 | `audio.md` | 소리 가져오기·재생 |
| F17 | `tools/` | 아래 표 |

| 도구 | 누가 | 하는 일 |
|---|---|---|
| `tools/godot_editor.py` | Lead만 | `status`/`start`/`stop`/`refresh`. 계약의 "닫기 → 빌드 → 다시 열기 → 준비 확인" |
| `tools/godot_check.py` | 누구나 | 스크립트 문법 검사 |
| `tools/run_tests.py` | worker, heavy, QA | gdUnit4/GUT 헤드리스 실행 + JUnit 판정(`parse`) |
| `tools/run_instances.py` | QA | 다인 플레이 세션 |
| `tools/import_audio.py` | Lead 또는 위임받은 worker | 소리 복사 + 반복 정보 + 무작위 묶음 |
| `tools/godot_lsp_bridge.py` | 하네스 LSP 클라이언트가 실행 | LSP stdio↔TCP 다리 |

모든 도구: Python 3.11+, 표준 라이브러리만. 프로젝트의 `{{TOOLS_DIR}}/godot/`로 복사한다(부트스트랩 6단계).

## 폴더 배치 (기본값과 이유)

```
<repo root>/
├─ CLAUDE.md, <하네스 폴더>/, DOCS/ 에이전트·문서
├─ {{TOOLS_DIR}}/                   키트 도구 (godot/ 하위 폴더에 이 어댑터 도구)
├─ {{SOURCE_ART_DIR}}/              .blend, Meshy 원본, 참고 그림 (Godot 프로젝트 밖)
├─ {{SOURCE_AUDIO_DIR}}/            생성한 소리 원본 (Godot 프로젝트 밖)
└─ {{GODOT_PROJECT_DIR}}/           Godot 프로젝트 = res://
   ├─ project.godot
   ├─ src/  scenes/  data/  audio/  locale/  models/  test/
   └─ addons/                       gdUnit4 등 외부 애드온
```

이유:

- Godot은 `project.godot`가 있는 폴더 아래 **모든 파일**을 가져오려 한다. `.blend`가 프로젝트 안에 있으면 Blender로
  자동 변환을 시도하고(Blender 경로가 없으면 오류), `DOCS/`의 CSV는 번역 표로 가져온다(미확인,
  https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html).
  원본을 프로젝트 밖에 두면 이런 일이 없다.
- `{{SOURCE_GLOB}}` = `{{GODOT_PROJECT_DIR}}/**`가 문서와 도구를 잡지 않는다(lead-must-delegate 규칙이 문서 편집까지
  막으면 안 된다).
- 프로젝트를 저장소 루트에 두고 싶으면 `{{GODOT_PROJECT_DIR}}` = `.`로 하고, 원본 폴더에 빈 `.gdignore` 파일을
  둬서 가져오기에서 빼야 한다(미확인, https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/import_process.html).

## 자리표시자 값

이름 정의(뜻, 예, 비밀 여부)의 원본은 루트 `PLACEHOLDERS.md`다.

| 자리표시자 | Godot 값 또는 채우는 방법 | 이유 |
|---|---|---|
| `{{ENGINE}}` | `Godot` | |
| `{{ENGINE_VERSION}}` | 사용자 답(예 `4.7`). 확인: `"{{GODOT_EXE}}" --version` → `4.7.2.stable.official.<hash>` 꼴(미확인) | 문서·규칙의 API 판 |
| `{{ENGINE_LANGUAGE}}` | `GDScript` 또는 `C#`(사용자 답) | C#이면 .NET 판 실행 파일 |
| `{{ENGINE_ID}}` | `godot`(키트 엔진 폴더 이름, `check_inventory.py --engine` 값) | |
| `{{ENGINE_PROJECT_FILE}}` | `{{GODOT_PROJECT_DIR}}/project.godot` | |
| `{{GODOT_PROJECT_DIR}}` (새) | 기본 `game`. 저장소 루트 기준, 끝 `/` 없음 | 위 「폴더 배치」 |
| `{{GODOT_EXE}}` | 에디터 실행 파일 절대 경로, 슬래시 `/`. GDScript: `.../Godot_v4.7.2-stable_win64.exe`, C#: `.../Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64.exe` | 기계 경로. 콘솔 판(`_console.exe`)이 아닌 본 실행 파일: 도구가 출력을 직접 받는다(Windows 콘솔 판은 출력 창용 래퍼, 미확인 https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html) |
| `{{GODOT_EXPORT_PRESET}}` (새) | `export_presets.cfg`의 프리셋 이름(예 `Windows Desktop`). 내보내기를 아직 안 정했으면 `미정` | 내보내기 명령 |
| `{{AGENT_PREFIX}}` | `godot` | 에이전트 이름 `godot-worker` 등 |
| `{{SOURCE_GLOB}}` | `{{GODOT_PROJECT_DIR}}/**` | 위 「폴더 배치」 |
| `{{SOURCE_EXT}}` | 질문 1의 언어로 정한다: GDScript `.gd`, C# `.cs`, 둘 다 `.gd,.cs` | `bug_index.py --ext` (아래 `BUG_INDEX_CMD`가 이 값을 쓴다) |
| `{{COMMENT_PREFIX}}` | GDScript `#`, C# `//`. 둘 다 쓰면 `#` (아래 「두 언어를 섞을 때」) | `bug_index.py --comment`는 기호 하나만 받는다 |
| `{{TEXT_LITERAL_REGEX}}` | `"[^"\n]*—[^"\n]*"\|\x27[^\x27\n]*—[^\x27\n]*\x27\|,[^,"\n]*—` (표 안이라 `\|`; 실제 값은 `text-regex.md`) | `text-regex.md` |
| `{{GAME_TEXT_GLOBS}}` | `"{{GODOT_PROJECT_DIR}}/**/*.gd", "{{GODOT_PROJECT_DIR}}/**/*.cs", "{{GODOT_PROJECT_DIR}}/**/*.tscn", "{{GODOT_PROJECT_DIR}}/**/*.tres", "{{GODOT_PROJECT_DIR}}/locale/**/*.csv", "{{GODOT_PROJECT_DIR}}/locale/**/*.po"` | `text-regex.md` §2 |
| `{{ENGINE_MCP_URL}}` | `해당 없음`(기본). 선택 서버를 켜면 `npx -y @coding-solo/godot-mcp` | `mcp.md` |
| `{{LSP_EXE}}` | Python 3.11+ 실행 파일 절대 경로(다리 스크립트를 돌린다). 예 `python`. 확인: `"{{LSP_EXE}}" --version` → `Python 3.11.x` 이상 | `lsp.md`. WinGet 링크 금지(교훈 L15) |
| `{{EDITOR_TARGET}}` | `해당 없음` | 빈 항목 표 |
| `{{ENGINE_TEST_FILTER}}` | `res://test` — 이 게임 시험만 두는 뿌리 폴더(`{{GODOT_PROJECT_DIR}}/test/`). 구역별 실행은 `--add res://test/<area>` | gdUnit4는 이름 접두사가 아니라 폴더로 고른다. 애드온 자체 시험(`addons/`)과 섞이지 않는다. `testing.md` §2 |
| `{{PERF_TARGET}}` | 프로젝트 값(사용자 답). Godot 측정 방법: 게임 실행에 `--print-fps`(초당 한 번 FPS 출력), 에디터 디버거 Profiler·Monitors 탭, `Performance.get_monitor(Performance.TIME_FPS)`를 시나리오가 기록 | 엔진 폴더는 측정 방법만 |
| `{{LEAD_BUILD_CMD}}` | `python "{{TOOLS_DIR}}/godot/godot_editor.py" refresh --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --reopen` | `build.md` §2 |
| `{{BUG_INDEX_CMD}}` | `python "{{TOOLS_DIR}}/bug_index.py" --src "{{GODOT_PROJECT_DIR}}" --ext {{SOURCE_EXT}} --comment "{{COMMENT_PREFIX}}"` 그대로(값은 위 두 줄이 정한다). `--check` 없이 | 확장자와 주석 기호가 언어에서 함께 나와야 태그를 찾는다(`bug_index.py`는 주석 기호를 글자 그대로 맞춘다) |
| `{{STATUS_CHECK_CMD}}` | `python "{{TOOLS_DIR}}/status_check.py"` (`--check` 없이) | `core/workflow/status-board.md` §4 |
| `{{ENGINE_CODE_RULE}}` | `` `{{rule:godot-gdscript}}` `` | F11 |
| `{{DATA_ASSET_KINDS}}` | `Resource (.tres) files` | `data-driven.md` |
| `{{TASK_ISOLATION_ENABLED}}` | `false` — 병렬 작업은 파일 소유를 나눠서 한다. `.tscn`/`.tres`는 텍스트지만 `[ext_resource]` id와 `load_steps`가 얽혀 자동 병합이 자주 깨지고, 격리 사본마다 `.godot/` 캐시를 새로 만들어야 한다(교훈 L11; 텍스트라 격리가 될 수도 있다는 L11의 추정은 미확인으로 남김) | 렌더 때 `false`만 넣는다 |

**두 언어를 섞을 때(GDScript + C#)**: `SOURCE_EXT` = `.gd,.cs`, `COMMENT_PREFIX` = `#`. BUG 회귀 시험은 **GDScript 시험(gdUnit4
`.gd`)에만** 둔다. C# 파일에 단 `// BUG:` 태그는 `#`로 찾는 도구에 보이지 않아, `통과` 행이 태그 없음으로 `--check`에서 걸린다.
C# 코드의 버그도 회귀 시험은 GDScript 시험으로 쓴다(시험은 게임 동작을 단언하므로 언어가 달라도 된다). 이 정책은
`CLAUDE.md`의 `{{COMMENT_PREFIX}}`(= `#`) 줄로 에이전트에게 전해진다. C#만 쓰는 프로젝트는 `.cs`와 `//`로 하나에 맞춘다.

## 슬롯 블록 (부트스트랩 4단계가 가져감)

### ENGINE_MCP_BLOCK

기본 빈 블록(엔진 MCP 없음). 선택 서버를 켤 때 붙일 내용은 `mcp.md` §4에 있다.

<!-- ENGINE_MCP_BLOCK:BEGIN -->
<!-- ENGINE_MCP_BLOCK:END -->

### ENGINE_ROOT_MCP_JSON

빈 블록. 루트 `.mcp.json`을 만들지 않는다.

<!-- ENGINE_ROOT_MCP_JSON:BEGIN -->
<!-- ENGINE_ROOT_MCP_JSON:END -->

### LSP_BLOCK

하네스 LSP 설정의 서버 목록 안(형식 `harness/README.md` §5.1). 멤버 하나, 끝 쉼표 없음. 이유와 확인은 `lsp.md`. C#만 쓰는 프로젝트는 이 멤버가
쓸모없으니 블록을 비우고 `lsp.md` §5를 본다.

<!-- LSP_BLOCK:BEGIN -->
    "godot-gdscript": {
      "command": "{{LSP_EXE}}",
      "args": ["{{TOOLS_DIR}}/godot/godot_lsp_bridge.py", "--port", "6005", "--root", "{{GODOT_PROJECT_DIR}}"],
      "fileTypes": [".gd"],
      "rootMarkers": ["{{GODOT_PROJECT_DIR}}/project.godot"]
    }
<!-- LSP_BLOCK:END -->

### ENGINE_GITIGNORE_BLOCK

출처: https://docs.godotengine.org/en/stable/tutorials/best_practices/version_control_systems.html (`.godot/`,
`*.translation`), https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html
(`export_credentials.cfg`는 4.1부터 `.godot/` 안이지만 옛 위치도 막는다). 아래 `.qa/`, `.godot-agent/`는 이 어댑터
도구의 출력과 상태 파일이다.

<!-- ENGINE_GITIGNORE_BLOCK:BEGIN -->
# Godot import cache and generated files (rebuilt by the editor or --import)
.godot/
*.translation
# Export credentials (keystore passwords) - never commit
export_credentials.cfg
# Android build template and export output
.nomedia
android/build/
builds/
# C# (.NET) build output and crash dumps
.mono/
mono_crash.*.json
data_*/
# GameDevHub Godot tools: test reports, instance logs, editor PID state
.qa/
.godot-agent/
<!-- ENGINE_GITIGNORE_BLOCK:END -->

### ENGINE_LFS_BLOCK

Godot 바이너리 리소스만 LFS로. `.tscn`/`.tres`/`.import`는 텍스트라 LFS에 넣지 않는다(diff와 병합이 된다). 프로젝트
안으로 내보낸 모델·텍스처·소리도 큰 바이너리라 넣는다. 출처: 위 version control 문서(LFS 권장 확장자,
미확인 정확한 목록).

<!-- ENGINE_LFS_BLOCK:BEGIN -->
{{GODOT_PROJECT_DIR}}/**/*.scn filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.res filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.mesh filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.lmbake filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.glb filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.bin filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.png filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.jpg filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.wav filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.ogg filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.ttf filter=lfs diff=lfs merge=lfs -text
{{GODOT_PROJECT_DIR}}/**/*.otf filter=lfs diff=lfs merge=lfs -text
<!-- ENGINE_LFS_BLOCK:END -->

### BUILD_COMMANDS_BLOCK

`CLAUDE.md` 「Build commands」 절 본문. 모든 세션(Lead와 `CLAUDE.md`를 읽는 에이전트)이 본다.

<!-- BUILD_COMMANDS_BLOCK:BEGIN -->
Godot {{ENGINE_VERSION}} ({{ENGINE_LANGUAGE}}). Project: `{{ENGINE_PROJECT_FILE}}` (`res://` = `{{GODOT_PROJECT_DIR}}/`).
GDScript has no build step. The Lead alone refreshes the import cache (new `class_name`, assets, import
settings) and builds C#; subagents report "needs refresh".

```bash
# Lead only: close own editor, re-import (+ C# build), reopen, wait for the language server
python "{{TOOLS_DIR}}/godot/godot_editor.py" refresh --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --reopen
python "{{TOOLS_DIR}}/godot/godot_editor.py" status --project "{{GODOT_PROJECT_DIR}}"

# Anyone: parse-check scripts (exit 0 ok, 1 parse errors, 2 setup)
python "{{TOOLS_DIR}}/godot/godot_check.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" [res://src/x.gd ...]

# Workers and QA: headless gdUnit4 tests (RESULT=PASS|FAIL|INVALID)
python "{{TOOLS_DIR}}/godot/run_tests.py" run --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --add res://test

# QA: multi-player session, 1 server + N-1 clients
python "{{TOOLS_DIR}}/godot/run_instances.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --count {{PLAYER_COUNT}} --duration 120

# Lead only, editor closed: release export
"{{GODOT_EXE}}" --headless --path {{GODOT_PROJECT_DIR}} --export-release "{{GODOT_EXPORT_PRESET}}" ../builds/game.exe
```
<!-- BUILD_COMMANDS_BLOCK:END -->

## 버전 관리

- 병합할 수 없는 파일: `.scn`, `.res`, `.mesh`, `.glb`, 텍스처, 소리(바이너리). 두 사람(두 에이전트)이 같은 파일을
  동시에 바꾸지 않게 브리프에서 파일 소유를 나눈다.
- 텍스트지만 병합이 위험한 파일: `.tscn`, `.tres`. 줄 단위 병합은 되지만 `[ext_resource ... id="..."]`와
  `load_steps`가 어긋나면 씬이 깨진다. 같은 씬은 한 작업자만 맡는다. 충돌이 나면 한쪽을 택하고 다른 쪽 변경을
  에디터에서 다시 한다.
- 커밋하는 것: `project.godot`, `*.import`(가져오기 설정. 지우면 기본값으로 다시 가져온다), `*.uid`(4.4+ 스크립트·셰이더
  옆 UID 파일, 미확인 https://godotengine.org/article/uid-changes-coming-to-godot-4-4/), `export_presets.cfg`(비밀
  없음. 비밀은 `.godot/export_credentials.cfg`).
- 줄 끝: Godot이 만드는 `.gitattributes`는 텍스트를 LF로 고정한다. Windows에서 `git config --global core.autocrlf input`
  (출처: version control 문서). 이 키트의 `gitattributes.lfs.tmpl`과 합칠 때 두 파일 내용을 한 `.gitattributes`에 모은다.
- 작업 트리 격리(`TASK_ISOLATION_ENABLED`): `false`(위 값 표의 이유).

## 설치 순서 (부트스트랩 6~9단계에서 Godot이 할 일)

각 단계: 명령 → 예상 결과 → 실패 시.

1. **Godot 설치 확인** (6단계 전). 사용자가 https://godotengine.org/download 에서 받은 실행 파일 경로를
   `{{GODOT_EXE}}`로. C#이면 .NET 판 + .NET SDK 8 이상.
   - 명령: `"{{GODOT_EXE}}" --version`
   - 예상: `4.7.2.stable.official.xxxxxxxx` 꼴 한 줄(미확인).
   - 실패: 실행 파일이 아니거나(압축만 풂) 경로에 공백이 있는데 따옴표가 없음. C#: `dotnet --list-sdks`가 8.x 이상을 보여야 한다.
2. **프로젝트 만들기** (새 프로젝트일 때). Lead가 사용자에게 에디터 프로젝트 관리자에서 `{{GODOT_PROJECT_DIR}}` 폴더에
   새 프로젝트를 만들어 달라고 하거나(렌더러 선택이 사용자 결정이라서), 사용자가 렌더러를 정해 주면
   `project.godot`를 아래 최소 내용으로 쓴다(미확인: 최소 내용으로 열리는지):
   ```ini
   config_version=5

   [application]
   config/name="{{GAME_TITLE}}"
   config/features=PackedStringArray("{{ENGINE_VERSION}}")
   ```
3. **도구 복사** (6단계): `engines/godot/tools/*.py` → `{{TOOLS_DIR}}/godot/`.
   - 확인: `python "{{TOOLS_DIR}}/godot/run_tests.py" --help` → `usage: run_tests.py [-h] {run,parse} ...`
4. **gdUnit4 설치** (6단계): `testing.md` §1의 절차. 확인은 첫 시험 실행(9단계).
5. **규칙 설치** (4단계): 하네스 어댑터가 `rules/godot-gdscript.md`를 설치된 규칙 폴더에 넣는다(front matter의
   `{{SOURCE_GLOB}}`도 채움).
6. **첫 새로 고침** (9단계, Lead): 클론 직후에는 `.godot/`가 없다.
   - 명령: `{{LEAD_BUILD_CMD}}`
   - 예상: `IMPORT_EXIT=0 IMPORT_ERRORS=0`, `REFRESH_OK`, `READY PID=<n> LSP=127.0.0.1:6005`.
   - 실패: `ERROR: Godot executable not found` → `{{GODOT_EXE}}` 확인. `IMPORT_EXIT≠0` → 출력 끝 3000자를 읽는다
     (애드온 버전 불일치가 흔하다: `testing.md` §1). READY가 안 뜸 → Editor Settings > Network > Language Server
     에서 포트 6005와 "Enable" 확인(미확인 메뉴 이름).
7. **MCP** (7단계): 기본 없음. `mcp.json`의 `{{ENGINE_MCP_BLOCK}}` 줄은 빈 블록이라 지워진다. agent-audio는 그대로
   (교훈 L16: 엔진 MCP가 없다고 다른 서버까지 지우지 않는다).
8. **LSP** (7단계): `lsp.md` §3. 확인: 에디터가 열린 상태에서 LSP 상태 확인 → `godot-gdscript` 연결됨.
9. **확인** (9단계):
   - `python "{{TOOLS_DIR}}/godot/godot_check.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}"` → 스크립트가 아직
     없으면 `SETUP: no .gd files to check`(exit 2)가 정상. 스크립트가 있으면 `CHECKED=n FAILED=0`.
   - 시험 하나를 만들어 `run_tests.py run` → `RESULT=PASS tests=1 ...`(`testing.md` §3의 첫 시험).
   - 확인한 줄은 이 어댑터 문서에서 `미확인`을 지우는 근거로 `DOCS/STATUS.md`에 남긴다.
