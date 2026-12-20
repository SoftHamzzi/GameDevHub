# omp 설치와 설정

새 컴퓨터에서 omp(oh-my-pi 코딩 에이전트)를 설치하고, 우리 설정과 똑같이 맞추는 절차다.
Tern 안에서 쓸 때는 [`tern-setup.md`](tern-setup.md)를 먼저 따르고(Tern이 omp를 함께 설치한다) 이 문서의 2단계를 건너뛴다.

- 확인한 버전: omp `18.18.1`, Tern `0.9.12`, Windows 11 (2026-11-08). 다른 버전이면 각 단계의 "기대 출력"이 조금 다를 수 있다.
- 사용자 단위 설정(모든 프로젝트 공통)만 다룬다. 프로젝트 단위 `.omp/`는 부트스트랩이 `harness/omp/templates/`로 만든다. 그 키의 이유는 이 문서 8단계에 표로 정리했다.
- 설정 층: 내장 기본값 < 사용자 `~/.omp/agent/config.yml` < 프로젝트 `.omp/config.yml` < CLI 플래그 < 실행 중 변경. 아래 층이 같은 키를 덮어쓴다.
- 경로 표기: `~`는 사용자 홈이다. Windows에서는 `%USERPROFILE%`, PowerShell에서는 `$HOME`이다.

## 0. 준비물

| 무엇 | 확인 명령 | 기대 출력 | 없으면 |
|---|---|---|---|
| Git (Windows는 Git for Windows) | `git --version` (PowerShell) | `git version 2.x` | https://git-scm.com 에서 설치. 설치 경로 기본값 `C:\Program Files\Git` |
| Git Bash 경로 (Windows) | `Test-Path "C:\Program Files\Git\bin\bash.exe"` | `True` | 다른 곳에 설치했으면 그 `bin\bash.exe` 경로를 `{{GIT_BASH}}`로 쓴다 |
| Python 3.11 이상 | `python --version` | `Python 3.11.x` 이상 | https://www.python.org 에서 설치. `tools/*.py`가 쓴다 |
| 모델 계정 | 브라우저 로그인 | Claude 구독, OpenAI(Codex) 구독, TypeSafe 크레딧(선택) | 없는 계정의 역할은 9단계대로 다른 모델로 바꾼다 |

## 1. 단계 요약

1. omp 설치 (Tern을 쓰면 생략)
2. 버전 확인
3. 로그인
4. `config.yml` 병합
5. 사용자 `AGENTS.md` 설치
6. `escalation` 에이전트 설치
7. (선택) `models.yml`
8. 프로젝트 층 확인 (부트스트랩 뒤)
9. 모델 바꾸기 (계정이 다를 때)
10. 업그레이드

## 2. omp 설치

Tern을 쓰면 Tern이 omp를 관리한다(`%LOCALAPPDATA%\Tern\omp\bin\omp.exe`가 PATH 맨 앞에 온다). 따로 설치하지 않는다.
따로 설치하면 PATH 순서에 따라 다른 omp가 실행될 수 있다.

Tern 없이 쓸 때, 아래 중 하나 (omp README v18.18.1 기준):

```powershell
# Windows PowerShell
irm https://omp.sh/install.ps1 | iex
# 특정 버전 고정 (README의 -Binary -Ref 인자):
& ([scriptblock]::Create((irm https://omp.sh/install.ps1))) -Binary -Ref v18.18.1
```

```bash
# macOS / Linux
curl -fsSL https://omp.sh/install | sh          # 버전 고정: ... | sh -s -- --binary --ref v18.18.1
bun install -g @oh-my-pi/pi-coding-agent        # bun 1.4.4 이상. README 권장 방법
brew install can1357/tap/omp
```

확인:

```powershell
omp --version          # 기대: omp/18.18.1
where.exe omp          # Windows: 실행되는 omp가 어느 것인지. 첫 줄이 실제로 쓰인다
```

실패 처리:
- `omp`를 찾을 수 없음: 새 터미널을 연다(PATH 갱신). 그래도 없으면 설치 스크립트 출력의 설치 경로를 PATH에 넣는다.
- `where.exe omp`가 두 줄 이상: Tern 사용자는 Tern 것(`...\Tern\omp\bin\omp.exe`)이 첫 줄이어야 한다. 아니면 다른 omp를 지우거나 PATH 순서를 고친다.
- WinGet으로 받은 도구는 Tern의 PowerShell에서 링크가 실패할 수 있다. 실제 exe 경로를 쓴다 ([`known-issues.md`](known-issues.md) K-07, 교훈 L15).

