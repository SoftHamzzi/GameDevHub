# Unity 빌드

Unity의 "빌드"는 두 가지다. 헷갈리면 엉뚱한 명령을 오래 기다리게 되므로 먼저 구분한다.

| 종류 | 무엇 | 누가 | 명령 | 걸리는 시간 |
|---|---|---|---|---|
| 컴파일 확인 | 열린 에디터가 C#을 다시 컴파일하고 도메인을 다시 불러온다 | **Lead만** | `{{LEAD_BUILD_CMD}}` (안에서 `unity recompile`) | 수 초~수십 초 |
| 플레이어 빌드 | 실행 파일(`.exe`)을 만든다 | **Lead만**, 계획이 요구할 때만 | `python "{{TOOLS_DIR}}/unity_build.py" ...` (안에서 `unity build`) | 수 분~수십 분 |

Unreal과 달리 "에디터 대상 빌드"(`{{EDITOR_TARGET}}` = `해당 없음`)가 없다. 에디터가 스크립트를 스스로 컴파일한다.
출처: Unity CLI build-run-test 참조
https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/build-run-test.md (미확인: 실제 실행 안 함).

## 1. 왜 Lead만 하나

- `unity recompile`은 열린 에디터의 도메인을 다시 불러온다. 그 순간 Play 모드 세션이 끝나고, QA가 하던 시험이
  깨지며, 사용자가 보던 상태가 바뀐다. 백그라운드 에이전트는 이걸 알 수도, 되돌릴 수도 없다(교훈 L21).
- 여러 worker가 동시에 파일을 고치는 중에 한 명이 컴파일하면 반쯤 고친 다른 사람 파일 때문에 오류가 난다.
  그래서 "worker 묶음이 다 끝난 뒤 Lead가 한 번 컴파일"이 규칙이다(core 병렬 작업 규칙: 한 번 다시 빌드하기 전에 수정을 묶는다).
- `unity test`/`unity build`/`unity run`은 **자기 batch 에디터를 띄운다.** 에디터가 이미 열려 있으면 거부되고
  (`Temp/UnityLockfile`), 닫혀 있으면 프로젝트를 잠근다. 그 사이 Lead가 에디터를 열면 충돌한다.

## 2. 컴파일 확인 (Lead)

```bash
{{LEAD_BUILD_CMD}}
```

`{{LEAD_BUILD_CMD}}` = `python "{{TOOLS_DIR}}/unity_lead_rebuild.py" --project "{{UNITY_PROJECT_PATH}}"`.

하는 일: `unity status`로 이 프로젝트의 에디터가 `ready`인지 보고, `unity recompile --project-path P --format json`을 부른다.
`unity recompile`은 `UNITY_PROJECT_PATH` 환경 변수를 읽지 않으므로 스크립트가 항상 `--project-path`를 준다(출처: Unity
skills integration-advanced 참조, 미확인).

예상 출력(성공):

```text
$ unity status --project-path C:/Work/MyGame --format json
$ unity recompile --project-path C:/Work/MyGame --format json --timeout 600
REBUILD OK: compiled (0 warning(s))
```

예상 출력(컴파일 오류, 가짜 CLI로 재현한 실제 출력):

```text
error: Assets/Scripts/Shop.cs(12,5) CS0103 The name 'fee' does not exist in the current context
REBUILD FAILED: 1 compile error(s) (or several Editors: pass the right --project)
```

| 종료 코드 | 뜻 | 할 일 |
|---|---|---|
| 0 | 컴파일됨 | 계획의 다음 단계(QA) |
| 1 | 컴파일 오류(`unity recompile` 6). 에디터가 여럿이라 고르지 못해도 6이다 | 오류 줄(파일:줄 코드 메시지)을 그대로 worker에게 브리핑. Lead가 직접 고치지 않는다 |
| 2 | 인자 오류, CLI 없음, Unity 프로젝트 아님 | `--project` 경로(안에 `ProjectSettings/`), `unity --version` |
| 3 | 준비된 에디터 없음(`unity recompile` 7 포함) | `--open`을 붙여 다시. 그래도 3이면 [editor-lifecycle.md](editor-lifecycle.md) 5절 |
| 5 | 그 밖의 CLI 실패 | 출력된 CLI 메시지를 읽는다. 같은 실패 두 번이면 멈추고 사용자에게(core 규칙 L3) |

`--strict`를 붙이면 경고도 실패다. 경고를 0으로 유지하는 프로젝트에서만 쓴다.

