# Godot 언어 서버 (GDScript LSP + stdio 다리)

## 1. 사실

- GDScript 언어 서버는 **Godot 에디터 안에** 있다. 에디터가 이 프로젝트를 열고 있을 때만 TCP 포트 6005(기본)로 받는다.
  DAP(디버거)는 6006. 포트는 Editor Settings > Network > Language Server에서 바꾼다(출처:
  https://docs.godotengine.org/en/stable/tutorials/editor/external_editor.html, 실제 설치로 미확인).
- 별도 설치할 서버 실행 파일이 없다. 에디터를 `--lsp-port <port>`로 띄우면 포트를 정할 수 있다(`godot_editor.py start`가
  6005를 준다).
- 하네스 LSP 설정의 서버는 **stdio 프로세스**로 실행된다. 그래서 TCP 서버에 붙는 작은 다리
  `tools/godot_lsp_bridge.py`가 필요하다.
- C# 스크립트는 이 서버가 다루지 않는다(§5).

## 2. 다리 스크립트가 하는 일

`python godot_lsp_bridge.py --port 6005 --root <Godot 프로젝트 폴더>`

1. `127.0.0.1:6005`에 연결한다. 실패하면 stderr에 "Is the Godot editor open on this project? Only the Lead starts it."를
   쓰고 exit 1. LSP 클라이언트는 서버를 쓸 수 없는 것으로 본다(에디터를 대신 띄우지 않는다: 수명 주기는 Lead 몫, 교훈 L21).
2. LSP 클라이언트가 보낸 첫 메시지(`initialize`)의 `rootUri`, `rootPath`, `workspaceFolders`를 `--root` 폴더로 바꾼다. 이유: AI 도구의 작업
   폴더는 저장소 루트인데 Godot은 자기 프로젝트 폴더만 다룬다(다른 루트면 경고하고 잘 동작하지 않을 수 있다, 미확인).
3. 그 뒤로는 바이트를 양쪽으로 그대로 복사한다. 에디터가 닫히면 다리도 끝난다.

가짜 TCP 서버로 확인한 결과(2026-11-09): `initialize`의 `rootUri`가 `file:///.../game`으로 바뀌어 서버에 도착했고, 서버
응답이 stdout으로 그대로 나왔다. 연결 실패 시 exit 1과 위 안내 문구.

## 3. 설정 (부트스트랩 7단계)

`adapter.md`의 `LSP_BLOCK`이 하네스 LSP 설정의 서버 목록 안에 들어간다(형식 `harness/README.md` §5.1).

```json
{
  "servers": {
    "godot-gdscript": {
      "command": "{{LSP_EXE}}",
      "args": ["{{TOOLS_DIR}}/godot/godot_lsp_bridge.py", "--port", "6005", "--root", "{{GODOT_PROJECT_DIR}}"],
      "fileTypes": [".gd"],
      "rootMarkers": ["{{GODOT_PROJECT_DIR}}/project.godot"]
    }
  },
  "idleTimeoutMs": 600000
}
```

- `{{LSP_EXE}}`: Python 3.11+의 **실제 실행 파일 절대 경로**. WinGet이나 Microsoft Store의 `python.exe` 링크는 Tern
  PowerShell에서 실패할 수 있다(교훈 L15). 확인: `"{{LSP_EXE}}" --version` → `Python 3.11.x` 이상.
- `--root`의 상대 경로는 AI 도구의 작업 폴더(저장소 루트) 기준으로 풀린다.
- `rootMarkers`: 하네스가 이 서버를 켤지 정할 때 보는 파일(미확인: 작업 폴더에서만 찾는지, 하위 폴더 경로를 받는지.
  안 켜지면 `["project.godot"]`이나 하네스 폴더 이름으로 바꿔 본다).

확인 순서:

1. Lead: `python "{{TOOLS_DIR}}/godot/godot_editor.py" start --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}"`
   → `READY ... LSP=127.0.0.1:6005`.
2. LSP 상태 확인 → `godot-gdscript` 연결됨(예상, 미확인 출력 형식).
3. 일부러 틀린 `.gd` 줄 하나를 쓰고 LSP 진단 → 오류 한 개. 되돌린다.
4. 에디터를 다시 띄운 뒤에는 LSP 다시 시작(다리 프로세스가 에디터와 함께 끝났기 때문).

## 4. 비용과 알려진 문제

- 비용: 다리는 Python 프로세스 하나(수 MB). 무거운 일은 에디터가 한다. 에디터가 없으면 LSP도 없다. 이것이 Godot에서
  LSP를 "있으면 좋은 것"으로 두는 이유다. 문법 확인의 기준은 `godot_check.py`(`build.md` §3)이다.
- 거짓 오류(미확인, 조사에서 보고된 종류): 새 `class_name`은 에디터가 파일을 다시 읽기 전까지 "찾을 수 없음"으로 나온다.
  에이전트는 LSP 진단만으로 실패를 판단하지 않고 `godot_check.py`로 다시 본다.
- 에디터 하나에 LSP 클라이언트 여러 개(사람의 VS Code + AI 도구)가 붙어도 되는지: 미확인. 문제가 생기면 사람 쪽 연결을 끈다.

## 5. C#

- Godot 에디터 LSP는 C#을 다루지 않는다.
- 선택 1: 하네스의 C# 서버(OmniSharp 계열, `engines/unity/lsp.md`)가 `.sln`을 열게 한다(미확인: Godot이 만든 `.sln`과 맞는지).
- 선택 2: csharp-ls(`dotnet tool install --global csharp-ls`, .NET SDK 필요, 미확인 최소 판).
  ```json
      "csharp": {
        "command": "{{CSHARP_LS_EXE}}",
        "args": [],
        "fileTypes": [".cs"],
        "rootMarkers": ["{{GODOT_PROJECT_DIR}}/{{GAME_TITLE}}.sln"]
      }
  ```
  `{{CSHARP_LS_EXE}}`는 `%USERPROFILE%/.dotnet/tools/csharp-ls.exe`의 절대 경로(기계 경로). 이 멤버는 기본 블록에 없다.
  C#을 쓰기로 했을 때만 `LSP_BLOCK`에 쉼표로 이어 붙인다. `.sln` 이름은 Godot이 프로젝트 이름으로 만든다(미확인).
- C#만 쓰는 프로젝트는 `godot-gdscript` 멤버를 지워도 된다(애드온의 `.gd`를 고칠 일이 없으면).
