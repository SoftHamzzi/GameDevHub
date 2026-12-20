# Unity 공식 스킬

Unity Technologies가 AI 도구용으로 내는 스킬 모음이다. `engines/unity/`가 `ENGINE=unity`일 때 키트가 **기본으로 설치한다**(사용자 결정
2026-11-10: 「유니티인 경우에도 유니티 공식 스킬을 사용할 수 있게」). 설치 절차는 프로젝트의 `.hub/external-skills.md` 1절(어댑터가 렌더)이고,
이 문서는 근거와 하네스별 표다. 읽은 날: 2026-11-10.

## 1. 출처, 라이선스, 고정

| 항목 | 값 | 근거 |
|---|---|---|
| 저장소(키트가 쓰는 쪽) | https://github.com/Unity-Technologies/unity-agent-plugin | README. Claude Code, Codex, Grok, Antigravity, GitHub Copilot CLI용 플러그인이고 `skills/`가 본체 |
| 같은 스킬의 다른 저장소 | https://github.com/Unity-Technologies/skills (`npx skills add Unity-Technologies/skills`) | 그 README: 「Claude Code나 Codex면 공식 플러그인을 써라」 |
| 라이선스 | **Unity Companion License**(Unity 의존 프로젝트용). 두 저장소의 `LICENSE.md` | `https://unity3d.com/legal/licenses/unity_companion_license` |
| 고정 커밋 | `fb5e63e2f37ae4c9dbb2b6ba7de5e83d24bdf498` (2026-11-06, 「publish 16 skills」, 플러그인 0.1.9-beta) | 저장소 커밋 피드 |
| 고정을 바꾸는 법 | `engines/unity/tools/install_official_skills.py`의 `PINNED_COMMIT`을 바꾸고 이 표를 고친다. 바꾸기 전에 Unity 쪽 변경 내용을 읽는다 | |
| 스킬 수 | 34개(고정 커밋, 2026-11-10 실제 설치로 셈): `unity-cli`, `unity-pipeline`, `new-unity-project`, `unity-package-management`, `ui`/`ui-ugui`/`ui-uitk`/`ui-imgui`, `2d-pixel-perfect`, `create-2d-physics`, `fix-3d-physics-collisions`, `audio-setup-mixers`, `optimize-audio`, `localize-unity-project`, `urp-postprocessing`, `migrate-birp-to-urp`, `setup-multiplayer-services`, `build-live-game`, `implement-in-app-purchases`, `craft-game-floors` 등 | 저장소 `skills/` 목록 |

라이선스가 Unity 의존 프로젝트로 쓰임을 조건으로 하므로 키트 zip에 스킬 파일을 넣지 않고(`tools/make_release_zip.py`가 받는 키트 안에 없다),
설치기가 사용자 PC에서 받는다. 설치 위치는 **그 프로젝트의 하네스 스킬 폴더**다(omp `.omp/skills/`, Claude Code `.claude/skills/`, Codex
`.agents/skills/`). 사용자 폴더에 깔면 그 PC의 모든 프로젝트(Unreal 프로젝트 포함)에 Unity 스킬이 보이므로 쓰지 않는다. 설치기는 같은 폴더에
`.gitignore`를 써서 Unity 스킬 폴더와 표시 파일을 저장소에서 뺀다(키트 스킬은 그대로 커밋된다). 그래서 새로 클론한 PC는 설치기를 다시 돌린다.
예외는 **Mixdog** 하나다: 추가 스킬을 플러그인으로만 읽으므로 사용자 폴더 `~/.GameDevHub/unity-official-skills/`를 플러그인으로 만들고,
`set_extension_scope`로 이 프로젝트에만 켠다.

## 2. 스킬이 필요로 하는 것

| 필요 | 설명 | 키트에서 |
|---|---|---|
| Unity CLI(`unity`) | 열린 에디터를 조종하고 에디터 설치·빌드·시험을 한다. Hub가 자동으로 깔기도 한다 | 어댑터 6.5 |
| `com.unity.pipeline` 패키지 | 에디터와 CLI를 잇는다. Unity 6.0+. 없으면 `unity pipeline install` | 어댑터 6.8 |
| 열린 에디터 | 에디터를 조종하는 스킬만. 파일만 고치는 스킬은 필요 없다 | Lead가 연다 |
| Node.js | `npx skills add`를 쓸 때만 | 키트 설치기는 Node 없이 동작 |
| 스킬을 읽는 AI 도구 | 아래 3절 | |

플러그인이 MCP 서버를 쓰지 않는다는 점은 Unity 문서가 적는다(스킬은 CLI 명령을 부른다). 키트의 「Unity는 기본으로 엔진 MCP 없음」과 같다([mcp.md](mcp.md) 1절).

## 3. 설치와 확인

모두 같은 설치기를 쓰고, 하네스 이름이 대상 폴더를 정한다. `$KIT` = 키트 폴더, 명령은 프로젝트 저장소 루트에서 돌린다.

```text
python "$KIT/engines/unity/tools/install_official_skills.py" --harness <omp|claude-code|codex|mixdog>
python "$KIT/engines/unity/tools/install_official_skills.py" --harness <omp|claude-code|codex|mixdog> --verify
```

