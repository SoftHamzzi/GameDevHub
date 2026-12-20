# 소리 도구 설치: agent-audio(기본), ElevenLabs(선택)

> **언제 하나:** 이 페이지는 별도의 먼저 하는 설치가 아니라 **BOOTSTRAP 6단계**(소리를 켠 경우)에서 AI가 하는 일과, 그 안에서 사람이 멈추는 곳(Hugging Face 계정, 모델 약관, 로그인)을 설명한다. 연결은 7단계, 로그인 확인은 8단계. 전체 순서는 [`zero-state-order.md`](zero-state-order.md).

이 키트는 효과음을 **내 PC에서** 만든다. 도구 이름은 agent-audio이고, 글로 설명하면 짧은 WAV 소리 파일을 만들어 주는 프로그램이다
(AI 도구에 붙는 MCP 서버, 즉 AI가 부를 수 있는 도구 모음이다). 소리 파이프라인을 끄고 시작했다면(`--off audio`) 이 문서는 건너뛴다.
먼저 [`windows-basics.md`](windows-basics.md)와 [`base-tools.md`](base-tools.md)(Git, Python, uv)를 끝낸다.

만든 뒤의 흐름(소리 표, 후보, 후처리, 엔진에 넣기)은 [`core/audio/audio-pipeline.md`](../../core/audio/audio-pipeline.md)에 있다.
이 문서는 그 1절을 처음 하는 사람용으로 푼 것이다.

> agent-audio는 공개 저장소 https://github.com/AIEGOBOT/agent-audio (MIT, 초기 미리보기 v0.1)다. 이 문서의 내용은 그 `README.md`,
> `INSTALL_AGENT.md`, `docs/resource-requirements.md`를 2026-11에 읽은 것이다. 이 PC에서 처음부터 끝까지 돌려 본 것은 키트 작성자의 PC(Windows)
> 한 번이다.

## 0. 준비 확인

| 항목 | 값 | 근거 |
|---|---|---|
| 디스크 여유 | **25 GB 이상 권장**(모델 내려받기 약 7.36 GB, 설치 뒤 약 8.15 GB, 패키지·캐시 별도) | agent-audio 문서. 권장·관찰값이고 검증된 최소 사양은 아니다 |
| 메모리 | 32 GB급 권장. 소리 한 개를 만드는 동안 작업 메모리가 최대 약 11.6 GiB까지 올라갔다는 관찰 | 같은 문서. 최소는 `미확인` |
| 그래픽카드 | **필요 없다**. Windows에서는 CPU로 돈다(TFLite/LiteRT) | 같은 문서 |
| 인터넷 | 처음 내려받을 때 필요 | |
| 한 번에 | 소리 하나씩. 한 개에 몇 분이 걸릴 수 있다(도구 제한 시간 600초) | 같은 문서, 키트 설정 |

- 확인 방법(AI): `Get-PSDrive C | Select-Object Free` 가 25 GB(`26843545600`) 이상을 보인다. 다른 드라이브에 설치하려면 그 드라이브를 본다.
- 데이터 폴더(모델과 만든 소리가 쌓이는 곳)는 키트 기본 **`C:/Tools/agent-audio-data`** 이다(agent-audio 자체 기본은 `~/.agent-audio`, 키트 값과 같게 맞춘다:
  [`core/audio/audio-pipeline.md`](../../core/audio/audio-pipeline.md) 1절). 환경 변수 `AGENT_AUDIO_HOME` 을 설치 **전에** AI가 정한다:

  ```powershell
  [Environment]::SetEnvironmentVariable("AGENT_AUDIO_HOME", "C:/Tools/agent-audio-data", "User")
  ```

  새 터미널에서 다음 단계로 간다. 만든 소리는 그 폴더의 `output/` 에 쌓이고, 출력 폴더는 하드링크(같은 파일의 두 번째 이름)를 지원하는 파일 시스템이어야
  한다(NTFS면 된다, 같은 문서). 확인 방법: 새 터미널에서 `[Environment]::GetEnvironmentVariable("AGENT_AUDIO_HOME","User")` 가 그 경로를 출력한다.
- 안 되면: C 드라이브가 모자라면 다른 드라이브 경로(예 `D:/agent-audio-data`)로 정하고 BOOTSTRAP의 값 `AGENT_AUDIO_HOME` 도 같게 맞춘다.

## 1. agent-audio 받기

- 누가: AI
- 명령(위치는 짧은 영어 경로, 예 `C:/Tools/agent-audio`). Git이 있는 경우:

  ```powershell
  git clone https://github.com/AIEGOBOT/agent-audio.git C:/Tools/agent-audio
  ```

  Git이 싫으면 https://github.com/AIEGOBOT/agent-audio 에서 「Code → Download ZIP」을 받아 `C:/Tools/agent-audio` 에 푼다(사람 클릭).
  이 경로가 키트의 `{{AGENT_AUDIO_DIR}}` 값이다(`PLACEHOLDERS.md`).
