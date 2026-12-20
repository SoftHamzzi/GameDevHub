# Godot 에디터 수명 주기 (Lead 전용)

## 1. Lead만 하는 일과 이유

| 일 | 명령 | 이유 |
|---|---|---|
| 에디터 시작 | `godot_editor.py start` | 교훈 L21: 수명 주기는 도구로 막을 수 없어 규칙으로 한 사람(Lead)에게 둔다. 두 에디터가 같은 `.godot/`를 쓰면 경합 |
| 에디터 종료 | `godot_editor.py stop` | 저장 안 한 변경이 있으면 사용자 결정이 필요하다. 배경 에이전트는 사용자에게 물을 수 없다 |
| 가져오기 새로 고침 | `godot_editor.py refresh` | `--import`는 에디터를 띄운다(`build.md` §1) |
| C# 빌드 | `refresh` 안에서 `--build-solutions` | 에디터를 띄운다 |
| 내보내기 | `--export-release` | 가져오기를 한다 |
| 언어 서버 재시작 | LSP 다시 시작(하네스 README 「LSP」) | LSP는 에디터 안에 있어 에디터가 다시 뜨면 연결이 끊긴다 |

하위 에이전트 금지(브리프가 뭐라 하든): 위 표 전부, 그리고 `"{{GODOT_EXE}}" --editor`/`-e`, `--import`, 프로젝트 관리자
(`-p`) 실행. 하위 에이전트가 해도 되는 것: `godot_check.py`, `run_tests.py`(worker, heavy, QA), `run_instances.py`(QA).
이들은 에디터 없이 게임·시험 프로세스만 띄운다.

