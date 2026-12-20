# 알려진 문제 (omp, Windows, 그리고 Tern을 쓸 때)

우리가 실제로 겪은 문제와 해결이다. 각 항목: **증상 / 원인 / 해결 / 확인 / 출처**.

**Tern은 선택이다.** Tern은 omp와 함께 쓰는 터미널 앱(비공개 베타)이다. 쓰지 않으면 이 문서에서 「Tern」이 붙은 항목(K-06, K-07, K-09, K-10, K-20~K-24, K-27 등)은 건너뛴다. 키트는 일반 터미널의 omp로도 전부 동작한다([`tern-setup.md`](tern-setup.md)).
버전이 적힌 항목은 그 버전에서 확인한 것이다. 올린 뒤에는 "확인" 줄로 다시 시험한다.

- 새 불편을 겪으면 `{{TOOL_ISSUES_LOG}}`에 날짜 행으로 남긴다 (프로젝트 `AGENTS.md` 규칙).
- 출처 표기: `불편사항.md:N`은 원래 기록 파일의 행, `L<n>`은 교훈 번호(`docs/lessons.md`), `#n`은 omp 또는 Tern 이슈 번호.
- omp 소스 위치(`crates/...`, `packages/...`, `docs/...`)는 omp `v18.18.1` 태그 기준이다.

## 목록

| ID | 한 줄 | 분류 |
|---|---|---|
| K-01 | Windows에서 맨 `git`이 "파일을 찾을 수 없습니다"로 실패 | omp 18.18.1 버그 |
| K-02 | `bash.gitGuard`가 `git clean`, 파일 삭제, 경로로 부른 git을 못 막음 | omp 한계 |
| K-03 | 서브에이전트는 `AGENTS.md`를 받지 못함 | omp 설계 |
| K-04 | 에이전트 `tools:`로 MCP, 확장 도구를 막을 수 없음 | omp 설계 |
| K-05 | 서브에이전트가 또 서브에이전트를 띄움 (기본 깊이 2) | omp 기본값 |
| K-06 | 링크(junction/symlink)로 설치한 플러그인이 Tern 안에서 omp 시작을 죽임 | Windows + Tern |
| K-07 | WinGet 링크 실행 파일이 Tern PowerShell에서 실패 | Windows + Tern |
| K-08 | `browser` 탭을 동시에 여러 개 열면 omp가 죽음 | omp(Bun) 버그 |
| K-09 | 창을 닫았더니 Tern 세션이 사라짐 | Tern |
| K-10 | 글자 입력이 늦게 보임 (입력 지연) | Tern + omp + 부하 |
| K-11 | 에디터 재빌드 뒤 MCP가 끊기고 서브에이전트는 다시 연결 못 함 | omp + 엔진 |
| K-12 | 이전(migration) 때 MCP 서버를 추측으로 빼서 기능이 깨짐 | 운영 실수 |
| K-13 | `orchestrate` 단어가 승인 단계를 건너뛰게 함 | omp 기능 |
| K-14 | advisor가 토큰을 많이 씀 | omp 기능 |
| K-15 | 서브에이전트가 최고 사고 수준으로 뜸 | omp 동작(보고) |
| K-16 | omp 기본 지시 "끝날 때까지 계속"과 "같은 실패 두 번이면 멈춤"이 충돌 | 지시 충돌 |
| K-17 | omp `task` 틀은 단계와 API를 요구하고 우리 브리프는 끝 상태를 줌 | 지시 충돌 |
| K-18 | "에디터는 Lead만" 규칙을 도구로 강제할 수 없음 | omp 한계 |
| K-19 | 판정 키가 없으면 Jev 대신 일반 모델이 조용히 판정 | omp 동작 |
| K-20 | `tern ctl` 경로의 백슬래시가 사라지고, Python에서 부른 `tern.com`은 출력이 비어 있음 | Tern + bash |
| K-21 | Tern 자동 업데이트가 작업 중 데몬을 재시작 | Tern |
| K-22 | Tern 로그의 `os error 1314` 경고 | Tern, 영향 미확인 |
| K-23 | `tui.maxFps`가 Tern 안에서 적용되지 않음 | omp + Tern |
| K-24 | 몇몇 Tern 플러그인이 Windows에서 안 됨 | Tern 생태계 |
| K-25 | 상태줄 `rightSegments`가 무시됨 | omp 설정 |
| K-26 | `shellPath`를 바꿔도 bash 도구는 그대로 | omp 설정 |
| K-27 | `.md`가 보드로 안 열리고, 보드에 읽기 전용이 없음 | Tern |
| K-28 | 엔진 언어 서버의 거짓 오류 | 엔진별 |

