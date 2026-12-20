# omp 사실 정리 (설정을 설계할 때 알아야 할 것)

omp가 실제로 어떻게 동작하는지, 우리 설정이 기대는 사실만 모았다. 모두 omp `v18.18.1` 소스와 문서, 또는 이 컴퓨터의 실제 출력으로 확인했다.
출처 경로(`docs/...`, `packages/...`)는 omp 저장소 안 경로다. omp를 올리면 끝 절의 방법으로 다시 확인한다.

## 1. 어떤 지시 파일이 누구에게 가는가

| 파일 | 메인 세션(Lead) | advisor | task 서브에이전트 | 출처 |
|---|---|---|---|---|
| `~/.omp/agent/AGENTS.md` (사용자) | 받음 | 받음 | **안 받음** | `docs/context-files.md:24-27` |
| 프로젝트 `.omp/AGENTS.md` | 받음 | 받음 | **안 받음** | 같은 곳 |
| `~/.omp/agent/RULES.md`, 프로젝트 `.omp/RULES.md` | 매 요청 | 매 요청 | 매 요청 | `docs/context-files.md:53` |
| `.omp/rules/*.md` (규칙 파일) | 조건이 맞을 때 주입 | 같음 | 같음 | TTSR 문서 (`docs/ttsr-injection-lifecycle.md`) |
| 에이전트 파일 본문 `.omp/agents/<name>.md` | - | - | 그 에이전트만 | `docs/task-agent-discovery.md` |
| 스킬 `.omp/skills/<name>/SKILL.md` | 설명만 목록에, 본문은 `skill://`로 읽을 때 | 같음 | 같음 | |

규칙:
- 서브에이전트가 지켜야 하는 것은 `RULES.md`, 규칙 파일, 에이전트 파일에 둔다. `AGENTS.md`에만 두면 서브에이전트는 모른다 (교훈 L1).
- 가장 가까운 비어 있지 않은 `.omp/` 폴더 하나가 프로젝트 파일 찾기를 맡는다. 그 위 폴더의 `.omp/`로 거슬러 가지 않는다.
  그래서 하위 폴더에 빈 `.omp/`가 아닌 `.omp/`를 만들면 프로젝트 규칙이 통째로 가려진다.
- `RULES.md`는 모든 요청에 붙으므로 짧게 유지한다. 측정값: [`context-budget.md`](context-budget.md).

## 2. 에이전트 파일 앞부분(frontmatter)

쓸 수 있는 키 (`docs/task-agent-discovery.md`): `name`, `description`, `tools`, `spawns`, `model`(문자열 또는 목록, `"@role"` 가능), `thinking-level`,
`output`, `blocking`, `structured`, `autoloadSkills`, `read-summarize`, `prewalk`, `advisor`.

- `model: "@worker"`처럼 역할 이름을 쓴다. 모델은 `modelRoles` 한 곳에서 바꾼다.
- `thinking-level`은 모든 에이전트 파일에 적는다 (교훈 L10). `task.enableEffort` 기본값은 false.
- `tools:`는 내장 도구를 제한한다. MCP 서버는 별도 `mcp:` 목록에 명시한다. `mcp: []`은 서버를 부여하지 않으며,
  `memory: false`는 지속 메모리를 끈다. 설치한 omp 버전이 이 필드를 실제로 적용하는지 신뢰한 프로젝트에서 확인한다.
- 에이전트 파일은 사용자 층 `~/.omp/agent/agents/`와 프로젝트 층 `.omp/agents/`에 둔다. 내장 에이전트를 보려면 `omp agents unpack --dir <임시 폴더>`.

## 3. 설정 층과 다시 읽기

- 순서: 내장 < 사용자 `~/.omp/agent/config.yml` < 프로젝트 `.omp/config.yml` < CLI 플래그 < 실행 중 변경.
- 명령: `omp config list|get|set|reset|path`, `--scope global|project`, `--json`.
  - `omp config list --scope global`: 사용자 파일이 쓴 키만, 실제 값과 형식이 함께 나온다.
  - `omp config get <key>`: 합쳐진 최종값.
- 재시작 없이 바뀌는 것: `modelRoles`, `retry.fallbackChains`, `task.agentModelOverrides`, `auth.accountPolicies` (`docs/settings.md:111`). 다음 서브에이전트부터 적용된다.
- 나머지는 omp를 새로 시작해야 확실하다.

## 4. 우리가 바꾼 기본값

| 키 | omp 기본값 | 우리 값 | 층 | 이유 문서 |
|---|---|---|---|---|
| `task.maxRecursionDepth` | 2 (`packages/coding-agent/src/task/settings.ts:477`) | 1 | 프로젝트 | [`known-issues.md`](known-issues.md) K-05 |
| `bash.gitGuard` | false | true | 프로젝트 | K-01, K-02 |
| `magicKeywords.orchestrate` | true (`packages/coding-agent/src/modes/settings.ts:1397`) | false | 프로젝트 | K-13 |
| `advisor.enabled` | false (`packages/coding-agent/src/advisor/settings.ts:16`) | false. 기본값과 같지만 일부러 적는다 (`reviewMode` 기본 `turn`, 켤 때는 `agent-end`) | 프로젝트 | K-14 |
| `task.isolation.enabled` | false (`task/settings.ts:31`. rpc, acp 모드는 다름) | false. 기본값과 같지만 일부러 적는다 | 프로젝트 | [`omp-setup.md`](setup.md) 8단계 |
| `task.completionProbe` | true (`task/settings.ts:516`) | false | 사용자 | omp-setup 4.1 |
| `compaction.idleEnabled` | false (`docs/compaction.md:543`) | true | 사용자 | [`context-budget.md`](context-budget.md) |
| `compaction.modelThresholds` | 없음(창의 약 85%) | `"f250000"` | 사용자 | context-budget |
| `generate_image.enabled` | false (`docs/tools/generate_image.md:13`) | true | 사용자 | omp-setup 4.1 |
| `skills.manualSkills` | 없음 | `["blender-*"]` (아트를 쓸 때) | 프로젝트 | `core/art/blender-setup.md` |
| `ttsr.judge` | - | `auto` | 프로젝트 | [`judge-jev.md`](judge-jev.md) |

