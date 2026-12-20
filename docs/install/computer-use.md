# 컴퓨터·브라우저 사용 켜기 (선택, 마지막 수단)

「컴퓨터 사용(computer use)」은 AI가 **화면을 보고 마우스와 키보드를 직접 조작하는** 기능이다. 「브라우저 사용」은 AI가 웹 브라우저를
조종하는 기능이다. 이 키트는 이것을 **마지막 수단**으로만 쓴다. 먼저 MCP, 셸 명령, 엔진 명령줄 도구, 브라우저 도구를 쓴다. 화면 조작은
느리고, 사용 중에는 사람의 마우스와 키보드를 빼앗고, 잘못 누를 위험이 있기 때문이다.

언제 필요한가: 엔진이나 설치 프로그램이 명령으로는 못 하는 화면 클릭이 남았을 때(예: 런처 안의 설치 버튼)만. 이 단계는 모두 **건너뛸 수 있다**.
사람이 직접 누르면 된다. 키트의 어떤 단계도 컴퓨터 사용 없이 끝낼 수 있다.

먼저 [`windows-basics.md`](windows-basics.md)를 읽는다. 아래는 하네스마다 다르다. 아래 설치 링크와 켜는 순서는 2026-11 공식 문서에서
읽은 것이고, 이 키트가 직접 켜 본 것은 아니다 `미확인`.

| 하네스 | 어디서 켜나 | Windows에서 |
|---|---|---|
| Mixdog | Mixdog Desktop 앱 | 됨(앱 안에서만) |
| Claude Code | **Claude Desktop 앱**(CLI가 아님) | 됨. Pro, Max, Ultra 요금제만(Team, Enterprise는 안 됨) |
| Codex | **ChatGPT 데스크톱 앱**(Codex CLI가 아님) | 됨. 앞 화면에서 입력을 가져간다 |
| omp | 확인한 방법 없음 | `미확인` |

## 1. Mixdog

- 누가: **사람**(앱 안에서 클릭), AI(설정 동작)
- 사실: 컴퓨터 사용과 브라우저 사용 기능은 **Mixdog Desktop 앱에서만** 켜진다. 터미널(CLI)만으로 연 세션에서는 설정 동작이
  `SETUP_DESKTOP_UNCLAIMED` 로 실패한다(키트의 Mixdog 조사, 소스 읽기. 실행해 보지 않았다 `미확인`).
- 설치와 로그인: [`harness/mixdog/README.md`](../../harness/mixdog/README.md) 「처음부터」 1~2번(설치 파일과 로그인은 거기서 이미 끝난 상태다).
- 사람이 직접 켜기: Mixdog Desktop → Extensions → 「컴퓨터」 또는 「브라우저」 카드 → Install(설치). 정확한 화면 이름은 앱 판마다 다를 수 있다 `미확인`.
- AI가 켜기(Desktop 세션 안에서): `setup` 동작 `{action:"install_builtin", name:"computer"}`(브라우저는 `name:"browser"`) →
  `set_builtin_enabled` → 켜졌는지는 `status` 동작 `domain:"features"` 와 `domain:"desktop"` 로 본다. 설정 프롬프트 전체와 사람 클릭 지점은
  [`harness/mixdog/README.md`](../../harness/mixdog/README.md) 「설정 프롬프트」.
- 확인 방법: 위 `status` 두 줄에서 해당 기능이 켜져 있다고 나온다. 사람은 Extensions 화면에서 카드가 「설치됨」으로 보인다.
- 안 되면:
  - `SETUP_DESKTOP_UNCLAIMED` → CLI에서 하지 말고 Mixdog Desktop 앱을 열어 그 앱 안의 세션에서 다시 한다.
  - OS 권한 창이 뜨면(화면 녹화, 입력 제어) 사람이 허용한다. 창 이름은 `미확인`.

## 2. Claude Code(Claude Desktop 앱)

Claude Code **CLI**의 `computer-use` MCP는 macOS 전용이다. Windows에서는 **Claude Desktop 앱**의 컴퓨터 사용을 쓴다.
출처: https://code.claude.com/docs/en/computer-use , https://code.claude.com/docs/en/desktop.md 「Let Claude use your computer」.