## K-01 Windows에서 맨 `git` 실패 (omp 18.18.1)

- **증상**: omp bash 도구에서 `git status`를 실행하면
  `bash: line 1: C:\Program Files\Git\cmd\git: 지정된 파일을 찾을 수 없습니다.`가 나오고 종료 코드 127. `type git` → `git is a shell builtin`.
- **원인**: `bash.gitGuard: true`이면 omp 내장 bash의 `git` 내장 명령이 먼저 실행된다(`docs/settings.md:713`). 이것이 실제 git을 찾는 `git_path()`
  (`crates/pi-shell/src/tools/git.rs:220-245`)는 `git.exe`가 있는지 확인하지만, 확장자 없는 `...\cmd\git`을 돌려준다. 그 경로로 실행하면 실패한다.
  이 확인 분기는 unix가 아닌 경우(Windows)에만 쓰인다. macOS/Linux에서는 이 증상이 없을 것으로 본다 [INFERENCE: 소스만 읽음].
- **해결**: git은 전체 경로로 부른다. `"C:/Program Files/Git/cmd/git.exe" status`. 프로젝트 `RULES.md`와 브리프에 이 경로를 적는다.
  - 대가: 경로로 부른 git은 gitGuard를 거치지 않는다. 그래서 destructive-guard 확장이 경로로 부른 git도 검사한다 (K-02, 교훈 L6).
  - 검증만 하고 적용하지 않은 임시 방법: 진짜 `mingw64\bin\git.exe`를 확장자 없는 이름으로 PATH 앞쪽에 복사.
  - gitGuard는 실행 전에 돈다. 그래서 맨 `git stash`는 여전히 거부되고, 가드를 통과하는 명령(`--version`, `status`, `log`)만 실행 단계에서 실패한다.
  - gitGuard를 끄면 맨 `git`이 될 것으로 보이지만 시험하지 않았다 [INFERENCE]. 끄면 보호가 사라지므로 하지 않는다.
- **확인**: omp bash에서 `git --version`. 위 오류가 나오면 아직 버그가 있다. `"C:/Program Files/Git/cmd/git.exe" --version` → `git version 2.x`.
- **출처**: `불편사항.md:76`, 2026-11-08 재현.

## K-02 gitGuard의 빈틈

- **증상**: `bash.gitGuard: true`인데도 `git clean -fd`, `rm`, 경로로 부른 `git.exe stash`는 막히지 않는다.
- **원인**: gitGuard가 막는 것은 `stash`(list/show/create 제외), `reset --hard`, 다른 커밋으로의 reset, `switch`, 브랜치 checkout, 경로 checkout/restore뿐이다. 내장 `git` 명령에서만 검사한다.
- **해결**: 프로젝트에 `harness/omp/extensions/destructive-guard.ts`를 설치한다. 재귀 삭제, `git clean`, 금지 git 명령을 경로로 부른 경우까지 OS 임시 폴더 밖에서 막는다.
  규칙(`RULES.md`)에도 "stash, reset, checkout, switch, restore, clean 금지, 내가 만들지 않은 파일 삭제 금지"를 둔다.
- **이유**: 여러 에이전트와 사용자의 커밋 안 된 작업이 한 작업 트리에 있다. 한 번의 `git clean`이 남의 작업을 지운다 (교훈 L5, L6).
- **확인**: 프로젝트에서 omp를 새로 시작하고 `/extensions` → destructive-guard가 보인다. 임시 폴더 밖에서 `git clean -n`을 시켜 막히는지 본다.

## K-03 서브에이전트는 `AGENTS.md`를 받지 못한다

- **증상**: `AGENTS.md`에 쓴 규칙을 서브에이전트가 모른다.
- **원인**: 사용자 `~/.omp/agent/AGENTS.md`와 가장 가까운 비어 있지 않은 `.omp/AGENTS.md`는 메인 세션과 advisor에게만 간다 (`docs/context-files.md:24-27`).
  `RULES.md`는 모든 요청에 붙고 서브에이전트도 받는다.
- **해결**: 서브에이전트가 지킬 규칙은 `.omp/RULES.md`, `.omp/rules/*.md`, 에이전트 파일에 둔다. `AGENTS.md`에는 Lead 전용 내용만 둔다 (교훈 L1).
- 주의: 가장 가까운 비어 있지 않은 `.omp/` 폴더 하나가 찾기를 맡는다. 위 폴더로 거슬러 올라가지 않는다.