| `--harness` | 대상 폴더 | 그 밖에 생기는 것 |
|---|---|---|
| `omp` | `<프로젝트>/.omp/skills/` | `.omp/skills/.gitignore` |
| `claude-code` | `<프로젝트>/.claude/skills/` | `.claude/skills/.gitignore` |
| `codex` | `<프로젝트>/.agents/skills/` | `.agents/skills/.gitignore` |
| `mixdog` | `~/.GameDevHub/unity-official-skills/skills/` (사용자 폴더) | 옆에 `plugin.json`. 이어서 Mixdog `add_plugin`, `set_extension_scope` |

다른 폴더가 필요하면 `--dest <폴더>`(사용자 폴더 설치를 고집할 때도 이것. 그러면 `.gitignore`는 쓰지 않는다). 프로젝트가 저장소 루트가 아니면
`--project <폴더>`. 도구 안 확인은 하네스 README 「외부 스킬」 절과 프로젝트 `.hub/external-skills.md`에 있다(사용자용 한 장 표:
`docs/install/engine-unity.md` 6절). 공통 확인: `--verify`가 `official-skills OK (N skills, commit fb5e63e2f3, ...)`를 낸다(프로젝트 설치면 `.gitignore`가
설치된 스킬 목록과 같은지도 본다). 도구 안 확인과 `--verify`가 모두 맞으면 「통과」, 도구가 스킬을 안 읽으면 「실패」로 적는다. 확인 기록은 6절.

대안(자동 갱신을 원할 때, 고정 없음): Unity 플러그인 마켓 설치(Claude Code와 Codex가 지원). 같은 스킬을 두 길로 깔면 두 번 보이므로 한 길만 쓴다.
플러그인 길은 커밋 고정을 키트가 확인하지 못했다 `미확인`. 명령은 하네스 README에 있다.

## 4. 키트 규칙이 스킬보다 먼저인 곳

`adapter.md`의 `ENGINE_EXTERNAL_SKILLS`가 프로젝트로 들어가는 표다. 근거를 보탠다:

- `unity-cli` 스킬은 「에디터가 열려 있으면 파일을 손으로 고치지 말고 에디터를 조종하라」, 「`unity status`로 연결 확인 후 `unity command`로 장면을 바꿔라」,
  「에디터가 안 뜨면 `unity open`」이라고 쓴다. 키트는 이 중 `unity status`(읽기)와 `editor-lifecycle.md` 6절 표의 명령만 하위 에이전트에게 열고,
  열기·닫기·컴파일·빌드는 Lead만 한다. 스킬 문장이 이 규칙을 못 바꾼다.
- `unity-cli` 스킬은 「`unity bug`는 로그를 Unity로 보내니 사용자가 허락할 때만」이라고 이미 쓴다. 키트도 같다.
- `unity-cli` 스킬은 「셸이 있으면 MCP 대신 CLI」라고 쓴다. 키트 [mcp.md](mcp.md) 1절과 같은 결론이다.
- 「기본 경로」를 정해 두는 스킬(`new-unity-project`), 미술·메뉴·소리를 정해 주는 스킬(`craft-game-floors`), 서비스를 고르는 스킬(`build-live-game`,
  `setup-multiplayer-services`, `implement-in-app-purchases`)은 사용자가 고르는 일을 AI가 대신 하게 만들 수 있다. 후보로만 읽는다.
- 이 스킬들이 가격, 확률, 보상 수치를 제안하면 사람이 정할 값이다(키트의 `balance-numbers` 규칙과 같은 자리).

## 5. 업데이트

고정 커밋을 바꾸면 같은 명령을 다시 돌린다. 설치기는 자기가 깐 폴더(`.unity-official-skills.json`에 이름이 있는 것)만 덮어쓰고, 같은 이름의
다른 폴더가 있으면 `--force` 없이는 멈춘다. Unity가 지운 스킬은 다음 설치에서 같이 지워진다. 대상 폴더에 설치기가 쓰지 않은 `.gitignore`가 이미 있으면
아무것도 복사하지 않고 멈춘다(그 줄을 손으로 합친 뒤 지우거나 옮기고 다시 돌린다).

## 6. 확인 기록 (처음 설치한 프로젝트가 채운다)

| 하네스 | 날짜 | 결과 | 메모 |
|---|---|---|---|
| omp 18.18.6 | 2026-11-10 | 통과 | SampleUnityProject(`<project>`, 실제 Unity 6000.6.8f1 프로젝트)에서 `--harness omp`: 실제 다운로드, `official-skills OK (34 skills, commit fb5e63e2f3, .omp/skills)`. 34개 `SKILL.md` 머리말 모두 `name`이 폴더 이름과 같고 `description`이 있다. `omp skill list --json`(프로젝트 폴더에서)이 38개 `native:project` 스킬(Unity 34 + 키트 4)을 보여 준다. 같은 명령을 예시 프로젝트에서 돌리면 `unity-cli`가 없다(새지 않음). `git status`에는 키트 스킬과 `.omp/skills/.gitignore`만 보인다. 9.1 `verify`의 `--check`도 그대로 OK |
| Claude Code, Codex, Mixdog | | `미확인` | 하네스 README 「외부 스킬」의 확인을 돌리고 줄을 하나씩 나눠 적는다. Mixdog는 `add_plugin`이 설치기가 쓴 매니페스트(`name`, `version`, `skills`)를 받는지도 본다 |
