# Godot 빌드 (가져오기 새로 고침, 문법 검사, C#, 내보내기)

Godot에는 Unreal처럼 "게임 코드를 컴파일하는 빌드"가 GDScript에는 없다. 대신 세 가지가 그 자리를 채운다.

| 하는 일 | 명령 | 누가 | 왜 필요한가 |
|---|---|---|---|
| 가져오기 새로 고침 | `godot_editor.py refresh` (`--headless --import`) | Lead만 | `.godot/` 캐시(가져온 에셋, 전역 클래스 목록)를 다시 만든다 |
| 문법 검사 | `godot_check.py` (`--check-only --script`) | 누구나 | 파일 하나씩 Godot 파서로 검사. 컴파일 오류 확인과 같은 역할 |
| C# 빌드 | `refresh`가 `*.csproj`를 보면 `--build-solutions --quit` | Lead만 | C# 어셈블리. 에디터가 쓰는 파일이라 Lead 몫 |
| 내보내기 | `--export-release` | Lead만, 에디터 닫고 | 배포 파일. 내부적으로 가져오기를 한다 |

명령줄 옵션 출처(전부 미확인, 실제 설치로 돌려 보지 않음): https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html

## 1. 왜 하위 에이전트가 새로 고침을 하지 않는가

- `--import`는 `--editor --quit`와 같다(출처 위 문서). 즉 에디터를 띄우는 일이다. 교훈 L21: 에디터 수명은 Lead만
  다룬다. 에이전트의 도구 제한으로는 셸 안의 명령을 막을 수 없어서 규칙으로 막는다.
- 에디터가 열려 있는 동안 다른 프로세스가 같은 프로젝트에 `--import`를 하면 둘이 같은 `.godot/` 캐시를 쓴다.
  어느 쪽이 이기는지 정해져 있지 않다(미확인: 경합의 실제 증상). 그래서 `refresh`는 자기 에디터를 먼저 닫고,
  사용자가 연 에디터가 있으면 거부한다.
- 하위 에이전트는 "needs refresh"라고 보고하고 끝낸다. 이것이 Godot의 "not built" 규약이다. Lead는 여러 작업자의
  보고를 모아 **한 번** 새로 고친다(새로 고침은 프로젝트 크기에 따라 수십 초~수 분, 미확인).

"needs refresh"를 보고해야 하는 변경:

- `class_name`을 새로 만들거나 이름을 바꿈(다른 스크립트가 그 이름을 타입으로 쓰려면 전역 클래스 캐시
  `.godot/global_script_class_cache.cfg`가 바뀌어야 한다. 미확인: 헤드리스 `--script` 실행이 캐시 없이 새 클래스를
  찾는지);
- 프로젝트 안에 에셋 파일(모델, 텍스처, 소리, 글꼴, CSV 번역)을 추가하거나 바꿈;
- `*.import` 파일(가져오기 설정)을 고침;
- C# 파일을 바꿈.

`.gd` 본문만 바꾼 경우는 새로 고침이 필요 없다(실행할 때 원본 `.gd`를 읽는다). `godot_check.py`만 돌린다.

## 2. Lead 새로 고침: `godot_editor.py refresh`

```bash
python "{{TOOLS_DIR}}/godot/godot_editor.py" refresh --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --reopen
```

하는 일(순서대로):

1. 이 스크립트가 띄운 에디터가 있으면 닫는다(상태 파일 `.godot-agent/editor.json`의 PID만. 이름으로 죽이지 않는다, 교훈 L39).
   Windows는 `taskkill /PID <pid>`(강제 아님, 창 닫기와 같음), POSIX는 SIGTERM. `--stop-timeout`(기본 120초)까지 기다린다.
2. 언어 서버 포트(기본 6005)가 아직 열려 있으면 **다른 에디터**가 이 프로젝트(또는 다른 프로젝트)를 열고 있다는 뜻이다.
   멈춘다.
3. `"{{GODOT_EXE}}" --headless --path {{GODOT_PROJECT_DIR}} --import` (기본 제한 1800초).
4. `{{GODOT_PROJECT_DIR}}/*.csproj`가 있으면 `--headless --path ... --build-solutions --quit`.
5. 출력의 `ERROR:`/`SCRIPT ERROR:`/`USER ERROR:` 줄을 최대 40개 보여 준다.
6. `--reopen`이면 에디터를 다시 띄우고 준비를 확인한다(`editor-lifecycle.md` §3).

예상 출력(성공):

```
NOT_RUNNING (no editor started by this script)
RUN <godot> --headless --path <project> --import
IMPORT_EXIT=0 IMPORT_ERRORS=0
REFRESH_OK
STARTED PID=12345; waiting up to 180s for LSP port 6005
READY PID=12345 LSP=127.0.0.1:6005
```

실패와 할 일:

