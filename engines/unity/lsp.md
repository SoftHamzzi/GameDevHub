# Unity C# 언어 서버 (LSP)

하네스에 LSP 클라이언트가 있으면 언어 서버가 에이전트에게 정의 찾기, 참조 찾기, 진단을 준다. Unity 프로젝트의 C#에는 **OmniSharp**를 기본으로 쓴다.

## 1. 무엇을 고르나

| 후보 | 장점 | 단점 | 결정 |
|---|---|---|---|
| OmniSharp (`OmniSharp/omnisharp-roslyn`) | 잘 알려진 기본값이 있다(명령 `omnisharp`, 인자 `-z --hostPID $PID --encoding utf-8 --languageserver`, 파일 `.cs`/`.csx`, 루트 표시 `*.sln`, `*.csproj`, `omnisharp.json`, `.git`). 경로만 주면 된다. 예전 VS Code Unity 지원이 이것을 썼다 | 새 기능 개발이 느리다 | **기본** |
| csharp-ls (`razzmatazz/csharp-language-server`) | Roslyn 기반, 활발함, `dotnet tool install --global csharp-ls` | 잘 알려진 기본값이 없어 파일 형식·루트 표시(`fileTypes`, `rootMarkers`)를 직접 적어야 한다. .NET SDK 필요. Unity 생성 `.sln`에서 미확인 | 대안 |
| C# Dev Kit / Roslyn LSP (VS Code) | Microsoft 공식 | VS Code 확장 안에 묶여 있어 AI 도구에서 따로 띄우기 어렵다 | 쓰지 않음 |

`omnisharp`의 기본값을 하네스가 어떻게 주는지는 하네스 README 「LSP」에 있다.

**컴파일 사실의 원본은 LSP가 아니라 Unity 에디터다.** LSP 진단은 `.csproj`가 최신일 때만 맞고, Unity 전용 분석기·정의 기호를
다 모를 수 있다. 에디터의 `unity recompile`(Lead)이 판정이다. LSP 오류와 에디터 결과가 다르면 에디터를 믿는다.

## 2. OmniSharp 설치 (Lead, 한 번)

1. https://github.com/OmniSharp/omnisharp-roslyn/releases 에서 최신 릴리스의 `omnisharp-win-x64.zip`을 받는다. v2.0.0(2026-11-10 최신)의 Windows x64
   파일은 `omnisharp-win-x64.zip`(서버)과 `omnisharp.http-win-x64.zip`뿐이고 `-net6.0` 꼴은 없다. 확인: SampleUnityProject 설치, 2026-11-10.
2. 사용자 도구 폴더에 푼다(예 `C:/Tools/omnisharp/`). WinGet 링크나 PATH 이름에 기대지 않는다: Tern PowerShell에서 WinGet 링크가
   실패한 일이 있다(교훈 L15). 그래서 `{{LSP_EXE}}`는 **절대 경로**다.
3. 확인(`OmniSharp.exe --version`은 쓰지 않는다: v2.0.0은 이 인자를 무시하고 서버를 띄워 멈춘다. 2026-11-10 확인):

```powershell
(Get-Item "C:/Tools/omnisharp/OmniSharp.exe").VersionInfo.ProductVersion
```

예상 출력: `2.0.0+Branch.master.Sha....` 꼴. 서버가 뜨지 않으면 .NET 런타임을 본다(`dotnet --list-runtimes`, 2026-11-10 기계는 `Microsoft.NETCore.App 10.0.3`으로 시작됨).

4. `{{LSP_EXE}}` = 그 경로(슬래시). `adapter.md`의 `LSP_BLOCK`이 하네스 LSP 설정의 서버 목록에 들어간다(`harness/README.md` §5.1):

```json
{
  "servers": {
    "omnisharp": {
      "command": "C:/Tools/omnisharp/OmniSharp.exe",
      "args": ["-z", "--hostPID", "$PID", "--encoding", "utf-8", "--languageserver"]
    }
  },
  "idleTimeoutMs": 600000
}
```

쉬는 서버를 내리는 시간은 하네스 LSP 설정 틀이 정한다(있을 때). OmniSharp는 메모리를 많이 쓰므로 쉬면 내리게 둔다.