바꾸지 않은 기본값: `tools.approvalMode` = `yolo`(도구 실행 때 묻지 않음), `memory.backend` = `off`(교훈 L31: 추측한 교훈이 굳지 않게), `tui.maxFps` = 30.

선택 권장(적용은 사용자 취향): `display.pinnedAgents: full`(기본 `collapsed`), `display.subagentLivePreview: true`(기본 false). 서브에이전트 진행이 화면에 보인다.

## 5. 역할(modelRoles)

| 역할 | 우리 모델 | 쓰는 곳 | 층 |
|---|---|---|---|
| default | claude-opus-5-5:high | Lead | 사용자 |
| smol | claude-haiku-5-5:medium | scout, prewalk | 사용자 |
| tiny | claude-haiku-5-5:low | 세션 제목 | 사용자 |
| task | claude-sonnet-5-5:medium | 내장 task (프로젝트가 `@worker`로 덮음) | 사용자 |
| slow | claude-fable-5-1:high (대체: openai-codex/gpt-6-astra:medium) | escalation | 사용자 |
| judge | typesafe/jev-1.14.0 | 판정 규칙, evidence-gate | 사용자 |
| worker | claude-sonnet-5-5:medium | QA, explorer, task | 프로젝트 |
| heavy | claude-opus-5-5:medium | heavy-worker, 엔진 worker | 프로젝트 |
| heavy_high | claude-opus-5-5:high | 엔진 heavy-worker, blender-modeler | 프로젝트 |
| light | claude-haiku-5-5:medium | writer | 프로젝트 |
| review | openai-codex/gpt-6.1-sol:high | reviewer | 프로젝트 |
| security | openai-codex/gpt-6.1-sol:medium | security-reviewer | 프로젝트 |
| advisor | `@slow` | advisor (꺼져 있음) | 프로젝트 |
| vision | `@worker` | 이미지 질문 (`read shot.png?q=...`) | 프로젝트 |

- haiku는 창이 100K라 압축 기준을 바꾸지 않는다. 큰 코드 읽기를 맡기지 않는다.
- OpenAI 모델은 검토와 escalation 대체에만 쓴다 (교훈 L9).
- 확인: `omp config get modelRoles` → 위 역할이 모두 든 JSON 한 줄.

## 6. 자주 쓰는 명령

| 명령 | 하는 일 |
|---|---|
| `omp login <provider>` / `/login` | 로그인 (anthropic 계정마다, openai-codex, typesafe) |
| `omp usage` | 계정별 한도. `--json`, `--redact` |
| `omp models`, `omp models --kind judge` | 쓸 수 있는 모델, 판정 모델 |
| `/mcp reload` | MCP 다시 연결. 메인 세션만 (K-11) |
| `/extensions`, `/agents`, `/model`, `/settings` | 확장, 에이전트, 모델, 설정 보기 |
| `/new`, `/handoff`, `/resume` | 새 세션, 요약 넘기고 새 세션, 이전 세션 잇기 |
| `Alt+A` | Agent Hub (실행 중 에이전트) |
| `omp skill list` | 스킬 목록 |
| `omp plugin list` | 플러그인 목록 |
| `omp -p --no-session --model <m> "<prompt>"` | 한 번 묻고 끝내기 (시험용) |

## 7. omp 동작을 조사하는 방법 (웹 문서보다 소스)

이유: 웹 문서는 최신 `main` 기준이라 설치한 버전과 다를 수 있다. 우리 설정의 근거는 설치한 버전의 소스다.

1. 소스 클론을 한 번 만든다: `git clone https://github.com/can1357/oh-my-pi {{OMP_SOURCE_CLONE}}`.
2. 설치한 버전을 본다: `omp --version` → 예 `omp/18.18.1`.
3. 그 태그로 읽는다. **checkout하지 않는다**(공유 작업 트리 규칙과 같은 이유로, 클론도 상태를 바꾸지 않고 읽는다).
   ```bash
   git -C {{OMP_SOURCE_CLONE}} show v18.18.1:docs/context-files.md
   git -C {{OMP_SOURCE_CLONE}} grep -n "maxRecursionDepth" v18.18.1 -- docs/
   ```
4. omp를 올린 뒤: `git -C {{OMP_SOURCE_CLONE}} fetch --tags`.
5. 이 조사는 `task` 에이전트에 맡긴다. `scout`에는 bash가 없어서 `git show`, `git grep`을 못 한다 (교훈 L50). Lead가 직접 읽으면 Lead 문맥이 커진다.
- 실패 처리: `fatal: invalid object name 'v18.x.y'`면 태그가 아직 없다. `fetch --tags` 후 다시 한다.
- Windows에서 omp bash 도구로 부를 때는 `git` 대신 git 전체 경로를 쓴다 (K-01).
