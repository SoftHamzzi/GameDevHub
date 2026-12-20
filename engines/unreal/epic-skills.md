# Epic의 Claude Code 플러그인 (Unreal, 선택)

`engines/unreal/`은 기본으로 외부 스킬을 설치하지 않는다. Epic이 낸 플러그인은 **사용자가 원할 때만** 깐다(사용자 결정 2026-11-10: 선택 설치로 권한다).
읽은 날: 2026-11-10. 프로젝트로 들어가는 짧은 글은 `adapter.md`의 `ENGINE_EXTERNAL_SKILLS`다.

## 1. 사실

| 항목 | 값 | 출처 |
|---|---|---|
| 저장소 | https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin | |
| 라이선스 | MIT, Copyright (c) 2026 Epic Games, Inc. | 저장소 `LICENSE` |
| 설치(Claude Code) | `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official`. 마켓이 없으면 먼저 `/plugin marketplace add anthropics/claude-plugins-official`. 팀 공유는 `.claude/settings.json`의 `enabledPlugins` | 저장소 README |
| 확인 | `/plugin`의 Installed 탭에 있다. `/mcp`에 `unreal-mcp`(프록시를 쓰면 `unreal-mcp-proxy`)가 있다. 「현재 레벨의 액터를 다 나열해」가 된다 | 저장소 README 「Verification」 |
| 들어 있는 것 | `skills/unreal-mcp`(+ 참고 `references/setup.md`, `operations.md`), 보조 스킬 `create-toolset`, `unreal-skill`, SessionStart 훅 `hooks/unreal-context.sh` | README, `SKILL.md` |
| 필요한 것 | 에디터에 `ModelContextProtocol`과 `AllToolsets` 플러그인, 서버가 켜진 에디터, 훅용 `bash` | README 「Prerequisites」 |
| 지원 하네스 | **Claude Code 전용**(플러그인 형식과 `claude-plugins-official` 마켓, 훅) | README |
| `.mcp.json` | 넣지 않는다. 만들려면 에디터 콘솔 `ModelContextProtocol.GenerateClientConfig ClaudeCode` | README 「Configuration」 |

## 2. 키트의 `mcp.md`와의 관계

- 같은 Epic `ModelContextProtocol` 플러그인을 가리킨다. 키트 [mcp.md](mcp.md)는 설치 7단계(`.uproject`, 루트 `.mcp.json`, 서버 켜기), 도구 표, 확인 절차를 준다.
  Epic 플러그인은 그 위에 **에이전트가 읽는 사용 설명**(`list_toolsets` → `describe_toolset` → `call_tool` 흐름, 저장 먼저, 결과 확인)을 얹는다. 흐름은 mcp.md 3절과 같다.
- 서버 설정은 키트의 루트 `.mcp.json`이 한다. **`GenerateClientConfig`를 돌리지 않는다.** 그 명령이 `.mcp.json`을 다시 쓰면 키트가 넣은 `agent-audio`(소리 도구) 항목이 사라진다.
- 선택 프록시(`unreal_mcp_proxy`, 에디터가 꺼져 있어도 연결을 유지)를 쓰려면 키트 `.mcp.json`의 `unreal-mcp`를 프록시로 바꿔야 한다. 키트는 프록시를 다루지 않는다
  `미확인`(엔진에 `Extras/Proxy` 폴더가 있을 때만 쓸 수 있다고 README가 적는다).

## 3. Windows: SessionStart 훅이 bash를 요구한다

README가 「Windows는 Git Bash 또는 WSL」이라고 적는다. 훅은 `bash ${CLAUDE_PLUGIN_ROOT}/hooks/unreal-context.sh`다. `bash`가 PATH에 없으면 훅만 돌지 않는다
(MCP 도구와 스킬은 그대로, README). 키트는 Git for Windows를 깔지만 그 설치가 `bash`를 PATH에 넣는지는 확인하지 못했다 `미확인`. 확인은 새 터미널에서 `where bash`.
훅이 하는 일은 「이 저장소는 Unreal 프로젝트다」라는 한 줄 안내라서 안 돌아도 잃는 것이 거의 없다. 일부러 `bash`를 PATH에 넣어 줄 필요는 없다.

## 4. 키트 규칙과 부딪히는 문장 (키트가 이긴다)

| 스킬이 안내하는 것 | 키트 |
|---|---|
| Live Coding 컴파일을 에디터에서 직접(`LiveCodingToolset.CompileLiveCoding`) | 빌드는 Lead만(`{{LEAD_BUILD_CMD}}`). Live Coding 호출 가능 여부는 mcp.md 4절 `미확인` |
| 「Multiple agents can use one editor」 | 한 에디터는 한 번에 한 에이전트. 호출을 겹쳐 보내지 않는다(mcp.md 7절) |
| 서버 시작 `ModelContextProtocol.StartServer`, `bAutoStartServer` | 서버는 `-ModelContextProtocolStartServer`로 켠다(교훈 L22). 에디터 시작은 Lead만 |
| `ProgrammaticToolset.execute_tool_script`(임의 파이썬) | 읽기 외에는 Lead가 승인한 범위에서만. explorer는 읽기 도구만 |
| 「저장 먼저, 대량 변경은 복구점」 | 같은 방향이다. 커밋 또는 저장 뒤에 한다 |
| `--dangerously-skip-permissions` 쓰지 말라(README 「Security」) | 키트도 권한을 올리는 일은 사용자만 한다 |

## 5. 다른 하네스에서

- **플러그인 자체**: Claude Code 전용이라 다른 하네스는 못 깐다.
- **글(스킬 본문)**: `skills/unreal-mcp/`는 MIT라 복사해 쓸 수 있다(저작권 줄 유지). 그 폴더를 하네스의 스킬 폴더에 넣으면 스킬 설명으로 읽힌다. 키트는 이 복사를
  자동으로 하지 않는다 `미확인`(하네스가 이 `SKILL.md`의 머리말 형식을 받는지 확인하지 못했다). 훅과 프록시는 가져가지 않는다.
