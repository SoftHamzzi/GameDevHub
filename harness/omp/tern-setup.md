# Tern 설치와 설정 (선택)

Tern은 omp를 담는 터미널 앱이다. 세션 유지, 보드(`DOCS/STATUS.md`를 카드로 보기), 미리보기 블록, 휴대폰 이어 보기를 준다.
워크플로 자체는 omp(`AGENTS.md`, `RULES.md`, 스킬)가 맡는다. Tern은 화면과 세션만 맡긴다. Tern 없이 일반 터미널의 omp로도 킷 전체가 동작한다.

- 확인한 버전: Tern `0.9.12` (`e498b49`), Windows 11, 2026-11-08.
- Tern은 비공개 베타다. 대기자 명단: https://stencil.so/tern. 문서: https://docs.stencil.so/tern/.
- Tern 설정 키의 전체 표는 온라인 문서에 없다. 아래 키 이름은 Tern 0.9.12 실행 파일 안 `Settings` 구조에서 읽었다. 다른 버전에서는 달라질 수 있다.
- macOS/Linux 절차는 이 컴퓨터에서 확인하지 않았다(미확인). 공식 문서 https://docs.stencil.so/tern/concepts/support-matrix.html 를 본다.

## 1. 설치

1. 대기자 명단 승인 메일의 안내대로 설치한다. Windows 설치 위치: `%LOCALAPPDATA%\Programs\Tern\` (`tern.exe`, CLI는 `tern.com`).
2. 확인 (PowerShell 또는 Tern 안 셸):
   ```powershell
   tern --version        # 기대: tern 0.9.12 (e498b49) 또는 그 뒤 버전
   omp --version         # 기대: omp/18.18.x. Tern이 omp를 함께 설치하고 관리한다
   where.exe omp         # 기대 첫 줄: %LOCALAPPDATA%\Tern\omp\bin\omp.exe
   ```
3. 실패 처리:
   - `where.exe omp` 첫 줄이 다른 omp면 PATH 순서를 고친다. 두 omp가 서로 다른 버전이면 설정 확인 결과가 헷갈린다.
   - omp 설정은 [`omp-setup.md`](setup.md) 3~6단계를 따른다(2단계 설치는 건너뛴다).
- omp 업데이트는 Tern이 관리한다. omp `update.auto`는 Tern 안에서 무시된다. 건드리지 않는다.

## 2. `settings.json`

- 위치: Windows `%APPDATA%\Tern\settings.json`. 팔레트 `Ctrl+Shift+F2`로 연다. 바꾼 키만 파일에 들어간다.
- 고친 뒤 팔레트 **Reload settings** (`Ctrl+Shift+F5`).
- 먼저 백업한다: `Copy-Item "$env:APPDATA\Tern\settings.json" "$env:APPDATA\Tern\settings.json.bak-$(Get-Date -Format yyyyMMdd)"`.

권장 값 (테마 키는 취향이라 빠져 있다):

```json
{
  "status_bar": true,
  "auto_update": false,
  "frames_queued": 1,
  "agents": {
    "notify_needs_attention": true,
    "notify_turn_finished": true
  }
}
```

| 키 | 권장 | 기본값 | 이유 |
|---|---|---|---|
| `status_bar` | `true` | `false` | 폴더, git 브랜치, 마지막 명령이 늘 보인다 |
| `auto_update` | `false` | `true` | Windows에서 데몬 업그레이드가 데몬을 재시작한다(Unix만 셸 유지). 작업 사이에 직접 올린다 (교훈 L45) |
| `frames_queued` | `1` | 미확인 | 입력 지연 대책 중 하나 ([`known-issues.md`](known-issues.md) K-10) |
| `agents.notify_turn_finished` | `true` | `false` | Tern이 뒤에 있을 때 omp 턴이 끝나면 시스템 알림. 빌드와 QA 묶음은 수십 분 걸린다 |
| `agents.notify_needs_attention` | `true` | `true` | omp가 막히거나 물을 때 알림. 기본값이지만 의도를 남긴다 |
| `new_blocks` | 기본 `Shell` 유지 | `Shell` | `Agent`로 바꾸면 탭과 분할을 열 때마다 새 Lead가 생긴다 (교훈 L18) |
| `new_tabs` | 기본 `Focused` 유지 | `Focused` | 새 탭이 지금 패널의 폴더에서 열린다. `Home`으로 바꾸면 모든 세션의 새 탭이 `start_folder`로 간다 |
| `agent_command` | 기본 `omp` 유지 | `omp` | 모델은 여기서 정하지 않는다. 원본은 omp `modelRoles.default` 하나 |
| `agent_placement` | 기본 `split` 유지 | `split` | Lead 옆에 셸이 붙는다 |
| `confirm_close` | 기본 `running_programs` 유지 | 같음 | 일하는 omp를 닫을 때 묻는다 |
| `terminal_ime`, `editor_ime` | 기본 `true` 유지 | `true` | 한글 입력 |
| `native_surfaces` | 기본 `true` 유지 | `true` | omp를 네이티브로 그린다(도구 카드, 표, 그래프) |
| `share_sessions` | 기본 `true` 유지 | `true` | 휴대폰, 웹에서 이어 보기. 안 쓰면 `false` |
| `shell` | 비움 | `""` | Tern은 `powershell.exe`(5.1)를 띄운다. omp bash 도구는 이 값과 무관하게 omp 내장 bash를 쓴다 |

확인:
1. Reload 뒤 데몬 로그 `%LOCALAPPDATA%\Tern\Logs\tern-daemon.log` 끝에 `settings loaded`가 있고 오류 줄이 없다.
2. 상태줄이 보인다(`status_bar`).
3. 실패: JSON 문법 오류면 설정이 안 읽힌다. 백업으로 되돌린다.

## 3. 세션 = 프로젝트

Tern에는 "작업 폴더" 설정이 없다. 그래서 프로젝트마다 세션을 하나 만들고 그 폴더에서 시작한다 (교훈 L18).

```bash
tern new session {{TERN_SESSION}} --cwd "{{PROJECT_ROOT}}"
```

- 이미 `Default` 세션에서 일하고 있으면 이름만 바꾼다: `tern rename Default {{TERN_SESSION}}`.
- 확인: `tern ls --json` → 세션 이름과 `cwd`가 보인다. Tern은 `cwd`를 `C:\...`처럼 역슬래시로 보고한다.
- 잠금(실수로 탭이 닫히지 않게): `tern ctl session lock`. 누를 때마다 잠금과 풀림이 바뀌고, 현재 상태는 CLI로 읽을 수 없다. 팔레트에서 lock으로 찾아 화면으로 확인한다.

### 3.1 탭 배치

| 위치 | 내용 | 이유 |
|---|---|---|
| 탭 1 | omp 하나 (Lead) | 세션당 Lead는 하나. 둘이면 서로 모르는 Lead 둘이 같은 파일을 고친다 (교훈 L18) |
| 탭 1 오른쪽 분할 | PowerShell | 빌드 출력, `git status`를 사람이 직접 볼 때 |
| 탭 1 오른쪽 | `DOCS/STATUS.md` 보드 | 진행과 할 일. Lead가 파일을 고치면 보드가 바로 따라온다 |
| 탭 1 가운데(필요할 때) | 미리보기 블록 | 사용자가 판단할 그림(비교 시트, 참고 이미지, 스크린샷) |

- 보드 열기 (bash): `tern ctl board open "{{PROJECT_ROOT}}/DOCS/STATUS.md"`. 경로는 **슬래시**로 쓰고 따옴표로 감싼다. 역슬래시는 bash에서 사라진다 (교훈 L43).
  그냥 `.md`를 열면 일반 마크다운으로 열린다. 팔레트 `Open as board`로도 된다. 보드에는 읽기 전용 모드가 없다. 잘못 바꾸면 Ctrl+Z나 `git diff`로 되돌린다.
- 미리보기: `tern open --preview "<경로>"`. 탭마다 하나이고, 새로 열면 바뀌며, 포커스는 그대로다. 나란히 비교하려면 `--split right`.
- 서브에이전트는 Lead의 omp 프로세스 안에서 돈다. Tern 패널로 따로 나오지 않는다. 보는 곳: omp `Alt+A`(Agent Hub)와 입력창 위 `Subagents` 목록.
  omp 쪽에서 `display.subagentLivePreview: true`, `display.pinnedAgents: full`을 켜면 더 잘 보인다(선택).
- Tern 안에서 Blender 같은 GUI 창을 품는 블록은 없다. 화면 블록(`new_screen_block`)은 디스플레이 전체를 보여 준다. 3D 모델 확인은 glTF를 내보내 로컬 웹 뷰어를 browser 블록으로 여는 길이 있다 [INFERENCE: 문서상 가능, 시험 안 함].

## 4. Tern CLI를 에이전트가 쓸 때

| 명령 | 하는 일 |
|---|---|
| `tern new session NAME [--cwd DIR] [--keep-open] [-- COMMAND]` | 세션 만들기 |
| `tern rename SESSION NAME` | 세션 이름 바꾸기 |
| `tern open [--split right\|down\|--tab\|--preview] [--wait] PATH` | 파일 열기 |
| `tern ctl board open "<슬래시 경로>"` | 보드로 열기 |
| `tern ctl session lock` | 잠금 전환 |
| `tern ls --json` | 세션, 탭, 패널 목록 |
| `tern inspect` | 창 키. 첫 창의 키는 `""` |
| `tern restart` | 모든 창을 다시 연다. 프로그램은 계속 돈다 |
| `tern plugin list` | 플러그인 목록 |

- `tern.com`은 bash에서 부른다. Python `subprocess`로 부르면 출력이 비어 있다 (교훈 L44).
- `tern ctl state`, `tern ctl tree` 출력은 길다. Lead가 직접 읽지 말고 서브에이전트에 맡긴다 (교훈 L46).
- `--window` 옵션은 명령마다 다르게 동작한다. 창은 하나만 쓰므로 붙이지 않는다.

## 5. 창 규칙 (세션을 잃지 않으려면)

2026-11-08에 창 두 개를 띄운 채 프로젝트 세션이 든 창을 먼저 닫아 두 세션을 잃었다 (교훈 L17).

1. **창은 하나만 쓴다.** 보드는 같은 창의 분할로 연다.
2. Tern을 끌 때는 팔레트 **Quit Tern**(action `quit`, PC 기본 키 Alt+F4)을 쓴다. 출처: https://docs.stencil.so/tern/reference/actions.html "Tabs, windows and sessions".
3. 창을 둘 띄웠다면, 작업 세션이 든 창은 다른 창이 열려 있는 동안 절대 닫지 않는다.
- 이유: 여러 창 중 하나를 닫으면 그 창의 세션 프로그램이 끝나고, 그 세션 묶음에는 다시 닿을 수 없다 (tern-sdk #199, #204). 데몬 로그에 `window closed for good`.
- 복구: Tern 세션은 되살릴 수 없다. omp 대화는 `~/.omp/agent/sessions/--<프로젝트 경로>--/`에 남는다. 3절대로 세션을 다시 만들고 omp에서 `/resume`.
- 미확인: 창 X 버튼이 "창 닫기"인지 "끝내기"인지. Alt+F4가 OS보다 Tern에 먼저 가는지. 헷갈리면 팔레트의 Quit Tern을 쓴다.

## 6. Windows 주의

- 플러그인과 omp 스킬 팩은 **복사**로 넣는다. junction, symlink, `omp plugin link`를 쓰지 않는다. Tern 데몬은 RedirectionGuard를 켜고 돌아서 사용자가 만든 링크를 따라가지 못하고, omp가 시작하다 죽는다 (K-06, 교훈 L14).
  확인: `Get-ChildItem -Recurse -Depth 4 -Attributes ReparsePoint <폴더>` → 아무것도 나오지 않아야 한다.
- WinGet 링크 실행 파일은 Tern PowerShell에서 실패한다. 실제 exe 경로를 쓴다 (K-07, 교훈 L15).
- 입력 지연: 무거운 Blender, 엔진 에디터와 함께 돌릴 때 [`known-issues.md`](known-issues.md) K-10의 대책을 적용한다 (교훈 L20).
- Tern은 Windows 기본 셸이 `pwsh`(PowerShell 7)여도 `powershell.exe`(5.1)를 띄운다 (#15395 작성자 댓글). 사람이 Tern 셸에서 돌릴 PowerShell 스크립트는 5.1에서 시험한다.

## 7. 플러그인

지금은 설치하지 않는다. 후보 대부분이 omp, Tern 내장 기능과 겹치거나 Windows에서 안 된다.
설치할 때는 `tern plugin install <주소>`이고, 플러그인은 파일을 쓰고 프로세스를 띄울 수 있으므로 저장소를 먼저 읽는다.
Windows에서 안 되는 목록: [`known-issues.md`](known-issues.md) K-24. 커뮤니티 목록: https://github.com/theblazehen/awesome-tern.

## 8. 하지 않기로 한 것

| 하지 않는 것 | 이유 |
|---|---|
| `new_blocks: "Agent"` | Lead가 여럿 생긴다 |
| `new_tabs: "Home"` + `start_folder`를 한 프로젝트로 | 기계 전체에 걸려 다른 프로젝트 세션도 그 폴더에서 열린다 |
| `agent_command`에 모델 옵션(`omp --model ...`) | 모델 원본이 두 곳이 된다 |
| Tern ACP 에이전트 설정(`agents.auto_acp`, `agents.mcp`) | Claude Code, Codex용이다. omp는 MCP를 자기 설정(`.omp/mcp.json`)에서 직접 읽는다 |
| Tern 플러그인으로 워크플로 만들기 | 워크플로는 omp가 맡는다 |
| omp 세션 여러 개 동시에 | 병렬은 한 Lead의 서브에이전트로 한다. 엔진 에디터와 함께 돌릴 때 CPU가 모자란다 |

## 9. 설치 확인 체크리스트

| 확인 | 명령 또는 방법 | 기대 |
|---|---|---|
| 버전 | `tern --version` | `tern 0.9.12` 이상 |
| omp 경로 | `where.exe omp` | 첫 줄이 Tern 관리본 |
| 설정 읽힘 | 데몬 로그 끝 | `settings loaded`, 오류 없음 |
| 세션 | `tern ls --json` | `{{TERN_SESSION}}`, `cwd` = 프로젝트 루트 |
| 보드 | `tern ctl board open "<루트>/DOCS/STATUS.md"` | 카드 화면 |
| 플러그인 링크 없음 | `Get-ChildItem ... -Attributes ReparsePoint` | 출력 없음 |
| 창 하나 | 화면 | 창 하나, 끝낼 때 Quit Tern |