- 누가: **사람**(요금제 가입, 로그인, 토글)
- 준비: Claude **Pro, Max, Ultra** 요금제가 필요하다. Team, Enterprise 요금제에서는 쓸 수 없다. 연구 미리보기 기능이다.
- 설치:
  1. https://claude.com/download 에서 Windows용을 받는다. 직접 링크(x64):
     https://claude.ai/api/desktop/win32/x64/setup/latest/redirect (ARM64 PC는 같은 문서의
     https://claude.ai/api/desktop/win32/arm64/setup/latest/redirect). 받은 설치 파일을 실행한다.
  2. Claude를 열고 **로그인**한다(Claude 계정, 브라우저 또는 앱 화면).
  3. Settings를 열어 「This computer」가 목록에 있으면 **This computer > System**, 없으면 **Capabilities**로 간다.
     「Computer use」 아래 **Enable computer use** 를 켠다. Windows에서는 토글을 켜는 즉시 설정이 끝난다(macOS만 권한 단계가 더 있다).
- 확인 방법: 위 토글이 켜져 있다. 그다음 Claude Desktop의 대화에서 「메모장을 열어 줘」라고 하면 Claude가 그 앱을 쓸 허락을 먼저 묻는다.
  허락하면 메모장이 열린다(앱별 허락 단계는 같은 문서 「App permissions」). 이 앱 허락 창의 정확한 글자는 `미확인`.
- 안 되면:
  - 토글이 안 보임 → 요금제가 Pro, Max, Ultra인지 보고, 앱을 최신으로 갱신하고(Help > Check for Updates…) 다시 연다.
  - 설치 파일 오류 → 같은 설치 파일을 「관리자 권한으로 실행」(같은 문서의 Windows 문제 해결, 「다른 설치가 진행 중」 오류).
  - Windows CLI(`claude`)에서 `computer-use` 가 목록에 없는 것은 정상이다. 데스크톱 앱에서 하거나 건너뛴다.

## 3. Codex(ChatGPT 데스크톱 앱)

Codex **CLI**만으로는 컴퓨터 사용을 켜는 방법을 확인하지 못했다 `미확인`. 공식 문서는 ChatGPT **데스크톱 앱**에서 켜라고 한다.
출처: https://learn.chatgpt.com/docs/computer-use.md ( `developers.openai.com/codex/app/computer-use.md` 는 여기로 옮겨 갔다),
https://learn.chatgpt.com/docs/windows/windows-app.md .

- 누가: **사람**(로그인, 설치 버튼, 승인)
- 설치:
  1. 받기: https://get.microsoft.com/installer/download/9PLM9XGG6VKS?cid=website_cta_psi (ChatGPT 데스크톱 앱 Windows판, 위 두 번째
     문서의 다운로드 링크). 명령으로는 `winget install --id 9PLM9XGG6VKS -s msstore`(같은 문서).
  2. 앱을 열고 ChatGPT 계정으로 **로그인**한다. Windows 앱이 Codex 에이전트를 PowerShell과 Windows 샌드박스로 돌린다.
  3. 앱에서 Work로 바꾸거나 Codex를 고른 뒤 **Settings > Computer use** 를 연다. **Control** 아래 **Any App** 줄이 「Install」이면 눌러 안내를
     따르고, 스위치가 꺼져 있으면 켠다. 「Any App」이 안 보이는 지역·요금제·조직 설정이 있다(문서).
- 확인 방법: Settings > Computer use 의 **Any App** 이 켜져 있다. 시험: 대화에 「@Computer 로 계산기를 열어 줘」라고 하면 앱 사용 허락 창이
  뜨고(문서 예시 화면이 계산기다), 허락하면 계산기가 열린다. 허락한 앱은 같은 설정의 **Always-allowed apps** 에 쌓인다.
- 안 되면:
  - Windows에서는 사용 중 **앞 화면에서 마우스와 키보드를 가져간다**(문서). 그동안 그 PC를 쓰지 않는다. 멈추려면 작업을 중지한다.
  - 앱이 안 보임 → 같은 대상 앱이 지금 활성 데스크톱에 보여야 한다.
  - 터미널 앱과 ChatGPT 앱 자체는 컴퓨터 사용으로 조종할 수 없다(문서). 관리자 승인 창, 보안·개인 정보 권한 창도 누르지 못한다: 사람이 직접 누른다.

## 4. omp

- omp에서 컴퓨터 사용을 켜는 방법을 확인하지 못했다 `미확인`. 쓰지 않고 사람이 직접 클릭한다. (같은 PC에 Claude Desktop이나 ChatGPT 앱을 따로
  설치해 쓰는 것은 omp와는 별개의 도구다.)

## 안전 규칙

- 컴퓨터 사용을 켜도 비밀번호, 결제, 약관 동의는 사람이 직접 한다(이 키트의 사람 클릭 표 [`zero-state-order.md`](zero-state-order.md)).
- 사용 중에는 마우스와 키보드를 건드리지 않는다. 멈추려면 AI 도구의 중지 버튼.
- 화면에 비밀 정보(비밀번호 관리자, 결제 창)가 떠 있으면 먼저 닫는다.