## 3. `.sln`과 `.csproj` 만들기

Unity는 솔루션·프로젝트 파일을 저장소에 두지 않는다(`.gitignore`). 에디터가 만든다.

1. 프로젝트의 `Packages/manifest.json`에 `com.unity.ide.visualstudio`(2.0.20 이상)가 있어야 한다. 이 패키지가 VS와 VS Code
   양쪽의 파일을 만든다. 옛 `com.unity.ide.vscode`는 지원이 끝났다(미확인, Unity 패키지 문서).
2. 사용자에게 부탁: Edit > Preferences > External Tools > External Script Editor에서 Visual Studio 또는 VS Code를 고르고
   "Regenerate project files"를 누른다.
3. 확인: `{{UNITY_PROJECT_DIR}}`에 `<폴더 이름>.sln`과 어셈블리마다 `.csproj`(`Assembly-CSharp.csproj`, `{{GAME_NAMESPACE}}.csproj`).
   이 `.sln` 경로가 `{{UNITY_SLN}}`이다.
4. 새 `.asmdef`를 더하거나 패키지를 바꾸면 에디터가 다시 만든다(에디터가 열려 있고 새로 고침이 일어난 뒤). LSP가 새 어셈블리를
   모르면 Lead의 `{{LEAD_BUILD_CMD}}` 뒤 LSP를 다시 시작한다(하네스 README 「LSP」. AI 도구를 다시 열거나 LSP 유휴 시간이 지난 뒤).

`{{UNITY_PROJECT_DIR}}`가 저장소 루트가 아니면 OmniSharp가 `.sln`을 찾도록 AI 도구의 작업 폴더 기준 루트 표시(`*.sln`)가 그 폴더에
맞는지 확인한다. 맞지 않으면 `args`에 `-s`, `"{{UNITY_SLN}}"`를 더한다(OmniSharp의 솔루션 지정 인자, 미확인).

## 4. 동작 확인

1. AI 도구를 다시 연다(LSP 설정은 시작 때 읽는다).
2. explorer에게 짧게: "LSP 도구로 `Assets/Scripts/<아무 파일>.cs`의 첫 클래스 정의 위치와 참조 수를 알려 줘".
3. 예상: 정의 줄과 참조 목록. 진단에 `UnityEngine` 타입을 못 찾는다는 오류(CS0246)가 대량으로 나오면 5절.

## 5. 실패할 때

| 증상 | 원인 | 할 일 |
|---|---|---|
| LSP가 아예 안 뜸 | 경로 오류, .NET 런타임 없음 | `{{LSP_EXE}} --version` 직접 실행 |
| `UnityEngine`·`UnityEditor`를 못 찾음(CS0246) | `.csproj`가 없거나 옛것, 또는 .NET Framework 참조 어셈블리를 못 찾음 | 3절로 다시 만들기. 그래도 그러면 6절의 csharp-ls로 바꾸고, 원인과 해결을 이 표에 적는다 |
| 메모리 과다, 입력 지연 | 큰 솔루션 색인 | `idleTimeoutMs`를 줄이고, Tern 입력이 느리면 LSP를 끈다(교훈 L20). LSP는 편의이지 필수가 아니다 |

## 6. 대안: csharp-ls

```bash
dotnet tool install --global csharp-ls
```

설치 위치(기본 `%USERPROFILE%/.dotnet/tools/csharp-ls.exe`)를 `{{LSP_EXE}}`로 쓰고, `LSP_BLOCK`을 이렇게 바꾼다(기본 설정이 없으므로
파일 형식과 루트 표시를 직접 준다. 키 이름은 `harness/README.md` §5.1, 하네스가 받는지는 미확인):

```json
    "csharp-ls": {
      "command": "{{LSP_EXE}}",
      "args": ["--solution", "{{UNITY_SLN}}"],
      "fileTypes": [".cs"],
      "rootMarkers": ["*.sln"]
    }
```

두 서버가 같은 `.cs`에 함께 뜨지 않게 OmniSharp는 설치하지 않거나 `omnisharp` 항목을 쓰지 않는다(하네스가 PATH에 없는 기본
서버를 건너뛰는지는 미확인).