- 확인 방법: `Test-Path C:/Tools/agent-audio/install/bootstrap.py` 가 `True`.
- 안 되면: `git` 을 인식 못 하면 새 터미널. 폴더가 이미 있다는 오류면 다른 위치를 쓴다(지우지 않는다).

## 2. 파이썬 패키지 설치와 진단

- 누가: AI
- 명령:

  ```powershell
  cd C:/Tools/agent-audio
  uv sync --frozen
  uv run --frozen python install/bootstrap.py --doctor
  ```

  `--doctor` 는 **진단만** 한다(인터넷 없이 된다, agent-audio 문서). 결과(디스크, 메모리, 필요한 약관)를 읽고 사람에게 보여 준다.
- 확인 방법: `uv sync` 가 오류 없이 끝나고 `.venv` 폴더가 생긴다(`Test-Path C:/Tools/agent-audio/.venv/Scripts/python.exe` → `True`).
  `--doctor` 가 문제 목록을 출력하고 종료한다.
- 안 되면:
  - `uv` 를 못 찾음 → `base-tools.md` 4절, 새 터미널.
  - Python 3.11 미만이라는 오류 → `base-tools.md` 3절.
  - `--doctor` 가 디스크·메모리 부족을 알림 → 사람에게 알리고 멈춘다. 다른 드라이브면 0절의 `AGENT_AUDIO_HOME`.
- **하지 않는 것:** `--register-only` 와 인자 없는 `bootstrap.py` 는 실행하지 않는다. 그 단계가 Codex, Claude Code, Cursor의 설정을 건드리고
  `audio-production` 스킬을 등록한다. 키트는 하네스 어댑터가 MCP 항목을 직접 쓰고 그 스킬은 쓰지 않는다
  (`core/audio/audio-pipeline.md` 1.2, 1.5절). 이미 등록돼 있으면 AI가 지우지 않고 사용자에게 알린다.

## 3. 모델 약관과 Hugging Face 로그인 (사람)

소리 모델(Stable Audio 3 Medium)은 Hugging Face(AI 모델을 올려 두는 사이트)에서 내려받는다. 모델은 **별도 약관**이 있어서 사람이 동의해야 한다.
AI는 약관에 대신 동의하지 않는다(agent-audio `INSTALL_AGENT.md`).

- 누가: **사람**
- 할 일:
  1. https://huggingface.co/join 에서 계정을 만든다(이미 있으면 로그인). 메일 확인도 한다.
  2. 모델 페이지에서 약관(Stability AI Community License)에 동의한다: https://huggingface.co/stabilityai/stable-audio-3-medium .
     설치 프로그램이 실제로 내려받는 저장소는 https://huggingface.co/stabilityai/stable-audio-3-optimized 이다(agent-audio
     `THIRD_PARTY_NOTICES.md`). 어느 쪽에서 약관 버튼이 나오는지는 확인하지 못했다 `미확인`: 로그인한 채로 두 페이지를 열어 약관 동의
     버튼이 있는 쪽을 누른다. T5Gemma 부분의 Gemma 약관도 `--doctor` 가 알려 주면 같은 방식으로 동의한다.
  3. 액세스 토큰(Hugging Face가 주는 로그인용 열쇠)이 필요하다고 설치가 멈추면, 사람이 **자기 터미널에서 직접** 로그인한다.
     `hf` 는 Hugging Face의 명령줄 도구(`huggingface_hub` 패키지에 들어 있는 `hf` 명령)다. 이 PC에는 아직 없으므로 **설치 없이 uv로 한 번 실행**한다
     (`base-tools.md` 4절에서 uv를 이미 설치했다):

     ```powershell
     uvx hf auth login
     ```

     처음 실행에는 `hf` 를 내려받느라 잠깐 걸린다. 방식 선택 화면이 나오면 「Log in with your browser」를 고른다. 화면에 주소
     `https://huggingface.co/oauth/device` 와 짧은 코드가 나온다. 브라우저에서 그 주소를 열고 코드를 입력해 승인하면 터미널에
     `Login successful` 이 나온다. 토큰은 사람의 PC에 저장되고 채팅에 나오지 않는다.
     출처: https://huggingface.co/docs/huggingface_hub/guides/cli (2026-11-10 읽음. 같은 문서에 `uvx hf ...` 와 `hf auth login` 이 있다).
     `hf` 를 계속 쓰고 싶으면 같은 문서의 독립 설치 줄 `powershell -ExecutionPolicy ByPass -c "irm https://hf.co/cli/install.ps1 | iex"` 도 있다.
     다만 이 설치 줄은 AI 도구용 스킬(`hf-cli`)도 `~/.agents/skills` 에 같이 깐다(문서). 키트는 스킬을 직접 관리하므로 **`uvx` 쪽을 권한다**.
     로그인 확인: `uvx hf auth whoami` 가 Hugging Face 사용자 이름을 한 줄 보여 준다(문서).
     토큰을 환경 변수로 줄 때의 이름은 `HF_TOKEN` 이다(같은 문서). 값을 파일이나 채팅에 쓰지 않는다. agent-audio 설치 프로그램이 이 로그인이나 변수를
     실제로 읽는지는 확인하지 못했다 `미확인`: `--runtime-only` 가 인증 오류를 내면 `INSTALL_AGENT.md` 안내를 따른다.
  토큰은 채팅에 붙여 넣지 않는다. 파일에도 쓰지 않는다.