## K-04 `tools:`로 MCP를 막을 수 없다

- **증상**: 에이전트 파일 `tools:` 목록에 없는데도 MCP 도구(예: unreal-mcp)가 서브에이전트에게 보인다.
- **원인**: "MCP, extension, and custom tools remain additive" (`docs/task-agent-discovery.md:38`, `packages/coding-agent/src/task/executor.ts:5063-5070`).
- **해결**: 도구 목록이 아니라 규칙으로 막는다. "PIE와 에디터 시나리오는 QA 에이전트만"처럼 `RULES.md`와 에이전트 본문에 쓴다. MCP 호출은 `xd://` 경로에 JSON을 `write`하므로 `read`, `write`가 있으면 쓸 수 있다.

## K-05 중첩 위임

- **원인**: `task.maxRecursionDepth` 기본값이 2.
- **해결**: 프로젝트 `.omp/config.yml`에 `task.maxRecursionDepth: 1`. Lead만 위임한다 (교훈 L7).
- **확인**: `omp config get task.maxRecursionDepth` → `1`.

## K-06 링크로 설치한 플러그인이 omp를 죽인다 (#14315, #16844)

- **증상**: Tern 안에서 omp가 시작하자마자 `EUNKNOWN`으로 죽는다. 링크 플러그인 업그레이드는 `EPERM`.
- **원인**: Windows RedirectionGuard(`EnforceRedirectionTrust`)가 Tern 프로세스에서 junction을 믿지 않는다. Windows 오류 448 `ERROR_UNTRUSTED_MOUNT_POINT`.
- **해결**: 플러그인과 스킬 팩은 **복사**로 설치한다. `omp plugin link`, `mklink /J`, 심볼릭 링크를 쓰지 않는다 (교훈 L14).
- **확인**: 설치 폴더에서 `Get-Item <폴더> | Select-Object LinkType` → 비어 있어야 한다.

## K-07 WinGet 링크 (#15395)

- **증상**: WinGet으로 받은 도구(예: clangd)를 Tern PowerShell에서 부르면 실패한다.
- **해결**: 실제 exe 경로를 쓴다. 예: zip을 받아 풀고 그 `bin\clangd.exe`를 설정에 적는다 (교훈 L15).

## K-08 `browser` 탭 병렬 (#14907)

- **증상**: 한 에이전트가 browser 탭을 동시에 여러 개 열면 omp가 죽는다. 원인은 Bun 버그 oven-sh/bun#44735.
- **해결**: 탭은 하나씩 연다. 여러 페이지 조사는 서브에이전트 여럿에 나눈다 (교훈 L19).

## K-09 창을 닫으면 세션이 사라진다