필요할 때 보고하는 말: "needs refresh"(새 `class_name`, 에셋, 가져오기 설정, C#), 또는 QA라면 "blocked: needs refresh".

## 2. 왜 에디터가 꼭 열려 있어야 하는가 (Unreal과 다름)

Godot에서는 시험·플레이 세션이 에디터 없이 돈다. 에디터가 필요한 것은 두 가지뿐이다.

1. GDScript 언어 서버(진단, 정의로 가기). 에디터 안에만 있다(`lsp.md`).
2. 사용자가 씬을 보고 고칠 때.

그래서 Lead는 에디터를 늘 열어 둘 필요가 없다. 작업 중 언어 서버를 쓰고 싶을 때 `start`, 그 밖엔 닫아 둬도 된다.
에디터를 닫아 두면 아래 「에디터가 디스크 파일을 덮어쓰는 문제」도 없다.

## 3. 시작과 준비 확인

```bash
python "{{TOOLS_DIR}}/godot/godot_editor.py" start --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}"
```

- 실행: `"{{GODOT_EXE}}" --path <project> --editor --lsp-port 6005`. Windows에서는 분리된 프로세스, 우선순위
  BelowNormal(교훈 L20: Godot 가져오기·셰이더 컴파일이 CPU를 잡아 AI 도구·Tern 입력이 느려지는 것을 줄인다).
  POSIX에서는 새 세션.
- PID와 포트를 `.godot-agent/editor.json`(저장소 루트 기준, `--state`로 바꿈)에 적는다. `stop`은 이 PID만 닫는다.
- 준비 확인: 언어 서버 포트에 TCP 연결이 되면 준비 완료. 창 제목이나 로그 문구를 읽지 않는 이유: 에디터 언어에 따라
  문구가 바뀐다(한국어 UI 함정, 교훈 L37과 같은 종류).

예상 출력:

```
STARTED PID=12345; waiting up to 180s for LSP port 6005
READY PID=12345 LSP=127.0.0.1:6005
```

| 출력 | 할 일 |
|---|---|
| `ALREADY_RUNNING PID=n` | 이미 이 스크립트가 띄운 에디터가 있다. 그대로 쓴다 |
| `ERROR: port 6005 is already in use` (exit 1) | 사용자가 에디터를 열어 두었다. 그 에디터를 그대로 쓰거나(LSP는 그 에디터에 붙는다, 단 다른 프로젝트면 안 됨) 사용자에게 닫아 달라고 한다. 사용자 에디터를 닫지 않는다(교훈 L39) |
| `ERROR: editor exited early with code n` | 프로젝트가 안 열린다. `--recovery-mode`로 사용자가 열어 보게 한다(애드온·도구 스크립트가 에디터를 멈추게 할 때 쓰는 모드, 미확인 https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html) |
| `ERROR: editor did not open the LSP port in time` | 첫 가져오기가 오래 걸린다. `status`로 다시 본다. 언어 서버가 꺼져 있으면 Editor Settings > Network > Language Server(미확인 메뉴 경로) |

상태 확인:

```bash
python "{{TOOLS_DIR}}/godot/godot_editor.py" status --project "{{GODOT_PROJECT_DIR}}"
# STATE=.../.godot-agent/editor.json PID=12345 ALIVE=True LSP_PORT=6005 LSP_OPEN=True
```

`ALIVE=False LSP_OPEN=True`면 다른 에디터가 있다는 `NOTE:` 줄이 붙는다.

## 4. 종료

```bash
python "{{TOOLS_DIR}}/godot/godot_editor.py" stop --project "{{GODOT_PROJECT_DIR}}"
```

- Windows: `taskkill /PID <pid>`(`/F` 없음). 창에 닫기 요청을 보낸다. 저장 안 한 씬이 있으면 Godot이 대화 상자를 띄우고
  기다린다(미확인) → 120초 뒤 exit 1과 안내. 사용자에게 저장 또는 버리기를 부탁한다.
- `--force`: 제한 시간이 지나면 **자기 PID만** 강제 종료. 저장 안 한 작업이 사라지므로 사용자가 허락했을 때만.
- 이름으로 죽이지 않는다(`taskkill /IM`, `pkill godot` 금지): 사용자가 연 다른 Godot 창까지 죽는다(교훈 L39).

## 5. 수명 주기 함정

| 함정 | 증상 | 대응 | 출처 |
|---|---|---|---|
| 에디터가 디스크 파일을 덮어씀 | 에이전트가 `.tscn`/`.tres`를 고친 뒤, 열린 에디터에서 그 씬을 저장하면 에이전트 변경이 사라진다 | 에이전트가 씬·리소스를 고치는 동안 그 파일을 에디터에서 열어 두지 않는다. 에디터가 "파일이 바뀌었다, 다시 불러올까" 대화를 띄우면 다시 불러오기를 고른다 | 미확인 |
| 스크립트 자동 다시 불러오기 | 에이전트가 `.gd`를 고쳐도 열린 스크립트 편집기는 옛 내용을 보여 주고, 저장하면 덮어쓴다 | Editor Settings > Text Editor > Behavior > "Auto Reload Scripts on External Change"를 켠다(사용자에게 한 번 부탁) | 미확인 메뉴 경로 |
| 초점 받을 때 가져오기 | 에디터 창을 누르면 바뀐 에셋을 자동으로 다시 가져온다. `refresh` 직후라면 무해 | 없음(정상 동작). 가져오기 중에는 `refresh`를 돌리지 않는다 | 미확인 |
| 첫 클론 | `.godot/`가 없어 시험·검사가 `SETUP` 오류 | Lead가 `refresh` 한 번 | `build.md` |
| 배경 CPU | 에디터가 배경일 때 덜 그린다("Low Processor Mode"는 에디터 기본). 별도 게임 프로세스에는 영향 없음 | QA 시험은 에디터가 아닌 별도 프로세스라 Unreal식 설정 바꾸기가 필요 없다 | 미확인 |
| 애드온 판 불일치 | 에디터가 열릴 때 애드온 스크립트 오류, 심하면 멈춤 | `--recovery-mode`로 열고 애드온을 맞는 판으로 바꾼다(`testing.md` §1) | 미확인 |
| 헤드리스 = 그림 없음 | `--headless`에서는 화면 캡처가 빈 그림이거나 실패 | 화면이 필요한 확인은 창 모드 실행(`testing.md` §6) | 출처 위 CLI 문서(`--headless` = 더미 디스플레이·오디오 드라이버) |