- 확인 방법: 모델 페이지에서 약관 동의 후 「You have been granted access」 같은 안내가 보이거나 파일 목록이 열린다(문구는 `미확인`).
  또는 4절 `--runtime-only` 가 인증 오류 없이 내려받기를 시작한다.
- 안 되면: 4절에서 「401」, 「403」, 「gated」, 「accept the license」 같은 오류가 나면 약관을 아직 누르지 않았거나 토큰이 없다. 3절을 다시 한다.

## 4. 소리 런타임과 모델 설치

- 누가: AI(명령), 사람은 3절을 마친 상태여야 한다
- 명령:

  ```powershell
  cd C:/Tools/agent-audio
  uv run --frozen python install/bootstrap.py --runtime-only
  ```

  Stability가 공개한 런타임(고정된 커밋)과 모델(약 7.36 GB)을 내려받는다. 수십 분이 걸릴 수 있다(회선 속도에 따라 다르다 `미확인`).
- 확인 방법: 끝나면 오류 없이 종료한다. 한 번 더 `--doctor` 를 돌려 이상 없음이 보인다.
- 안 되면:
  - 인증·약관 오류 → 3절.
  - 디스크 부족 → 0절. 중간에 멈춘 내려받기는 같은 명령을 다시 실행한다.
  - 기존 설치와 충돌 보고 → 지우지 않는다. 사람에게 보고하고 지시를 받는다.

## 5. AI 도구에 연결

AI 도구가 이 서버를 부를 수 있게 하는 설정은 키트의 하네스 어댑터가 쓴다(BOOTSTRAP 4단계). 값(저장소 `.venv` 의 python, `-I -m agent_audio.mcp_server`,
`AGENT_AUDIO_HOME`, 제한 시간 600000)은 [`core/audio/audio-pipeline.md`](../../core/audio/audio-pipeline.md) 1.3절에 있고, 설정 파일의 위치와 연결 방법은
하네스별 「MCP」 절이다:

| 하네스 | 연결 안내 |
|---|---|
| omp | [`harness/omp/README.md`](../../harness/omp/README.md) 「MCP」 |
| Mixdog | [`harness/mixdog/README.md`](../../harness/mixdog/README.md) 「MCP」 |
| Claude Code | [`harness/claude-code/README.md`](../../harness/claude-code/README.md) 「MCP」 |
| Codex CLI | [`harness/codex/README.md`](../../harness/codex/README.md) 「MCP」 |

- 사람이 할 일: 연결을 새로 읽으라는 안내(하네스 README 「MCP 다시 붙이기」)를 따른다. 도구가 처음 불릴 때 권한을 묻는 도구가 있으면 허용을 누른다.
- 확인 방법: AI에게 「`audio_status` 를 불러 줘」라고 한다. `runtime_ready: true` 와 `selected_backend: "tflite"` 가 보인다.
  이것은 파일과 모델 머리만 본 것이다. **실제 생성은 1초짜리를 만들어 봐야 안다**: AI에게 「1초짜리 짧은 클릭 소리를 만들어 줘」라고 하고,
  `AGENT_AUDIO_HOME/output/` 에 WAV 파일이 생긴 것을 본다(`seconds` 는 0보다 크고 380 이하, 파일이 이미 있으면 덮어쓰지 않는다).
- 안 되면: 도구가 목록에 없음 → 연결을 다시 읽기. `runtime_ready: false` → `--doctor` 다시. 도구 이름 앞에 하네스가 접두사를 붙일 수 있다
  (`mcp__agent_audio_...`). 10분 안에 안 끝나면 제한 시간 초과다: 소리를 더 짧게 만들거나 한 번에 하나만 만든다.

## 6. 만든 소리를 쓰기 전에: 라이선스