## 3. 로그인 (키는 파일에 쓰지 않는다)

```powershell
omp login anthropic        # Claude 구독 계정. 계정이 둘이면 두 번 실행해 둘 다 로그인
omp login openai-codex     # OpenAI 구독. reviewer, security-reviewer, escalation 대체 모델, 이미지 생성이 쓴다
omp login typesafe         # 판정 모델 Jev. 선택. 자세한 절차: judge-jev.md
```

- 로그인 정보는 `~/.omp/agent/agent.db`에 저장된다. 이 파일은 절대 복사하거나 공유하지 않는다.
- 확인: `omp usage` → 로그인한 계정마다 사용 한도 표가 나온다. 스크린샷을 남길 때는 `omp usage --redact`.
- 모델 확인: `omp models` → 쓸 수 있는 모델 표. 아래 4단계 설정의 모델 id가 이 표에 있어야 한다.
- 실패 처리: 브라우저가 안 열리면 출력된 URL을 직접 연다. `omp models`에 provider가 없으면 그 로그인이 안 된 것이다. 다시 로그인한다.
- 이유: 키를 파일에 쓰면 git에 올라간다. 키는 로그인 저장소나 환경 변수에만 둔다 (교훈 L47).

## 4. `config.yml` 병합

1. 백업한다.
   ```powershell
   $cfg = "$HOME\.omp\agent\config.yml"
   if (Test-Path $cfg) { Copy-Item $cfg "$cfg.bak-$(Get-Date -Format yyyyMMdd)" }
   ```
2. 킷의 두 파일을 기존 파일에 **병합**한다. 전체를 덮어쓰지 않는다(omp가 `setupVersion` 같은 자기 키를 쓴다).
   - [`harness/omp/user/config.yml.snippet`](../../harness/omp/user/config.yml.snippet): 동작 설정. 사람 중립.
   - (키트 주인만) `personal/omp-ui.yml.snippet`: 테마, 상태줄 취향. 키트 주인 사본에만 있다. 다른 사람은 생략한다.
   - 같은 최상위 키(예: `task:`)가 이미 있으면 그 아래에 하위 키를 합친다. 같은 키가 두 번 나오면 YAML 오류다.
3. `{{GIT_BASH}}`를 채운다. Windows 기본값 `C:\Program Files\Git\bin\bash.exe`. macOS/Linux는 `shellPath` 줄을 지운다.
4. 확인:
   ```powershell
   omp config list --scope global
   ```
   기대 출력 (우리 컴퓨터, 2026-11-08):
   ```
   Settings in the global layer:
     modelRoles = {"default":"anthropic/claude-opus-5-5:high","smol":"anthropic/claude-haiku-5-5:medium","tiny":"anthropic/claude-haiku-5-5:low","task":"anthropic/claude-sonnet-5-5:medium","slow":"anthropic/claude-fable-5-1:high","judge":"typesafe/jev-1.14.0"} (record)
     ...
     compaction.idleEnabled = true (boolean)
     generate_image.enabled = true (boolean)
     shellPath = C:\Program Files\Git\bin\bash.exe (string)
     task.completionProbe = false (boolean)
     task.agentModelOverrides = {"reviewer":"openai-codex/gpt-6.1-sol:high","security-reviewer":"openai-codex/gpt-6.1-sol:medium"} (record)
   ```
   두 스니펫을 합친 결과가 우리 실제 `config.yml`과 같다는 것은 YAML을 읽어 비교해 확인했다(`setupVersion`만 다름).
5. 실패 처리:
   - YAML 오류가 나면 들여쓰기(공백만, 탭 금지)와 중복 키를 본다. 백업으로 되돌리고 다시 병합한다.
   - 키 하나만 고칠 때는 파일 대신 명령을 써도 된다: `omp config set task.completionProbe false`.

### 4.1 각 키의 이유

