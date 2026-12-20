# 소리 파이프라인 (agent-audio)

효과음과 짧은 반복음을 **로컬에서** 만들어 게임에 넣는 흐름이다. 엔진과 무관한 부분(설치, 생성, 후처리, 사용자 청취)은
이 문서, 엔진에 넣는 부분은 `engines/<engine>/audio.md` 가 맡는다.


저장소(https://github.com/AIEGOBOT/agent-audio)의 `README.md`, `INSTALL_AGENT.md`, `skills/audio-production/SKILL.md`.
이 문서의 `INSTALL_AGENT.md:N` 같은 인용은 그 저장소 안 경로다.

## 0. 한눈에

```
[1] 소리 표 (Lead, 설계에서)        Id | English prompt | 초 | 대상 에셋
      ↓
[2] 생성 (Lead, agent-audio MCP)    한 소리에 후보 2개 이상 → {{SOURCE_AUDIO_DIR}}/<M>/raw/<ver>/<Id>_<n>.wav
      ↓
[3] 후처리 (Lead, 스크립트)          tools/audio/process_audio.py → {{SOURCE_AUDIO_DIR}}/<M>/ (한 폴더)
      ↓
[4] 사용자가 한 폴더에서 듣고 고름    고른 번호를 Lead에게 → --pick 으로 다시 돌림
      ↓
[5] 엔진에 넣기 (엔진 작업자)        engines/<engine>/audio.md 의 import_audio
      ↓
[6] 확인                             자동: 에셋이 이벤트에 연결됐는지 / 사람: 소리가 맞는지 (사람 확인 필요)
      ↓
[7] 출시 전 라이선스·표기 점검        9절: Notice 파일, "Powered by Stability AI", 상업 사용 등록 (사람 확인 필요)
```

| 단계 | 누가 | 왜 그 사람인가 |
|---|---|---|
| 1, 2, 3 | Lead | MCP 서버는 Lead 세션에 붙는다. 작업 에이전트에게 생성을 맡기면 후보 고르기가 사용자 모르게 끝난다 |
| 4 | 사용자 | 소리 품질과 어울림은 사람 판단이다(프로젝트 작업 기록). AI는 소리를 듣지 못한다 |
| 5 | `{{AGENT_PREFIX}}-worker` 또는 Lead(엔진 문서가 정함) | 엔진 에셋 생성은 엔진 규칙을 따른다 |

소리를 출시물에 넣을 때는 모델 약관 점검이 한 번 더 있다: 9절. 처음부터 설치하는 사람용 순서는
[`docs/install/audio.md`](../../docs/install/audio.md)(약관 클릭, 디스크·메모리, 문제 해결 포함)에 있다.

## 1. agent-audio 설치 (한 번, 기계마다)

agent-audio(`https://github.com/AIEGOBOT/agent-audio`)는 Stable Audio 3 Medium으로 텍스트에서 WAV를 만드는 로컬 MCP
서버다. 키트에 넣지 않는다(외부 저장소, 링크만).

### 1.1 요구 사항 (agent-audio `README.md` 기준)

| 항목 | 값 |
|---|---|
| 도구 | Git, Python 3.11 이상, `uv` (MCP 앱). 소리 런타임은 별도 가상 환경에 Python 3.12 |
| 디스크 | 25 GB 이상 여유 권장. 모델 내려받기 약 7.36 GB, 패키지와 캐시 별도 |
| 메모리 | Windows CPU 경로: 32 GB급 RAM 권장. 전용 GPU 불필요 |
| 성격 | 위 수치는 저장소의 권장·관찰값이지 검증된 최소 사양이 아니다 |

### 1.2 설치 명령

설치는 사용자 기계에서 Lead가 하되, **약관 수락과 로그인은 사용자가 직접** 한다(agent-audio `INSTALL_AGENT.md:7,78`:
Stability AI, Gemma, Hugging Face 약관을 대신 수락하지 않는다).

```bash
# 위치는 기계마다 다르다 → {{AGENT_AUDIO_DIR}}
git clone https://github.com/AIEGOBOT/agent-audio.git "{{AGENT_AUDIO_DIR}}"
cd "{{AGENT_AUDIO_DIR}}"

# 데이터 위치(모델·결과)를 설치 전에 값과 같게 정한다. 값 기본 C:/Tools/agent-audio-data (agent-audio 자체 기본은 ~/.agent-audio)
#   PowerShell(그다음 새 터미널): [Environment]::SetEnvironmentVariable("AGENT_AUDIO_HOME", "{{AGENT_AUDIO_HOME}}", "User")

uv sync --frozen
uv run --frozen python install/bootstrap.py --doctor        # 진단만. 결과를 읽고 사용자에게 보여 준다
uv run --frozen python install/bootstrap.py --runtime-only  # 런타임과 모델 설치
```

- **`--register-only` 와 인자 없는 `bootstrap.py` 는 쓰지 않는다.** 그 단계는 Codex/Claude Code/Cursor 설정에 MCP 서버와
  `audio-production` 스킬을 등록한다. 이 키트는 하네스 어댑터가 프로젝트 MCP 설정에 직접 넣고(§1.3), 스킬은 등록하지
  않는다(§1.5).
- 약관이나 Hugging Face 로그인이 필요하다고 멈추면, Lead는 사용자에게 무엇을 해야 하는지 알리고 기다린다. 토큰을
  채팅에 붙여 넣게 하지 않는다.

실패할 때:

| 증상 | 할 일 |
|---|---|
| `uv` 를 못 찾음 | 사용자 범위 설치(관리자 권한이 필요하면 사용자 승인). 새 터미널에서 다시 |
| `--doctor` 가 디스크·메모리 부족을 보고 | 사용자에게 알리고 멈춤. 다른 드라이브면 `AGENT_AUDIO_HOME` 을 그쪽으로 |
| 모델 내려받기에서 인증·약관 오류 | 사용자가 약관 수락·로그인 후 `--runtime-only` 를 다시 |
| 기존 설치와 충돌 보고 | 지우지 않는다. 사용자에게 보고하고 지시를 받는다(`INSTALL_AGENT.md:110`) |

### 1.3 AI 도구에 MCP 서버 등록

부트스트랩 4단계의 하네스 어댑터가 프로젝트 MCP 설정을 쓴다(어디에 쓰는지는 하네스 README 「MCP」). agent-audio 항목의
값은 다음과 같다(JSON 형식 예. 소리 파이프라인을 끄면 `{{AGENT_AUDIO_ENABLED}}` 가 `false`). 받는 키는 하네스마다 다르다(예:
`cwd`, `enabled`, `timeout`이 없는 형식도 있다). 그 하네스에 실제로 쓰이는 항목은 하네스 README 「MCP」에 있다:

```json
"agent-audio": {
	"type": "stdio",
	"command": "{{AGENT_AUDIO_PYTHON}}",
	"args": ["-I", "-m", "agent_audio.mcp_server"],
	"cwd": "{{AGENT_AUDIO_DIR}}",
	"env": { "AGENT_AUDIO_HOME": "{{AGENT_AUDIO_HOME}}" },
	"timeout": 600000,
	"enabled": {{AGENT_AUDIO_ENABLED}}
}
```

| 값 | 뜻 | 예 |
|---|---|---|
| `{{AGENT_AUDIO_PYTHON}}` | 저장소의 `.venv` Python(`INSTALL_AGENT.md:107`). 런타임 Python 3.12(`runtime_python`)가 아니다 | Windows `{{AGENT_AUDIO_DIR}}\.venv\Scripts\python.exe` |
| `-I` | 격리 모드. 현재 폴더의 다른 모듈을 끌어오지 않는다. 빠지면 agent-audio가 충돌로 본다(`INSTALL_AGENT.md:110`) | |
| `timeout: 600000` | 10분. CPU 생성은 오래 걸린다(추론 상한 540초, README) | |

이 항목을 **빼지 않는다**(교훈 L16): 예시 프로젝트에서 다른 하네스로 옮길 때 이 서버를 "안 쓰는 것"으로 짐작해 빼서 소리 생성이
끊겼다(`tern/불편사항.md:78`). 엔진 MCP가 없어도 이 항목은 그대로 둔다.

### 1.4 확인

MCP를 다시 붙인 뒤(하네스 README 「MCP 다시 붙이기」) Lead가 `audio_status` 도구를 부른다(도구 이름 앞에 하네스가
`mcp__agent_audio_` 같은 접두사를 붙일 수 있다).

기대 출력(키트 작성 기계의 실제 출력, 경로는 줄임):

```json
{
  "selected_backend": "tflite",
  "runtime_ready": true,
  "model": "stable-audio-3-medium",
  "capabilities": { "negative_prompt": false },
  "readiness": { "scope": "files_and_headers", "upstream_checkout": "verified",
                 "model_checksums": "not_checked", "runtime_dependencies": "not_checked", "generation": "not_checked" }
}
```

- `runtime_ready: true` 는 파일과 모델 머리만 본 것이다. **생성이 되는지는 짧은 소리 하나를 실제로 만들어야 안다**
  (README). 부트스트랩 9단계에서 1초짜리 하나를 만들어 파일이 생기는지 본다.
- `runtime_ready: false` 또는 도구가 목록에 없음: `--doctor` 를 다시 돌리고, `mcp.json` 의 경로 세 개를 확인한다.

### 1.5 agent-audio의 `audio-production` 스킬은 등록하지 않는다

이유: 그 스킬은 "후보 고르기를 사용자에게 묻지 말고 끝까지 하라"(`SKILL.md:30-33`)고 지시하고, 소리 작업이 언급되지 않은
게임 작업에서도 스스로 켜진다(`SKILL.md:3`). 이 키트의 흐름은 **Lead가 만들고 사용자가 듣고 고른다**이고, 디자인은
사용자가 정한다는 규칙(`core/rules/shared.md`)과도 맞지 않는다. 스킬의 프롬프트 요령 중 맞는 것은 §3에 옮겨 적었다.

**규칙: 이 스킬은 어떤 AI 도구에도 등록하지 않는다.** agent-audio의 `bootstrap.py` 를 인자 없이 돌리거나
`--register-only` 를 쓰면 지원 AI 도구(`INSTALL_AGENT.md` 6절 표)의 사용자 스킬 폴더에 `audio-production/` 이 복사된다.
그래서 설치는 `--doctor` 와 `--runtime-only` 만 쓴다. 이미 등록돼 있는 것을 발견하면(예: 사용자가 예전에 인자 없이 돌림) 지우지
않고 사용자에게 알린다(`INSTALL_AGENT.md` 규칙 8: 충돌 보존). 사용자가 직접 그 폴더를 치우거나 그대로 둘지 정한다.
그대로 두면 Lead는 그 스킬의 "묻지 말라"를 따르지 않는다고 사용자에게 한 번 말해 둔다.

## 2. 소리 표 (생성 전에)

Lead가 설계(`DOCS/design/`)와 계획에서 소리 목록을 뽑아 계획 문서에 표로 적는다. 표 없이 생성하지 않는다(무엇을 몇 개
만들었는지, 어느 에셋으로 갔는지 추적이 안 된다).

| Id | 프롬프트 (영문) | 초 | 대상 에셋 |
|---|---|---|---|
| `CoinDrop` | light playful jingle of a few coins dropping into a tin, short, isolated one-shot, no music, no voice | 1 | (엔진 문서의 이름 규칙) |
| `FanHumLoop` | soft steady electric fan hum, even level, no music, no voice | 4 | |

- `Id`: PascalCase ASCII. **반복음은 `Loop` 로 끝난다**(후처리와 엔진 가져오기가 이 접미사로 반복 처리를 한다).
  여러 변주를 모두 쓸 소리는 이름으로 표시한다(기본 정규식 `^Impact|_Impact$`, 바꾸려면 `--variants`).
- 소리 스타일은 설계 문서에 있는 사용자 결정에서 가져온다(`{{AUDIO_STYLE}}`). 없으면 사용자에게 먼저 묻는다(디자인
  결정이다).
- 볼륨과 감쇠 거리는 표에 넣지 않는다. 데이터 에셋의 값이고 사용자가 플레이하며 맞춘다(엔진 문서).

## 3. 생성 (Lead)

### 3.1 프롬프트 규칙

| 규칙 | 이유 / 출처 |
|---|---|
| 모든 프롬프트 끝에 `no music, no voice` (반복음은 상황에 맞게) | 모델이 음악·말소리를 섞는다. agent-audio 스킬도 같은 권고(`SKILL.md:46`) |
| `negative_prompt` 는 비운다. 빼고 싶은 것은 본문에 쓴다 | 현재 서버가 비어 있지 않은 `negative_prompt` 를 거부한다(`capabilities.negative_prompt: false`, README:213) |
| 물리적 성격으로 묘사: 재질, 크기, 거리, 공간, 시작(transient)과 끝(decay) | "epic" 같은 막연한 말 대신(`SKILL.md:44-46`) |
| 스타일과 어긋나는 말을 넣지 않는다. 예시 프로젝트에서(가볍고 카툰풍)는 `cinematic`, `epic`, `realistic`, `deep impact` 금지 | 그 말이 들어가면 무겁고 영화적인 소리가 나온다(프로젝트 작업 기록) |
| 효과음 길이는 짧게. `seconds` 는 0 초과 380 이하 | README:209. 짧을수록 빨리 나오고 후처리 자르기가 쉽다 |
| 프롬프트에 다른 게임·작품 이름을 쓰지 않는다 | 아트와 같은 원칙(`core/art/art-direction-guide.md` §3) |
| "seamless loop" 라고 써도 실제로 이어지는지는 보장되지 않는다 | `SKILL.md:51-52`. 그래서 후처리에서 교차 페이드를 한다(§4) |

### 3.2 호출

한 소리에 **후보 2개 이상**을 만든다(같은 프롬프트로 여러 번 부르면 다른 결과가 나온다). 사용자가 고를 수 있어야 하고,
후처리의 자동 고르기도 후보가 있어야 의미가 있다.

```json
{ "prompt": "light playful jingle of a few coins dropping into a tin, short, isolated one-shot, no music, no voice",
  "seconds": 1,
  "output_path": "{{SOURCE_AUDIO_DIR}}/<M>/raw/v1/CoinDrop_1.wav" }
```

- 원본은 `{{SOURCE_AUDIO_DIR}}/<M>/raw/<ver>/<Id>_<n>.wav`. `<M>` 은 계획 단계 이름, `<ver>` 은 프롬프트를 바꿔 다시 만들
  때마다 올린다(`v1`, `v2`). 이전 판을 지우지 않는다(사용자가 예전 것이 낫다고 할 수 있다).
- `{{SOURCE_AUDIO_DIR}}` 는 엔진 프로젝트의 에셋 폴더 **밖**이다. 안에 두면 엔진이 원본을 자동으로 가져온다.
- 서버는 이미 있는 파일을 덮어쓰지 않는다. `output_path` 가 있으면 다른 번호를 쓴다.
- 서버 출력 폴더는 하드링크가 되는 파일 시스템이어야 한다(README:115). `output_path` 로 오류가 나면 `output_path` 를 빼고
  부른 뒤, 돌려준 경로의 파일을 raw 폴더로 복사한다. [INFERENCE: 다른 드라이브로의 `output_path` 가 이 제약에 걸릴 수
  있다. 키트 작성 중 시험하지 않음]

### 3.3 생성이 잘못됐을 때

| 증상 | 할 일 |
|---|---|
| 결과가 명백히 못 쓸 것(음악·말소리 섞임, 무음) | 같은 프롬프트로 **1번만** 다시 만든다. 그래도 안 되면 그 항목을 계획 확인표에 `미확인` 으로 적고 사용자에게 알린다(프로젝트 작업 기록). 프롬프트를 계속 바꿔 가며 반복하지 않는다 |
| 같은 오류가 두 번(시간 초과, 런타임 오류) | 막힘으로 보고(작업 규칙: 같은 실패 두 번 = 막힘). `audio_status` 결과를 함께 |
| `negative_prompt` 거부 오류 | 그 값을 비우고 내용을 본문으로 옮긴다 |

소리를 들었다고 쓰지 않는다. AI는 파일 길이·최고치 같은 수치만 볼 수 있다. 소리가 맞는지는 §5의 사용자 몫이다.

## 4. 후처리: `tools/audio/process_audio.py`

부트스트랩 6단계가 이 스크립트를 프로젝트 `{{TOOLS_DIR}}/audio/` 로 복사한다. **필요 패키지 둘: `numpy`(배열 계산),
`pyloudnorm`(음량 측정)**. 프로젝트 도구를 돌리는 Python 3.11+ 에 설치한다: `python -m pip install numpy pyloudnorm`.
agent-audio의 `.venv` 에는 넣지 않는다(그 환경은 서버용이다). 빠지면 스크립트가 `ERROR: missing Python package (...)` 와
설치 명령을 한 번 보여 주고 끝난다.

```bash
python "{{TOOLS_DIR}}/audio/process_audio.py" --raw "{{SOURCE_AUDIO_DIR}}/<M>/raw/v1" --out "{{SOURCE_AUDIO_DIR}}/<M>"
```

| 처리 | 무엇 | 이유 |
|---|---|---|
| 모노 16비트 | 채널 평균, 16-bit PCM으로 저장 | 3D 효과음은 엔진이 위치를 정하므로 모노면 된다. 입력은 정수 PCM 8·16·24·32비트를 읽는다. 부동소수점(float)·압축 WAV는 `ERROR: ... is not a readable integer-PCM WAV` 로 거절한다(16비트 PCM WAV로 다시 내보낸다) |
| DC 제거 | 평균값 빼기 | 시작·끝에서 딸깍 소리 방지 |
| 반복음(`Id` 가 `Loop` 로 끝남) | 끝 `--xfade`(기본 0.5초)를 앞에 등전력 교차 페이드 | 생성 결과는 이어지지 않는다. 이어 붙일 때 딸깍 소리가 없게 |
| 한 번 소리 | 최고치 대비 -35 dB에서 자르기(앞 5 ms, 뒤 30 ms 여유), 30 ms 페이드아웃 | 앞 무음이 있으면 이벤트보다 소리가 늦다 |
| 음량 | ITU BS.1770(pyloudnorm). 한 번 소리는 가장 큰 0.5초를 `--lufs-oneshot`(기본 -16), 반복음은 전체를 `--lufs-loop`(기본 -22), 그다음 `--offset-db` | 소리마다 크기가 제각각이면 볼륨 데이터를 맞추기 어렵다. 반복음은 계속 들리므로 더 작게 |
| 최고치 제한과 부드러운 클리핑 | 이득은 자르기 전 최고치가 `--preclip-max`(기본 1.5) 이하가 되게 제한, 0.8 위는 tanh로 부드럽게 | 날카로운 소리를 크게 두면서 깨지지 않게 |
| 자동 고르기 | 한 번 소리: 가장 빨리 시작하는 후보(최고치 10% 넘는 첫 샘플). 반복음: 0.5초 블록 음량의 표준편차가 가장 작은 후보 | 빠른 시작 = 이벤트와 맞음, 고른 음량 = 반복할 때 출렁임 없음 |

선택 인자:

| 인자 | 뜻 |
|---|---|
| `--pick Id=N` | 자동 고르기 대신 N번 후보(사용자가 고른 번호) |
| `--candidates Id` + `--candidates-dir` | 그 소리의 모든 후보를 처리해 후보 폴더(기본 `<out>/candidates`)에 둔다. 사용자가 귀로 고를 소리 |
| `--variants REGEX` | 이름이 맞는 소리는 후보 전부를 `<Id>_<n>.wav` 로 남긴다(무작위 재생용). 기본 `^Impact|_Impact$` |
| `--all-variants` | 모든 소리를 변주로 |
| `--fixed Id=path.wav` | 사용자가 이미 고른 파일. 다시 정규화만 |
| `--match GLOB` | raw 폴더 안 대상 파일(기본 `*_*.wav`) |

키트 검증 실행(가짜 입력: 사인파와 잡음으로 만든 WAV 9개, 임시 폴더):

```text
$ python process_audio.py --raw audio/raw --out audio/out_doc --variants "^Impact" --candidates Coin --candidates-dir audio/cand_doc
Coin_1.wav: 0.37s gain +5.7 dB peak 0.93
Coin_2.wav: 0.37s gain +5.7 dB peak 0.93
Coin_3.wav: 0.37s gain +5.7 dB peak 0.93
Fan: take 1 of [1, 2]; Fan.wav: 1.00s gain +0.9 dB peak 0.44
HumLoop: take 2 of [1, 2]; HumLoop.wav: 2.50s gain -3.9 dB peak 0.18
Impact_1.wav: 0.24s gain +3.5 dB peak 0.99
Impact_2.wav: 0.24s gain +3.6 dB peak 1.00
(종료 코드 0. out_doc: Fan.wav HumLoop.wav Impact_1.wav Impact_2.wav, cand_doc: Coin_1..3.wav.
 pyloudnorm으로 다시 잰 HumLoop.wav 통합 음량 -22.0 LUFS)

$ python process_audio.py --raw audio/raw --out audio/out_bad --pick Coin=9
ERROR: --pick Coin=9 but takes are [1, 2, 3]
(종료 코드 1)
```

다른 오류: `ERROR: raw folder not found: <dir>`, `ERROR: no takes matching *_*.wav in <dir>`, `ERROR: --pick expects Id=value, got '...'`
(모두 종료 코드 1). 무음 후보는 `SKIPPED, silent take`, 반복음이 교차 페이드보다 짧으면 그 후보를 건너뛴다.

**같은 규칙을 한 스크립트로만 쓴다.** 예시 프로젝트에서 두 번째 단계 스크립트가 첫 스크립트의 `process()` 를 가져다 써서 규칙이
갈라지지 않게 했다(`process_m7e_audio.py`). 키트는 처음부터 하나로 합쳤다. 단계마다 복사본을 만들지 않는다.

## 5. 사용자가 듣고 고른다

1. Lead가 사용자에게 **한 폴더** 경로를 준다: `{{SOURCE_AUDIO_DIR}}/<M>/` (후보를 귀로 고를 소리는 `candidates/`).
   여러 폴더에 흩어 두면 사용자가 비교하기 어렵다.
2. 함께 주는 것: 소리 표(Id, 어디서 나는 소리인지), 자동으로 고른 번호, 고를 소리 목록.
3. 질문은 번호 목록으로: "1. CoinDrop: 1/2/3 중 어느 것? 2. FanHumLoop: 그대로 / 다시 만들기(무엇이 다른지 한 줄)".
4. 답을 받으면 `--pick Id=N` 으로 다시 돌리거나, 다시 만들 소리는 `<ver>` 을 올려 §3부터.
5. 계획 확인표 행(열은 `항목 | 확인 종류 | 결과 | 증거`, `templates/project/DOCS/plan/_template.md` §7):
   `| <ID>-NN 소리 CoinDrop: 사용자가 후보를 듣고 골랐다 | 사람 | 사람 확인 필요 | |` 로 두고, 답을 받으면 결과를
   `통과`, 증거를 `사용자 YYYY-MM-DD 「2번」, {{SOURCE_AUDIO_DIR}}/<M>/CoinDrop.wav` 로 바꾼다.

## 6. 엔진에 넣기

엔진마다 다르다. 공통 계약:

- 입력은 §4의 출력 폴더(사용자가 고른 것만). raw 폴더를 직접 가져오지 않는다.
- `Loop` 로 끝나는 Id는 반복 재생, `<Id>_<n>` 변주는 무작위·반복 방지 재생 묶음.
- 이미 있는 에셋은 덮어쓰지 않는다(덮어쓰기는 명시적 인자).
- **볼륨은 코드에 넣지 않고 데이터 에셋에 둔다.** 처음 값은 측정치로 정할 수 있지만 맞추는 것은 사용자다(데이터 주도
  규칙, `core/rules/shared.md`).

| 엔진 | 문서 | 도구 |
|---|---|---|
| Unreal | `engines/unreal/audio.md` | `engines/unreal/tools/import_audio.py` (SoundWave, 환경 변수 `AUDIO_SOURCE`/`AUDIO_DEST`) |
| Unity | `engines/unity/audio.md` | `engines/unity/tools/import_audio.py` + `AudioImportPostprocessor.cs`, 변주는 Audio Random Container(미확인, https://docs.unity.com/en-us/engine/6000.0/manual/audio/random-container) |
| Godot | `engines/godot/audio.md` | `engines/godot/tools/import_audio.py` (WAV `smpl` 반복 정보, `AudioStreamRandomizer` `.tres`; 미확인, https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_audio_samples.html , https://docs.godotengine.org/en/stable/classes/class_audiostreamrandomizer.html) |

## 7. 확인과 시험

| 무엇 | 방식 | 결과 칸 |
|---|---|---|
| 소리 에셋이 있고 이벤트(데이터 항목)에 연결됐는가 | 자동(엔진 시험, 표시 단계의 보통 경로) | 통과/실패 |
| 소리가 맞는가, 크기, 겹침, 반복 이음새 | 사람 | 사람 확인 필요 |
| 재생 순서, 무작위 결과 | 단언하지 않는다(엔진 내부) | |

소리는 연출이다: 서버(전용 서버)에서 재생하지 않고 게임 상태를 바꾸지 않는다(엔진 규칙 파일).

## 8. 규칙 요약

| 규칙 | 이유 | 출처 |
|---|---|---|
| Lead가 생성, 사용자가 듣고 고름 | AI는 소리를 못 듣는다. 어울림은 사람 판단 | 프로젝트 작업 기록 |
| agent-audio MCP 항목을 이전·정리할 때 빼지 않는다 | 짐작으로 뺐다가 소리 생성이 끊김 | L16, `tern/불편사항.md:78` |
| `audio-production` 스킬 미등록 | 묻지 않고 끝까지 하라는 스킬 정책이 사용자 고르기와 충돌 | `SKILL.md:30-33`, 사용자 결정(2026-11-08) |
| `negative_prompt` 비움, `no music, no voice` 를 본문에 | 서버가 거부, 모델이 음악·말을 섞음 | README:213, `SKILL.md:46` |
| 못 쓸 결과는 1번만 다시 | 무한 반복 방지, 품질 판단은 사람 | 프로젝트 작업 기록 |
| 원본은 엔진 에셋 폴더 밖 | 자동 가져오기 방지 | 프로젝트 작업 기록 |
| 후처리 규칙은 스크립트 하나 | 단계마다 규칙이 갈라짐 방지 | `process_m7e_audio.py` |
| 볼륨은 데이터, 사용자가 맞춤 | 데이터 주도, 수치는 사용자 | 프로젝트 작업 기록, `core/rules/shared.md` |
| 출시물에 소리가 들어가면 라이선스·표기를 점검 | Stability Community License는 상업 사용 등록, 연 매출 100만 달러 상한, 표기 의무가 있다 | 9절, 모델 `LICENSE.md` |
| ElevenLabs는 선택 길, 기본 꺼짐. 무료 요금제 결과물은 상업 사용 불가 | 약관이 요금제마다 다르다 | 10절 |

## 9. 라이선스와 표기 (출시 전 한 번, 소리가 바뀔 때마다 다시)

agent-audio 코드는 MIT지만 **모델은 별도 약관**이다(agent-audio `THIRD_PARTY_NOTICES.md`). Stable Audio 3 Medium은
Stability AI Community License(2024-07-05판 본문을 Hugging Face의 모델 `LICENSE.md`에서 읽음), T5Gemma 부분은 Gemma 약관이다.
이 절은 법률 자문이 아니다. 판단이 필요한 줄은 `미확인`으로 두고 사용자가 정한다(사용자 몫).

| 확인할 것 | 근거(모델 `LICENSE.md`) | 누가 |
|---|---|---|
| 상업 목적(돈을 받는 게임 등)이면 Stability AI에 등록: https://stability.ai/community-license | 3조 | 사용자(양식 제출) |
| 본인과 계열사의 연 매출 합계가 100만 달러(현지 통화 환산)를 넘으면 라이선스가 끝난다. 넘으면 별도 라이선스를 신청한다: https://stability.ai/enterprise | 3조 | 사용자 |
| 모델이나 파생물을 **배포**하거나 그것을 쓰는 제품·서비스를 제공하면: 라이선스 사본 제공, `Notice` 텍스트 파일에 "This Stability AI Model is licensed under the Stability AI Community License, Copyright © Stability AI Ltd. All Rights Reserved" 유지, 관련 웹사이트·UI·소개 글·제품 문서에 **"Powered by Stability AI"** 눈에 띄게 표시 | 4조 (a) | Lead가 파일·문구를 넣고 사용자가 승인 |
| 출력물(만든 WAV)은 파생물에서 제외되고 소유권은 사용자에게 있다(법이 허용하는 범위) | 5조 「Derivative Work」, 4조 (c)(iii) | 참고 |
| 만든 소리를 게임에 넣어 배포하는 것이 위 4조 (a)의 "제품이 모델을 쓰는 경우"에 드는지는 약관 문장만으로 단정할 수 없다 | | `미확인`: 안전하게 Notice와 표기를 넣는다. 확실히 하려면 Stability AI에 문의 |
| 만든 소리로 다른 기초 생성 모델을 만들거나 개선하지 않는다. 허용 사용 정책(AUP)과 법을 지킨다 | 4조 (b) | 모두 |

Lead가 하는 일(소리를 처음 출시물에 넣을 때):

1. 프로젝트에 `Notice` 텍스트 파일(이름과 위치는 프로젝트 문서 `DOCS/audio/NOTICE.md`가 정한다. 소리를 켜면 부트스트랩 4단계가 그 문서를 설치한다)을 만들고 위 따옴표 문장을 넣는다. 소리를 후처리했다면 "소리를 후처리(음량·자르기·반복 이음)했다"는 줄도 적는다.
2. 크레딧·소개 화면 문구에 `Powered by Stability AI` 를 넣을 자리를 계획 확인표에 올린다(게임 화면 문구이므로 한 줄씩, 줄표 없이).
3. 계획 확인표 행: `| <ID>-NN 소리 라이선스: Notice 파일과 표기가 들어갔다 | 사람 | 사람 확인 필요 | |`. 상업 사용 등록과 매출 확인은 사용자 일이므로 사람 확인 행이다.
4. ElevenLabs 소리를 섞었다면 그 소리의 요금제 약관도 따로 적는다(10절).

## 10. 선택: ElevenLabs로 효과음 만들기 (기본 꺼짐)

기본은 로컬 agent-audio다. ElevenLabs는 사용자가 원할 때만, **두 번째 MCP**로 붙인다. 이유와 한계:

| 항목 | 내용 | 출처 |
|---|---|---|
| 모델 | `eleven_text_to_sound_v3`(SFX v3). 옛 `eleven_text_to_sound_v2`는 2027-03-01에 없어지고, `model_id`를 안 정하면 v2가 기본이므로 직접 정한다 | https://elevenlabs.io/docs/overview/capabilities/sound-effects |
| 길이·형식 | 한 번에 0.1~30초, 길이를 정하면 초당 40 크레딧, 효과음은 MP3, 반복 없는 효과음은 48 kHz WAV | 같은 문서 |
| 상업 사용 | **무료 요금제는 상업 라이선스가 없어** 어떤 상업 목적으로도 쓸 수 없다. 돈을 받는 게임에 넣으려면 유료 요금제가 필요하다. 요금제별 세부는 약관을 사용자가 확인한다 | https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform |
| 연결 | 원격 MCP `https://api.elevenlabs.io/v1/mcp`, 인증은 **OAuth**(브라우저에서 사람이 로그인·워크스페이스 선택·허용). 키를 클라이언트에 붙여 넣지 않는다. 같은 문서가 효과음·음악 생성을 이 서버에서 지원한다고 쓴다 | https://elevenlabs.io/docs/eleven-api/resources/mcp-server |
| 키 방식 | 옛 로컬 서버(`elevenlabs-mcp`)는 환경 변수 `ELEVENLABS_API_KEY` 를 읽지만 **폐기 예정**(저장소 README가 호스팅 서버를 권함). 쓴다면 사용자가 환경 변수로만 넣고 파일에는 이름만 적는다 | https://github.com/elevenlabs/elevenlabs-mcp |
| 생성물 | 서버는 서명된 링크(약 2시간 뒤 만료)로 파일을 준다. 받아서 raw 폴더(`{{SOURCE_AUDIO_DIR}}/<M>/raw/<ver>/`)에 `<Id>_<n>.wav` 로 저장한 뒤 4절 후처리를 같은 방식으로 한다 | 같은 MCP 문서 |

- 같은 규칙이 그대로 적용된다: 소리 표(2절), 후보 2개 이상, 사용자가 듣고 고름(5절), 후처리 스크립트 하나(4절).
  ElevenLabs 결과도 파일이 되면 같은 `process_audio.py` 로 처리한다(WAV가 아닌 MP3는 먼저 WAV로 바꾼다. 변환 도구는 `ffmpeg`, 설치 `docs/install/base-tools.md`).
- 생성할 때마다 크레딧이 든다. 같은 요청을 겹쳐 다시 보내지 않는다(문서 경고).
- 호출 모양과 도구 이름은 서버가 알려 준 목록이 원본이다. 이 키트는 실제 연결로 시험하지 않았다: `미확인`.
- 설치와 연결 순서(사람이 누르는 곳 포함): [`docs/install/audio.md`](../../docs/install/audio.md) 「ElevenLabs」.