모델의 약관은 **게임을 팔거나 공개할 때** 의무를 남긴다. 요약(출처 Stability AI Community License, 2024-07-05판):
상업적으로 쓰려면 https://stability.ai/community-license 에서 등록해야 하고, 연매출 100만 달러 이상이면 별도 계약이 필요하다. 배포 때는
「Powered by Stability AI」 표기와 `Notice` 파일 문구가 필요할 수 있다. 정확한 문구, 소리 파일에도 이 의무가 걸리는지(`미확인`), 해야 할 일은
[`core/audio/audio-pipeline.md`](../../core/audio/audio-pipeline.md) 9절에 있다. **출시 전에 사람이 읽는다.** 이 문서는 법률 자문이 아니다.

- 확인 방법: 9절의 체크 항목을 사람이 읽고 결정을 프로젝트 문서에 남긴다.
- 안 되면: 판단이 어려우면 소리를 직접 만들었거나 다른 이용권이 있는 소리로 바꾼다.

## ElevenLabs (선택, 기본 꺼짐)

ElevenLabs는 유료 클라우드 효과음 서비스다. 쓰고 싶을 때만 두 번째 MCP로 붙인다. 로컬 agent-audio를 대신하지 않는다
([`core/audio/audio-pipeline.md`](../../core/audio/audio-pipeline.md) 10절).

사실(2026-11-10 읽음):
- 현재 효과음 모델은 `eleven_text_to_sound_v3`다. v2는 2027-03-01에 제거된다. 길이 0.1~30초, 초당 40 크레딧(크레딧은 요금제의 사용량 단위),
  한 효과음에 WAV 48 kHz 지원 — https://elevenlabs.io/docs/overview/capabilities/sound-effects
- **무료 요금제는 상업 이용권이 없다.** 게임에 넣으려면 유료 요금제여야 한다 —
  https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform
- 연결 방법 두 가지:
  - **원격(권장)**: `https://api.elevenlabs.io/v1/mcp`. 로그인이 **OAuth**(브라우저에서 「허용」을 누르는 방식)다 —
    https://elevenlabs.io/docs/eleven-api/resources/mcp-server
  - 로컬 서버 `elevenlabs-mcp`(https://github.com/elevenlabs/elevenlabs-mcp). 저장소가 폐기 예정(deprecated)이라고 밝힌다. API 키를 환경 변수
    `ELEVENLABS_API_KEY` 로 읽는다.

- 누가: **사람**(계정, 요금제, OAuth 「허용」, 키 발급), AI(설정 안내)
- 할 일:
  1. 사람: https://elevenlabs.io 에서 계정을 만들고 유료 요금제를 정한다(상업 이용을 할 때).
  2. 원격 방식: 하네스 README 「MCP」 의 ElevenLabs 줄을 따른다. 연결하면 브라우저가 열리고 사람이 「허용」을 누른다.
  3. 키 방식(로컬 서버): 사람이 키를 만들고 **자기 터미널에서 직접** 환경 변수로 등록한다. 값은 채팅에 붙여 넣지 않는다:

     ```powershell
     [Environment]::SetEnvironmentVariable("ELEVENLABS_API_KEY", "<여기에 자기 키>", "User")
     ```

- 확인 방법: AI 도구의 MCP 목록에 ElevenLabs가 연결됨으로 보이고, 도구 목록이 나온다. 이 키트는 ElevenLabs 연결을 시험해 보지 않았다 `미확인`.
- 안 되면: OAuth 창이 안 뜨면 브라우저를 바꾸거나 키 방식으로 한다. 결과 파일 링크가 약 2시간 뒤 만료되니 바로 내려받는다
  (`core/audio/audio-pipeline.md` 10절). MP3로 받으면 WAV로 바꿔야 하고 ffmpeg가 필요하다(`base-tools.md` 6절).

## 출처와 확인 상태

| 사실 | 출처 | 상태 |
|---|---|---|
| 설치 순서(`uv sync --frozen`, `--doctor`, `--runtime-only`), `--register-only` 금지 이유 | agent-audio `README.md`, `INSTALL_AGENT.md` | 문서 확인 + 키트 작성자 PC에서 실행 |
| 디스크 25 GB 권장, 모델 약 7.36 GB, 메모리 약 11.6 GiB 관찰, GPU 불필요 | agent-audio `docs/resource-requirements.md` | 문서 확인(권장값, 최소 아님) |
| 모델 라이선스 요약 | https://huggingface.co/stabilityai/stable-audio-3-medium/blob/main/LICENSE.md | 문서 확인 |
| ElevenLabs 모델·요금·OAuth·로컬 서버 폐기 예정 | 위 ElevenLabs 링크 | 문서 확인. 연결은 시험하지 않음 |
| 어느 HF 저장소에서 약관을 누르는지, agent-audio 설치가 `hf` 로그인을 읽는지, 내려받는 시간 | | `미확인` |