| 키 | 값 | 이유 |
|---|---|---|
| `modelRoles.default` | opus, high | Lead는 계획, 브리프, 통합을 한다. 가장 강한 모델 |
| `modelRoles.smol` / `tiny` | haiku | 탐색, 제목 같은 싼 일. haiku는 창이 100K라 큰 코드 읽기는 프로젝트 explorer(@worker)가 맡는다 |
| `modelRoles.task` | sonnet, medium | 내장 `task` 에이전트. 프로젝트가 `@worker`로 다시 덮는다 |
| `modelRoles.slow` | fable, high | 두 번 실패한 문제만 `escalation`이 쓴다 (`RULES.md` 같은 실패 두 번 규칙, 교훈 L3) |
| `modelRoles.judge` | `typesafe/jev-1.14.0` | 판정 규칙과 evidence-gate. 이유와 한계: [`judge-jev.md`](judge-jev.md) |
| `task.agentModelOverrides` | reviewer, security-reviewer → OpenAI | 검토는 다른 회사 모델이 본다. OpenAI는 검토와 escalation 대체에만 쓴다 (교훈 L9) |
| `task.completionProbe` | `false` | 실행 중인 서브에이전트에 2, 5, 10, 30분마다 "얼마나 됐나" 질문을 보내지 않는다. 끄면 예상 완료 시각 표시만 사라진다 |
| `compaction.modelThresholds` | `"f250000"` | 1M 창 모델이 85%(약 850k)까지 기다리지 않고 250k에서 압축. 측정: [`context-budget.md`](context-budget.md) |
| `compaction.idleEnabled` | `true` | 사용자가 자리를 비운 동안 긴 세션을 줄인다. 기본값은 `false` (omp `docs/compaction.md:543`) |
| `retry.fallbackChains` | fable → gpt-6-astra medium | slow 모델 한도가 끝나도 escalation이 멈추지 않게 |
| `generate_image.enabled` | `true` | 아트 1단계 참고 이미지를 Lead가 만든다. 기본값 `false` (omp `docs/tools/generate_image.md:13`) |
| `shellPath` | Git Bash | 서비스, 터미널, `!` 명령용 외부 셸. bash **도구**는 이 값과 상관없이 omp 내장 bash를 쓴다 (`docs/settings.md:734`) |

## 5. 사용자 `AGENTS.md` 설치

1. 부트스트랩 3단계가 이 절차를 대신한다(`install.py user`). 손으로 할 때: [`core/rules/user.md`](../../core/rules/user.md) 2절의 코드 블록 내용을 복사하고 `{{HARNESS_*}}`는 `blocks.md` 값으로 바꾼다.
2. 같은 파일 1절 값 표대로 `{{USER_ADDRESS}}`, `{{ANSWER_LANGUAGE}}`, `{{DOC_LANGUAGE}}`를 채운다.
3. `~/.omp/agent/AGENTS.md`로 저장한다. 이미 있으면 백업 후 합친다.
4. 확인: 아무 폴더에서 `omp`를 새로 시작하고 "나를 뭐라고 불러?"라고 묻는다. 기대: 값 표의 호칭으로 답한다.
5. 실패 처리: 호칭을 모르면 파일 위치를 `omp config path` 아래로 다시 맞춘다(기대: `<home>\.omp\agent` 꼴. **`<사용자 이름>`은 예시일 뿐 값이 아니다**. 이 PC의 실제 출력을 쓴다).
- 주의: 이 파일은 메인 세션과 advisor에게만 간다. task 서브에이전트에게는 어떤 `AGENTS.md`도 가지 않는다
  (`docs/context-files.md:24-27`, 교훈 L1). 서브에이전트가 지킬 규칙은 프로젝트 `.omp/RULES.md`에 둔다.

## 6. `escalation` 에이전트 설치

부트스트랩 3단계 `user-layer` 블록(`python harness/omp/install.py user ...`)이 `core/roles/escalation.md`의 중립 머리말을 omp
머리말로 바꿔 `~/.omp/agent/agents/escalation.md`에 쓴다. 손으로 할 때도 같은 명령을 쓴다(`--home`, `--values` 필요).

- 확인: omp에서 `/agents` → 목록에 `escalation`이 보인다.
- 이유: 모든 프로젝트에서 "두 번 실패한 문제"를 slow 모델에 넘기는 공통 통로다. `thinking-level: high`를 파일에 적는다 (교훈 L10).
- 프로젝트 `RULES.md`가 더 엄격하면 그것이 이긴다. 예: 에디터 수명은 Lead만 다룬다(교훈 L21). 브리프가 허락해도 서브에이전트는 에디터를 켜지 않는다.

## 7. (선택) `models.yml`