- **증상**: Tern 창이 둘일 때 하나를 닫았더니 그 창의 세션(예: 프로젝트 세션)이 영영 사라졌다.
- **원인**: 여러 창 중 하나를 닫으면 그 창의 세션이 끝난다. 잃은 세션은 되살릴 수 없다 (tern-sdk #199, #204). 데몬 로그에 `window closed for good`.
- **해결**: 창은 하나만 쓴다. 끝낼 때는 팔레트 **Quit Tern**(action `quit`, PC 기본 키 Alt+F4)로 끝낸다 (교훈 L17). 자세한 규칙: [`tern-setup.md`](tern-setup.md) 5절.
- **복구**: omp 대화는 남는다. `~/.omp/agent/sessions/--<프로젝트 경로>--/`. 새 세션을 만들고 `omp`에서 `/resume`으로 이어간다.
- 미확인: 창 X 버튼이 "창 닫기"인지 "끝내기"인지, Alt+F4가 OS보다 Tern에 먼저 가는지.

## K-10 입력 지연

- **증상**: 친 글자가 늦게 나온다. 하루 동안 omp `ui.loop-blocked` 596번, 중앙값 373 ms, 최대 4.9 s.
- **원인**: 글자는 Tern 창 → 데몬 → OpenConsole → omp 메인 스레드 → TSP 프레임 → Tern을 돌아 나온다. headless Blender(3.7~4.5코어)와 뒤에 있는 엔진 에디터(2.3~2.5코어)가 Normal 우선순위인 이 프로세스들의 CPU를 빼앗는다.
  omp는 프레임 확인 2개를 기다린다(`packages/tui/src/native/backend.ts:13-16, 526-530`).
- **측정** (같은 부하, 각 5분): Normal에서 14번, 합 11.3 s, 최대 1.7 s, 18 s 멈춤 1번. 아래 3번 적용 뒤 4번, 합 1.4 s, 최대 0.53 s, 멈춤 없음.
- **해결** (교훈 L20):
  1. 엔진 에디터를 뒤에 둘 때 CPU를 줄인다. Unreal: Editor Preferences "Use Less CPU when in Background" 켬(`bThrottleCPUWhenNotForeground=True`). 대가: 뒤에 있을 때 PIE가 3 fps. PIE 시나리오 동안만 QA가 끄고 끝나면 켠다 (`engines/unreal/`).
  2. 에이전트 Blender는 BelowNormal 우선순위(자식 프로세스도 물려받음), 창 없는 배경 실행, `--threads` 제한으로 띄운다 (`tools/blender/blender_agent.py`).
  3. Tern, OpenConsole, omp를 AboveNormal로 올린다. 재시작하면 원래대로 돌아간다.
     ```powershell
     Get-Process tern,OpenConsole,omp | ForEach-Object { $_.PriorityClass = 'AboveNormal' }
     ```
     관리자 권한 없이 되는지는 [INFERENCE]다. 시작할 때 자동으로 적용하는 방법(관리자 작업)은 승인되지 않아 쓰지 않는다.
  4. Tern `settings.json`에 `"frames_queued": 1`. 먼저 파일을 백업하고, 다시 읽은 뒤 Tern 로그에 `settings loaded`와 오류 없음을 본다.
  5. 무거운 부하 중에는 동시에 도는 서브에이전트 수를 줄인다.
- **확인**: omp 로그에서 `ui.loop-blocked` 줄 수를 5분 동안 센다. 위 수치와 비교한다.
- **출처**: `불편사항.md:79`.

## K-11 재빌드 뒤 MCP 끊김

- **증상**: 엔진 에디터를 다시 빌드하거나 재시작하면 에디터 MCP 연결이 끊긴다. 백그라운드 서브에이전트는 다시 연결할 수 없다.
- **원인**: `/mcp reload`는 메인 세션 명령이다. 다만 에디터가 다시 뜬 뒤 첫 MCP 호출에서 omp가 자동으로 다시 붙는다(실패한 시작 연결이 재시도되지 않는 경우와 차단기가 걸린 경우만 예외).
- **해결**: 빌드, 에디터 시작과 종료, 첫 호출로 다시 붙기(`list_toolsets`), 필요할 때만 `/mcp reload`는 Lead만 한다. 서브에이전트는 "not built" 또는 blocked로 보고한다 (교훈 L21). 엔진별 절차: `engines/<engine>/editor-lifecycle.md`.

## K-12 MCP 서버를 추측으로 빼지 않는다

- **증상**: 설정을 옮기면서 agent-audio MCP를 "안 쓰는 것"으로 보고 뺐더니 소리 생성이 깨졌다.
- **해결**: 옮기기 전에 각 MCP 서버를 어디서 쓰는지 문서와 기록에서 확인한다. 확인 못 하면 남겨 둔다 (교훈 L16). 확인: `/mcp`에서 서버 목록과 연결 상태.

## K-13 `orchestrate` 마법 단어

- **원인**: 메시지에 `orchestrate`가 있으면 omp가 "phase 끝은 멈출 곳이 아니다, 다음 phase를 같은 턴에 시작하라"는 숨은 안내를 붙인다.
- **위험**: 사용자 승인 단계(phase 3)와 커밋 전 보고를 건너뛴다.
- **해결**: 프로젝트 `magicKeywords.orchestrate: false` (교훈 L8). 확인: `omp config get magicKeywords.orchestrate` → `false`.

## K-14 advisor

- **해결**: `advisor.enabled: false`. 켜야 하면 `reviewMode: agent-end`(마지막 답에서만 검토). 기본값 `turn`은 턴마다 본다 (교훈 L9).

## K-15 서브에이전트 사고 수준

- **증상(보고)**: 에이전트 파일에 `thinking-level`이 없으면 서브에이전트가 최고 수준으로 떠서 비싸다.
- **해결**: 모든 에이전트 파일 앞부분에 `thinking-level`을 적는다 (교훈 L10). `task.enableEffort`는 기본 false.

## K-16, K-17 omp 기본 지시와 우리 규칙의 충돌

- K-16: omp 서브에이전트 기본 지시는 "끝날 때까지 계속". 우리 규칙은 "같은 실패(같은 오류, 시간 초과, 멈춤) 두 번이면 원인을 한 번 진단하고, 못 찾으면 blocked 보고. 시간 초과나 경로, 재시도 수만 바꾼 것은 새 시도가 아니다" (교훈 L3). `RULES.md`가 "이 규칙이 keep-going 기본값보다 우선"이라고 적는다.
- K-17: omp `task` 틀은 단계와 사용할 API를 적으라고 한다. 우리 브리프의 "Done when"은 끝 상태만 적는다. 방법은 에이전트가 정한다 (교훈 L4, `core/workflow/briefs.md`).

## K-18 에디터 수명 규칙은 도구로 강제할 수 없다

- 셸 명령 이름만으로 "에디터 시작"을 가려낼 수 없고, MCP는 `tools:`로 막을 수 없다(K-04). 그래서 규칙과 에이전트 본문으로 막고, 리뷰에서 확인한다 (교훈 L21).

## K-19 판정 키 없음

- **증상**: TypeSafe 키가 없으면 omp가 Jev를 빼고 tiny, smol, default 순으로 판정 모델을 고른다. 결과 숫자는 Jev 것이 아니다.
- **해결**: 키가 없으면 판정 결과를 "skipped/unavailable"로 적는다. 통과도 실패도 아니다 (교훈 L30). 자세히: [`judge-jev.md`](judge-jev.md).
- 미확인: 크레딧이 다 떨어졌을 때의 동작.

## K-20 `tern ctl` 경로와 `tern.com` 호출

- bash에서 `tern ctl board open C:\a\b.md`처럼 쓰면 백슬래시가 사라진다. 슬래시로 쓰고 따옴표로 감싼다: `tern ctl board open "C:/a/b.md"` (교훈 L43).
- Python `subprocess`로 `tern.com`을 부르면 출력이 비어 있다. bash에서 부른다 (교훈 L44).

## K-21 Tern 자동 업데이트

- Windows에서 데몬 업그레이드는 데몬을 재시작한다. 작업 중 세션이 흔들린다. `auto_update: false`로 두고 작업 사이에 직접 올린다 (교훈 L45).

## K-22 `os error 1314`

- Tern 로그에 prompt-control 파일 관련 `os error 1314` 경고가 보인다. 영향은 미확인. 기능 이상이 함께 보이면 `{{TOOL_ISSUES_LOG}}`에 남긴다.

## K-23 `tui.maxFps`

- Tern(TSP) 화면에서는 omp `tui.maxFps`(기본 30)가 적용되지 않는다 (`packages/tui/src/tui.ts:2950-2952`). 입력 지연을 이 값으로 고치려 하지 않는다. K-10을 본다.

## K-24 Windows에서 안 되는 Tern 플러그인

| 플러그인 | 이유 |
|---|---|
| tern-omp-bridge | Linux 전용 |
| tern-periscope | POSIX 전용 |
| workspaces | Windows 경로를 처리하지 못함 |
| tern-paste-image | PowerShell 7(pwsh) 필요 |
| longrun | 보류. Tern 셸에서 사람이 친 명령만 잡는다. omp bash 도구로 돌린 빌드는 Tern 프롬프트를 거치지 않아 알림이 오지 않는다 (키트 주인 사본의 `tern/06`:69, 키트에는 없음) |

확인: `tern plugin list`.

## K-25 상태줄 `rightSegments`

- `statusLine.rightSegments`는 `statusLine.preset: custom`일 때만 읽는다 (`packages/tui/src/status-line/component.ts:2765, 2780-2785`). 설정 예: `personal/omp-ui.yml.snippet`.

## K-26 `shellPath`

- `shellPath`는 서비스, 터미널, `!` 명령용이다. bash 도구 호출은 항상 omp 내장 bash다 (`docs/settings.md:734`). 그래서 K-01은 `shellPath`로 고칠 수 없다.

## K-27 보드

- `.md`를 그냥 열면 일반 마크다운으로 열린다. 팔레트 `Open as board` 또는 `tern ctl board open "<path>"`로 연다.
- 보드에는 읽기 전용 모드가 없다. 잘못 끌어 바꾸면 Ctrl+Z 또는 `git diff`로 되돌린다.

## K-28 언어 서버의 거짓 오류

- 예: Unreal C++에서 clangd가 UCLASS 줄마다 거짓 오류를 낸다 (교훈 L24). 엔진별 설정은 `engines/<engine>/` 문서를 본다.
- 원칙: 언어 서버 오류는 참고만 한다. 판단은 엔진 빌드 결과로 한다.