에디터가 Safe Mode로 **켜졌다면**(열 때부터 컴파일 오류) Pipeline 서버가 없어 `unity recompile`은 7(→ 종료 3)을 낸다.
이때 오류는 에디터 로그 `%LOCALAPPDATA%/Unity/Editor/Editor.log`에서 `error CS`를 찾는다(editor-lifecycle.md 5.3).

## 3. 열린 에디터와의 충돌

| 상황 | 증상 | 할 일 |
|---|---|---|
| 에디터가 열린 프로젝트에 `unity test` | 종료 6, "already open in a running Editor" | **에디터를 닫지 않는다.** QA가 열린 에디터에 `unity command test run`을 쓴다([testing.md](testing.md) 5절) |
| 에디터가 열린 프로젝트에 `unity build` | 그 에디터를 통해 빌드(`viaRunningEditor: true`). `--timeout` 없으면 끝없이 기다릴 수 있음 | 스크립트가 항상 `--timeout`을 준다. 빌드 중엔 QA를 돌리지 않는다 |
| batch 실행(`{{UNITY_EXE}} -batchmode ...`) | "It looks like another Unity instance is running with this project open" 같은 오류로 바로 끝남(미확인) | CLI 경로를 쓰거나 에디터가 닫힌 때 실행 |
| 에디터가 죽었는데 잠금이 남음 | 다음 열기·batch가 거부됨 | `Temp/UnityLockfile`은 에디터 프로세스가 없을 때만 Lead가 지운다(파일 하나 삭제). 프로세스 확인: `unity pipeline editors --format json`의 `pid` |

## 4. "not built" 약속

하위 에이전트(worker, heavy-worker)는 컴파일하지 않는다. 보고 형식:

```text
Status: done
Result: ... (not built: changed Assets/Scripts/Shop/ShopService.cs, Assets/Scripts/Shop/ShopUI.cs)
```

Lead는 묶음이 끝나면 `{{LEAD_BUILD_CMD}}`를 한 번 돌린다. 오류가 있으면 그 오류 줄을 해당 파일 주인 worker에게
다시 보낸다. 계획의 단계는 "바뀐 대상이 컴파일될 때"만 완료다(Lead `AGENTS.md`).

## 5. 플레이어 빌드 (Lead, 계획이 요구할 때만)

성능 측정({{PERF_TARGET}}), 여러 기계 플레이 시험처럼 실행 파일이 필요할 때만 한다.

```bash
python "{{TOOLS_DIR}}/unity_build.py" --project "{{UNITY_PROJECT_PATH}}" --target {{UNITY_BUILD_TARGET}} --output "{{UNITY_BUILD_OUTPUT}}"
# Build Profile을 쓰는 프로젝트(Unity 6+)
python "{{TOOLS_DIR}}/unity_build.py" --project "{{UNITY_PROJECT_PATH}}" --profile "Windows Development" --output "{{PROJECT_ROOT}}/Builds/Win64Dev/{{GAME_NAMESPACE}}.exe"
```

- 결과 판정: `unity build`는 Unity의 종료 코드만 믿지 않고 빌드 로그의 판정을 읽는다. 실패한 플레이어 빌드는
  Unity가 0으로 끝나도 6이다(출처 위 build-run-test, 미확인). 스크립트는 0이면 `BUILD OK: <경로>`, 아니면
  `BUILD FAILED (exit N); read <log>`를 출력한다.
- 로그: `{{UNITY_PROJECT_DIR}}/Logs/build-<시각>.log`. 찾을 문자열: `error CS`, `Build Finished, Result`, `Exception`(미확인).
- 출력 폴더 `Builds/`는 `.gitignore`(`/[Bb]uilds/`)에 있다. `Assets/` 안에 빌드하지 않는다(에디터가 가져오려 한다).
- 가능한 대상 목록: `unity build "<project>" --list-targets --format json`.
- CLI가 없을 때: `--backend batch --unity-exe "{{UNITY_EXE}}"`는 `-buildWindows64Player`로 Windows 64비트만 만든다.
  다른 대상은 `--execute-method NS.Class.Method`(Editor 폴더의 static 메서드, 실패 시 예외 또는
  `EditorApplication.Exit(1)`)를 쓴다.

## 6. 확인한 것

| 확인 | 결과 |
|---|---|
| `unity_lead_rebuild.py`, `unity_build.py` `--help`, `py_compile` | 통과 (2026-11-08, Python 3.11, 키트 작성 기계) |
| `unity_lead_rebuild.py`를 가짜 `unity` CLI(컴파일 오류 JSON, 종료 6)로 실행 | 위 2절 출력, 종료 1 |
| `--mode restart`를 `--save` 없이 | `RESTART REFUSED`, 종료 4 |
| 실제 Unity 6.3에서 실행 | 미확인 (adapter.md 「빈 항목」) |