필요 없다. Jev는 omp 카탈로그에 들어 있다. OpenRouter로 Jev를 쓰는 경우만
[`harness/omp/user/models.yml.example`](../../harness/omp/user/models.yml.example)을 본다.

## 8. 프로젝트 층 확인 (부트스트랩이 `.omp/`를 만든 뒤)

프로젝트 루트에서 실행한다. 프로젝트 `.omp/config.yml`은 `harness/omp/templates/config.yml.tmpl`에서 만든다.

```powershell
omp config get task.maxRecursionDepth    # 기대: 1
omp config get bash.gitGuard             # 기대: true
omp config get magicKeywords.orchestrate # 기대: false
omp config get advisor.enabled           # 기대: false
omp config list --scope project          # 프로젝트 층이 쓴 키만
```

| 프로젝트 키 | 값 | 이유 |
|---|---|---|
| `modelRoles` worker / heavy / heavy_high / light / review / security / advisor / vision | 역할 이름 | 에이전트 파일은 `model: "@worker"`처럼 역할만 쓴다. 모델을 바꿀 때 이 블록만 고친다 |
| `task.agentModelOverrides.task` | `"@worker"` | 내장 `task`도 프로젝트 기본 작업 모델로 |
| `task.maxRecursionDepth` | `1` | Lead만 위임한다. 기본값 2면 서브에이전트가 또 서브에이전트를 띄운다 (교훈 L7) |
| `task.isolation.enabled` | `false` (Unreal) | 격리 스냅숏은 1 GiB까지(`docs/tools/task.md:202`). 큰 엔진 저장소는 넘는다. 대신 병렬 브리프의 파일 소유를 나눈다 (교훈 L11) |
| `bash.gitGuard` | `true` | 공유 작업 트리에서 `git stash`, `reset --hard` 등을 막는다. `git clean`과 파일 삭제는 못 막으므로 destructive-guard 확장이 함께 필요하다 (교훈 L5, L6) |
| `magicKeywords.orchestrate` | `false` | 메시지에 그 단어가 있으면 "끝날 때까지 멈추지 마라" 안내가 붙어 사용자 승인 단계를 건너뛸 위험 (교훈 L8) |
| `advisor.enabled` | `false` | 토큰 낭비. 검토는 마지막에 다른 모델이 한다 (교훈 L9) |
| `skills.customDirectories` + `manualSkills` | Blender 팩 경로, `["blender-*"]` | 팩 설명이 요청마다 약 10,000자. 프로젝트에만 등록하고 숨긴다 (교훈 L13, `core/art/blender-setup.md`) |
| `ttsr.judge` | `auto` | 판정 규칙이 judge 역할(Jev)을 쓴다 |
| `auth.accountPolicies` | 선택 | Claude 계정이 둘일 때 먼저 쓸 계정. 값 `{{ANTHROPIC_ACCOUNT_ID_PRIMARY}}`, `{{ANTHROPIC_ORG_ID_PRIMARY}}`는 `omp usage --json`에서 찾는다. 계정 선택자는 `email`도 된다 (omp `docs/auth-broker-gateway.md:353`). 실제 값은 킷 저장소에 넣지 않는다 |

### 8.1 킷 도구 연결 (`{{TOOLS_DIR}}`에 복사한 뒤)

`{{BUG_INDEX_CMD}}`의 엔진별 값은 각 엔진 `adapter.md` 값 표 한 곳에만 있다(교훈 L12: 두 곳에 쓰면 한쪽이 낡는다).

| 엔진 | 값이 있는 곳 | 모양 |
|---|---|---|
| Unreal | [`engines/unreal/adapter.md`](../../engines/unreal/adapter.md) (b) | `python "{{TOOLS_DIR}}/bug_index.py" --src <Game>/Source --ext .cpp,.h --comment //` |
| Unity | [`engines/unity/adapter.md`](../../engines/unity/adapter.md) 2절 | `python "{{TOOLS_DIR}}/bug_index.py" --src Assets --ext .cs --comment "//"` |
| Godot | [`engines/godot/adapter.md`](../../engines/godot/adapter.md) 「자리표시자 값」 | `python "{{TOOLS_DIR}}/bug_index.py" --src game --ext .gd --comment "#"` |