| 출력 | 뜻 | 할 일 |
|---|---|---|
| `ERROR: editor PID n did not close in 120s...` (exit 1) | 저장 안 한 변경 대화 상자 | 사용자에게 저장 또는 버리기를 부탁하고 다시. `--force`는 사용자가 버려도 된다고 한 뒤에만 |
| `ERROR: an editor not started by this script holds port 6005` | 사용자가 연 에디터 | 사용자에게 저장하고 닫아 달라고 부탁. 다른 프로젝트 에디터면 그쪽을 닫거나 `--lsp-port`를 바꾼다 |
| `IMPORT_EXIT≠0` + 출력 끝 | 가져오기 실패 | 출력을 읽는다. 애드온이 엔진 판과 안 맞음(`testing.md` §1), 깨진 에셋 |
| `IMPORT_ERRORS=n`, `REFRESH_OK` | 가져오기는 끝났지만 오류 줄 있음 | 줄을 읽고 해당 에셋 담당 작업자에게 넘긴다. 기준을 엄격히 하려면 `--strict`(오류 줄이 있으면 exit 1) |
| `CSHARP_BUILD_EXIT≠0` | C# 컴파일 오류 | 출력의 `error CS....` 줄을 작업자에게 넘긴다 |
| `ERROR: editor did not open the LSP port in time` | 에디터가 아직 가져오는 중이거나 LSP가 꺼짐 | `status`를 다시. 계속 안 열리면 Editor Settings > Network > Language Server 확인(미확인 메뉴 경로) |

종료 코드: 0 성공, 1 실패, 2 설정 오류(실행 파일·`project.godot` 없음).

## 3. 문법 검사: `godot_check.py` (누구나)

```bash
python "{{TOOLS_DIR}}/godot/godot_check.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" res://src/wallet.gd src/shop.gd
```

- 파일마다 `"{{GODOT_EXE}}" --headless --no-header --path <project> --check-only --script res://<file>`를 돌린다.
  `--check-only`는 `--script`와 함께만 쓰는 "구문만 검사하고 끝" 옵션이다(출처 위 문서, 미확인 실제 출력 형식).
- 파일을 안 주면 `addons/`와 `.godot/`를 뺀 모든 `.gd`(느리다: 파일마다 프로세스 하나).
- 실패 판정: 종료 코드 ≠ 0 **또는** 출력에 `SCRIPT ERROR`/`Parse Error`/`Failed to load script`/`Compile Error`.
  종료 코드만 믿지 않는 이유: Godot은 스크립트 오류에도 0으로 끝나는 경우가 있다고 보고된다(미확인).
- 파일 경로: 저장소 기준 상대 경로, 절대 경로, `res://` 모두 받는다.

예상 출력:

```
FAIL res://src/broken.gd (exit 1)
  SCRIPT ERROR: Parse Error: Unexpected token in res://src/broken.gd
CHECKED=2 FAILED=1
```

종료 코드: 0 전부 통과, 1 오류 있음, 2 설정 오류(`.godot/` 없음 포함 → "needs refresh" 보고).

한계(미확인): `--check-only`가 `extends SceneTree`/`MainLoop`가 아닌 일반 스크립트(`extends Node`)도 검사하는지,
다른 파일의 `class_name`을 해석하려고 캐시를 쓰는지. 첫 프로젝트에서 일부러 틀린 줄 하나로 확인한다.

## 4. C# 빌드

- .NET 판 Godot + .NET SDK 8 이상(Android 내보내기는 9 이상, 미확인
  https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html).
- Lead가 `refresh`로 한다(`--build-solutions`는 에디터를 띄운다). 에디터가 열려 있으면 에디터의 Build 버튼(망치)
  또는 실행 시 자동 빌드가 같은 일을 한다.
- `dotnet build <project>.sln`을 하위 에이전트가 돌려도 되는가: 에디터와 무관한 프로세스지만 `.godot/mono/temp/bin`에
  쓰므로 열린 에디터의 어셈블리를 잠글 수 있다(미확인). 기본은 하지 않고 "needs refresh"로 보고한다.

## 5. 내보내기 (Lead만, 에디터 닫고)

```bash
mkdir -p builds
"{{GODOT_EXE}}" --headless --path {{GODOT_PROJECT_DIR}} --export-release "{{GODOT_EXPORT_PRESET}}" ../builds/game.exe
```

- 출력 경로는 절대 경로이거나 **프로젝트 폴더 기준** 상대 경로다. 대상 폴더가 미리 있어야 한다. `--export-release`는
  가져오기를 먼저 한다(출처 위 문서; 미확인 실제 동작).
- 내보내기 템플릿이 필요하다: 에디터 Editor > Manage Export Templates에서 엔진 판과 같은 판을 받는다(미확인 메뉴 이름,
  https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html).
- `export_presets.cfg`는 커밋한다. 서명 비밀번호 등은 `.godot/export_credentials.cfg`에 따로 저장된다(커밋 금지,
  `adapter.md` gitignore 블록).
- 성공 판정: 종료 코드 0 + 출력 파일이 있음 + 크기 > 0. 이 셋을 다 본다.
