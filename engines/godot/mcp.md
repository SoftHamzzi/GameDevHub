# Godot MCP

## 1. 기본값: 엔진 MCP 없음

결정: `{{ENGINE_MCP_BLOCK}}`과 `{{ENGINE_ROOT_MCP_JSON}}`은 빈 블록, `{{ENGINE_MCP_URL}}` = `해당 없음`.

이유:

1. **공식 MCP가 없다.** Godot 엔진에는 Unreal의 ModelContextProtocol 플러그인 같은 공식 서버가 없다(2026-11 조사,
   키트 작성 때 엔진 조사).
2. **가장 많이 쓰이는 커뮤니티 서버(Coding-Solo/godot-mcp, https://github.com/Coding-Solo/godot-mcp)는 명령줄을 감싼다.**
   에디터 띄우기, 프로젝트 실행, 출력 잡기, 버전 확인, 씬 만들기 같은 도구를 준다(미확인: 도구 목록은 판마다 다름).
   에이전트는 bash가 있어 같은 일을 `{{TOOLS_DIR}}/godot/*.py`로 할 수 있고, 스크립트는 판정(PASS/FAIL/INVALID)까지 한다.
   MCP를 쓰면 Node.js 의존이 하나 더 생긴다.
3. **에디터를 띄우는 MCP 도구는 Lead 전용 수명 주기를 깬다.** 에이전트 파일의 도구 목록이 MCP 도구를
   막는다고 믿지 않는다(교훈 L21. 하네스마다 다름, 하네스 README 「알려진 차이」). 하위 에이전트가 MCP로 에디터를 띄우면 규칙만 남고 막을 수단이 없다.
4. 그 밖의 서버(에디터 플러그인으로 씬 트리를 읽고 쓰는 것들)는 조사 당시 만든 지 몇 주 된 작은 저장소였고, 쓰기 권한이
   넓었다. 검증 없이 기본값으로 넣지 않는다.

Unreal에서 MCP로 하던 일의 Godot 대안:

| Unreal(MCP) | Godot(명령줄) |
|---|---|
| 액터·속성 읽기(explorer) | `.tscn`/`.tres`를 텍스트로 읽는다(`agent-blocks.md` EXPLORER) |
| 자동 시험 실행 | `run_tests.py run`(`testing.md`) |
| PIE 시작·정지, 여러 플레이어 | `run_instances.py`(`testing.md` §5) |
| 콘솔 명령 | 게임 쪽 사용자 인자(`-- --scenario=...`)를 읽는 시나리오 스크립트(`testing.md` §7) |
| 화면 캡처 | 시나리오가 `save_png`, 또는 `--write-movie`(`testing.md` §6) |
| 연결 확인 | 없음. 대신 `godot_editor.py status` |

## 2. 연결 확인 (기본 설정)

엔진 MCP가 없으므로 AI 도구의 MCP 목록(하네스 README 「MCP」)에 Godot 서버가 없는 것이 정상이다. 확인할 것은 agent-audio 같은 다른 서버가 그대로
있는지다(교훈 L16).

```text
MCP 목록 보기(하네스 README 「MCP」의 명령)
예상: agent-audio (켰다면) 만 보인다. godot 항목 없음.
```

## 3. 선택: Coding-Solo/godot-mcp 를 Lead 전용으로 쓰고 싶을 때

사용자가 원할 때만 켠다. 켜면 `{{ENGINE_MCP_URL}}` = `npx -y @coding-solo/godot-mcp`.

필요한 것: Node.js 18 이상(미확인 최소 판), `npx`. 확인: `node --version` → `v18.x` 이상.

위험을 줄이는 규칙(켰을 때 `RULES.md`가 아니라 Lead `AGENTS.md`와 이 문서에 둔다):

- 에디터를 띄우는 도구(`launch_editor` 등, 미확인 이름)는 Lead만 부른다. 하위 에이전트 브리프에 이 서버 도구를 쓰라고
  쓰지 않는다.
- 판정은 여전히 `run_tests.py`/`run_instances.py`가 한다. MCP 출력은 참고용.

## 4. 선택 서버를 켤 때 하네스 MCP 설정에 넣을 내용

설치 전이면 `adapter.md`의 `ENGINE_MCP_BLOCK` 표시 줄 사이에 아래를 넣고 부트스트랩 4단계를 돌린다(멤버 끝 쉼표 필수,
하네스 MCP 설정의 `agent-audio` 앞에 들어간다, 형식 `harness/README.md` §5.1). 이미 설치했다면 설치된 하네스 MCP 설정의
`"mcpServers"` 안 `agent-audio` 앞에 직접 넣고 `{{GODOT_EXE}}`를 실제 경로로 쓴다(4단계는 있는 파일을 덮어쓰지 않는다,
`BOOTSTRAP.md` 11절).

```json
		"godot": {
			"type": "stdio",
			"command": "npx",
			"args": ["-y", "@coding-solo/godot-mcp"],
			"env": {
				"GODOT_PATH": "{{GODOT_EXE}}",
				"DEBUG": "false"
			},
			"timeout": 120000
		},
```

- `GODOT_PATH`: 서버가 Godot 실행 파일을 찾는 환경 변수(출처 저장소 README, 미확인 판별 동작).
- Windows에서 `npx`가 AI 도구에서 안 뜨면 `"command": "cmd"`, `"args": ["/c", "npx", "-y", "@coding-solo/godot-mcp"]`로
  바꾼다(미확인; WinGet 링크 문제와 같은 종류면 교훈 L15처럼 실제 `node.exe` 경로를 쓴다).
- 켠 뒤: MCP 다시 붙이기 → MCP 목록에 `godot`이 보이고 도구 목록이 나온다(예상, 미확인). 안 보이면 AI 도구 로그에서 서버 시작
  오류를 읽는다.

Claude Code를 같이 쓰는 경우 같은 서버를 `claude mcp add godot -- npx @coding-solo/godot-mcp`로 등록한다(출처 저장소
README, 미확인).