- 계획 폴더가 `DOCS/plan`이 아니면 `--plans <폴더>`, 통과 단어가 다르면 `--pass <단어>`를 붙인다.
- 확인: `{{BUG_INDEX_CMD}} --check` → 기대 마지막 줄 `check: 0 mismatch(es), 0 duplicate(s)`, 종료 코드 0.
- 종료 코드 2와 `error: folder not found`: `--src`나 `--plans` 경로 오타다. 빈 결과로 통과하지 않도록 일부러 실패한다.
- 시험: `python -m unittest {{TOOLS_DIR}}/test_bug_index.py` → `Ran 12 tests ... OK`.
- `status_check.py`: `{{STATUS_CHECK_CMD}} --check` → `status_check: N lines, 0 violation(s)`류의 한 줄과 종료 코드 0. 시험 `python -m unittest {{TOOLS_DIR}}/test_status_check.py` → `Ran 11 tests ... OK`. 설정이 필요하면 도구 옆 `status_check.json`([`status-board.md`](../../core/workflow/status-board.md) §4).
- `code_mapper.py`(필요할 때만): `python "{{TOOLS_DIR}}/code_mapper.py" . -o .claude/PROJECT_CONTEXT.md`. 언어와 한계는 [`context-budget.md`](context-budget.md) 4절.
- `refactor_move_check.py`(C++ 전용): 함수를 파일 사이로 옮기기만 하는 리팩터에서 바뀐 것이 없음을 증명한다. 시험 `python -m unittest {{TOOLS_DIR}}/test_refactor_move_check.py` → `Ran 20 tests ... OK`.

## 9. 모델 바꾸기 (계정이 다를 때)

1. `omp models`로 쓸 수 있는 모델 id를 본다.
2. 없는 provider의 줄만 바꾼다. 예: OpenAI가 없으면 `task.agentModelOverrides`의 reviewer를 Claude 모델로 바꾸고,
   `retry.fallbackChains`를 지운다. 이 경우 "다른 회사 모델이 검토" 이점(교훈 L9)은 없어진다. 사용자에게 알린다.
3. 새 모델의 창이 500k 이상이면 `compaction.modelThresholds`에 그 id로 `"f250000"` 줄을 더한다. 100k~200k 창 모델은 넣지 않는다.
4. `modelRoles`, `task.agentModelOverrides`, `auth.accountPolicies` 변경은 재시작 없이 다음 서브에이전트부터 적용된다 (`docs/settings.md:111`).
5. 확인: `omp config get modelRoles` → 바꾼 값이 보인다.

## 9.1 (선택) `better-pi-rewind` 플러그인: 파일 되돌리기

omp 전용 선택 사항이다. 모델이 고친 파일을 턴 단위로 되돌리는 omp 플러그인(npm 패키지 `better-pi-rewind`)이다. 원본 프로젝트의
`~/.omp/plugins/package.json`에 `"better-pi-rewind": "^0.4.0"`이 있다.

- 설치(사용자 범위, 기본): `omp plugin install better-pi-rewind` (먼저 `--dry-run`으로 무엇을 하는지 본다). 확인: `omp plugin list`. 플러그인은 링크하지 않고 설치한다(교훈 L14).
- 쓰는 법: 되돌리고 싶은 지점으로 가서 **"Restore code only"** 를 고른다(대화는 두고 코드만 되돌림).
- 한계: **셸(`bash`)로 바꾼 파일과 `ast_edit`로 바꾼 파일은 추적하지 못한다.** `edit`/`write`로 바꾼 것만 되돌린다. git 대체가 아니다.
- 백업은 자동으로 지워지지 않는다. 디스크가 차면 사용자가 정리한다(위치는 설치한 판의 플러그인 문서로 확인, **미확인**).

## 10. 업그레이드

- Tern 사용자: Tern이 omp를 올린다. `update.auto`는 Tern 아래에서 무시된다. Tern 업데이트는 작업 사이에만 한다 ([`tern-setup.md`](tern-setup.md), 교훈 L45).
- 단독 설치: `omp update`.
- 올린 뒤:
  1. `omp --version`을 적는다.
  2. omp 소스 클론이 있으면 `git -C {{OMP_SOURCE_CLONE}} fetch --tags`를 실행한다. 조사 방법은 [`facts.md`](facts.md) 끝.
  3. [`known-issues.md`](known-issues.md)의 "버전 고정" 항목을 다시 시험한다. 특히 K-01 맨 `git`이 고쳐졌는지 `git --version`으로 본다.
