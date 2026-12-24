<div align="center">

<img src="docs/icon.png" width="140" alt="GameDevHub icon">

# GameDevHub

**게임 프로젝트가 지금 무엇을 기다리는지 한 화면에서 봅니다.**

AI 에이전트와 함께 만드는 게임의 대시보드입니다. 내가 답할 질문, 실패한 것, 직접 확인할 것, 만들고 있는 것이 모입니다.<br>
내 컴퓨터에서 돌아갑니다. 계정도, 업로드도, 사용 정보 수집도 없습니다. AGPL-3.0 무료 소프트웨어입니다.

[![최신 릴리스](https://img.shields.io/github/v/release/SoftHamzzi/GameDevHub)](https://github.com/SoftHamzzi/GameDevHub/releases/latest)
[![라이선스 AGPL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.11+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![Windows와 Ubuntu에서 시험](docs/badges/platforms.svg)](.github/workflows/tests.yml)

[English](README.md) · **한국어**

[시작하기](#시작하기) · [화면](#화면) · [휴대폰과 태블릿](#앱으로-쓰기) · [설정](#폴더-위치-알려-주기) · [취향 기록](#취향-기록) · [변경 내용](CHANGELOG.md)

![첫 화면: 내가 답할 질문, 실패한 작업, 실패한 확인 항목, 직접 볼 것, 출시 목표](docs/screenshots/overview-ko.png)

</div>

- 언리얼, 유니티, 고도 프로젝트를 읽습니다. 프로젝트에 아무것도 설치하지 않고, 문서를 고치지 않습니다.
- Python 3.11 이상과 브라우저만 있으면 됩니다. 추가 패키지가 없습니다.
- [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub)와 다른 로컬 도구도 같은 화면 안에서 봅니다.
- 화면은 한국어, 영어, 일본어, 중국어로 볼 수 있습니다. 브라우저 언어를 따르고 설정에서 바꿀 수 있습니다. 프로젝트 문서는 쓰인 언어 그대로 보입니다.
- 이 PC, 휴대폰, 태블릿에 [앱으로 설치](#앱으로-쓰기)할 수 있습니다.

> 에이전트, 스킬, 규칙을 설치하는 도구(`setup.py`, `BOOTSTRAP.md`)를 찾으시나요? [GameDevKit](https://github.com/SoftHamzzi/GameDevKit)으로 옮겼습니다.

## 시작하기

```sh
git clone https://github.com/SoftHamzzi/GameDevHub.git
cd GameDevHub
python server.py --project "C:/Games/MyGame"
```

브라우저에 `http://127.0.0.1:4174` 주소로 대시보드가 열립니다. 윈도우에서는 `GameDevHub.cmd`를 더블클릭한 뒤 화면에 프로젝트 폴더를 붙여 넣어도 됩니다. 한 번 연 프로젝트는 목록에 남고, 왼쪽 위의 이름을 눌러 바꿉니다.

서버는 뒤에서 계속 실행되어 다음부터는 바로 열립니다. 끄려면 `python server.py --stop`을 실행하세요.

## 화면

모두 프로젝트에 이미 있는 문서와 코드에서 읽습니다. 첫 화면은 이 문서 맨 위에 있습니다.

### 기획과 계획

계획마다 상태와 확인 결과가 보입니다. 하나를 열면 목록 옆에서 읽습니다.

![결과 막대가 있는 계획 목록과 상세 패널에 연 계획 하나](docs/screenshots/documents-ko.png)

### 작업 단위

작성 중, 검토 중, 통과, 반영된 일과 각 단위가 맡은 파일을 봅니다.

![열로 나눈 작업 단위와 열어 본 단위 하나](docs/screenshots/units-ko.png)

### 코드 지도

모듈과 모듈 사이의 참조를 소스에서 그립니다.

![모듈 하나를 고른 코드 지도(어두운 테마)](docs/screenshots/code-map-ko.png)

### 에이전트

어느 단계를 누가 맡는지와 역할마다의 모델, 도구, 지침을 봅니다.

![에이전트 역할과 작업 흐름](docs/screenshots/agents-ko.png)

## 앱으로 쓰기

**이 PC에서:** 크롬이나 엣지로 화면을 열고 설정에서 **앱으로 설치**를 누르면 따로 창이 생깁니다. 단추가 없으면 브라우저 메뉴에서 설치하세요.

**휴대폰이나 태블릿에서:**

![휴대폰 화면](docs/screenshots/phone-ko.png)

![태블릿의 첫 화면](docs/screenshots/tablet-ko.png)

1. 이 PC와 휴대폰에 [Tailscale](https://tailscale.com/download)을 설치하고 같은 계정으로 로그인합니다. 내 기기끼리만 안전하게 잇는 프로그램이고 개인은 무료입니다.
2. PC 화면의 설정에서 **휴대폰에서 쓰기**를 누르고 **휴대폰 연결 켜기**를 누릅니다. 무엇이 추가되는지 먼저 보여 줍니다.
3. 휴대폰 카메라로 QR 코드를 찍어 주소를 엽니다.
4. 홈 화면에 추가합니다. 안드로이드는 브라우저 메뉴의 「앱 설치」나 「홈 화면에 추가」, 아이폰과 아이패드는 사파리 공유 단추의 「홈 화면에 추가」입니다.

![휴대폰 연결 화면](docs/screenshots/phone-setup-ko.png)

- PC가 켜져 있고 GameDevHub가 실행 중일 때 열립니다. 아니면 앱이 PC에 연결할 수 없다고 알려 줍니다.
- 내 Tailscale 네트워크에 있는 기기만 열 수 있고 인터넷에는 공개되지 않습니다. 그 네트워크에 있는 사람은 프로젝트의 문서, 코드, 취향 기록을 읽을 수 있습니다. 바꾸기, 설정, 도구 켜기는 PC에서만 됩니다.
- HTTPS 주소에는 인증서가 필요하고 인증서 목록은 공개됩니다. 그래서 내 PC의 Tailscale 이름이 그 목록에 남습니다. 내용은 공개되지 않습니다.
- Tailscale이 네트워크의 HTTPS를 한 번 허용해 달라고 하면 화면에 그 주소가 나옵니다.
- **휴대폰 연결 끄기**는 이 화면이 추가한 주소만 지웁니다.
- [Pillow](https://pypi.org/project/pillow/)를 설치하면(`python -m pip install Pillow`) 휴대폰은 취향 기록의 그림을 작은 사본으로 받고 확대할 때만 원본을 받습니다. 없어도 모두 되지만 느린 연결에서는 더 걸립니다.

## 폴더 위치 알려 주기

대부분은 설정이 필요 없습니다. 엔진, 소스 폴더, `DOCS/`나 `docs/`, 에이전트 폴더를 스스로 찾습니다. 위치가 다르면 프로젝트 폴더에 `gamedevhub.json`을 만들고 다른 것만 적으세요. 전체 예시는 [gamedevhub.example.json](gamedevhub.example.json)에 있습니다.

```json
{
  "name": "내 게임",
  "docs": "Documents",
  "code": ["Source", "Plugins/Weather/Source"],
  "asset_hub": {"server": "C:/Tools/GameAssetHub/server.py"}
}
```

| 항목 | 뜻 | 적지 않으면 |
| --- | --- | --- |
| `name` | 화면에 보일 이름 | 엔진 프로젝트 이름 |
| `engine` | `unreal`, `unity`, `godot` 가운데 하나 | 스스로 찾음 |
| `engine_dir` | 엔진 프로젝트가 있는 폴더 | 프로젝트 폴더, 또는 바로 아래에서 엔진 프로젝트가 있는 폴더 |
| `docs` | 문서 폴더 | `DOCS`나 `docs` |
| `design`, `plans` | 기획 문서와 계획 폴더 | `docs` 안의 `design`이나 `gdd`, `plan`이나 `plans` |
| `status`, `roadmap` | 상태판과 로드맵 파일 | `docs` 안의 `STATUS.md`, `ROADMAP.md` |
| `agents`, `lead` | 에이전트 역할 폴더와 메인 에이전트 지침 | `.omp`, `.claude`, `.codex`, Mixdog 폴더와 `CLAUDE.md`나 `AGENTS.md` |
| `code` | 소스 폴더 목록 | `Source`, `Assets`, `src`, `scripts` 가운데 있는 것 |
| `units`, `reviews`, `build_lock` | 작업 단위 기록, 검토 결과, 빌드 잠금 파일 | 엔진 프로젝트의 `Saved/Units`, `Saved/QA/reviews`, `Saved/QA/build.lock` |
| `asset_hub` | GameAssetHub(아래 설명). `false`를 적으면 숨김 | 프로젝트에 `hub_config.json`이 있으면 보임 |
| `taste` | 취향 기록을 맡은 프로그램(아래 설명) | 없음 |
| `tools` | 다른 로컬 도구(아래 설명) | 없음 |
| `root` | 이 파일을 다른 곳에 둘 때의 프로젝트 폴더 | 이 파일이 있는 폴더 |

경로는 프로젝트 폴더를 기준으로 적습니다. 항목 이름을 잘못 적으면 넘어가지 않고 화면에 알려 줍니다.

### 문서에서 읽는 것

- **상태판**: `답을 기다리는 질문`, `사람 확인`, `진행 중` 제목 아래의 체크리스트.
- **계획**: 앞부분의 `상태:` 줄과 결과 열(`통과`, `실패`, `미확인`, `사람 확인 필요`)이 있는 표. 끝났거나 보류한 계획의 옛 실패는 기록으로만 보여 주고 지금의 실패로 세지 않습니다.
- **로드맵**: `마일스톤` 표와 `출시까지 일정` 표.

영어로 쓴 문서도 같은 방식으로 읽습니다. 영어 제목과 낱말은 [영문 README](README.md#what-it-reads-in-the-documents)의 표에 있습니다.

이런 문서가 없는 프로젝트에서는 해당 칸이 비어 보입니다.

## 에셋 허브와 다른 도구

![대시보드 안에 띄운 GameAssetHub](docs/screenshots/asset-hub-ko.png)

에셋 허브는 둘 중 한 가지로 적습니다.

```json
"asset_hub": {"server": "C:/Tools/GameAssetHub/server.py"}
"asset_hub": {"url": "http://127.0.0.1:8765"}
```

`server`를 적으면 화면의 단추로 허브를 켜고 그 자리에서 봅니다. `url`을 적으면 직접 켠 허브를 보여 줍니다. 이때 허브를 `--embed-origin http://127.0.0.1:4174`로 켜거나 허브의 `hub_config.json`에 `embed_origins`를 적어야 합니다. 프로젝트 밖에 둔 설정 파일로 허브를 직접 켤 때는 `--repo-root <프로젝트 폴더>`도 붙이세요. 허브는 대시보드의 언어와 밝기에 맞춰 양옆 칸을 닫은 채 열리고, 허브에 저장된 설정은 바뀌지 않습니다.

화면에는 지금 연 프로젝트의 허브만 나옵니다. GameAssetHub 1.2 이하는 어느 프로젝트인지 알려 주지 않으니 새 판으로 올리거나 `url`에 주소를 적으세요.

에셋 허브는 새 리뷰 요청이 오면 휴대폰, 태블릿, PC에 알림을 띄울 수 있습니다. 이 화면의 설정, 허브 위쪽 도구 줄, 휴대폰 첫 화면의 에셋 허브 카드에 알림이 켜져 있는지 나오고, 누르면 허브의 알림 스위치가 열립니다. 이 화면 자체는 알림을 보내지 않습니다. GameAssetHub 1.4 이상이 필요합니다.

`server`에 적은 프로그램은 단추를 누르면 내 PC에서 실행됩니다. 믿는 프로젝트만 여세요.

이 PC에서 실행하는 다른 도구도 다른 화면 안에 보이는 것을 허용한다면 탭으로 넣을 수 있습니다.

```json
"tools": [{"name": "위키", "url": "http://127.0.0.1:3000/"}]
```

## 취향 기록

에이전트의 물음에 한 답, 에셋 검토, 대화에서 한 말처럼 무엇이 왜 좋았는지 기록해 두었다면 **취향** 화면에서 볼 수 있습니다. 내가 한 말, 그때 본 그림, 추천이었던 보기, 거기서 나온 기준 초안이 보입니다. 잘못 이해한 것을 바로잡고, 기록을 빼고, 기준을 확정하거나 물리고, 기록을 쉴 수 있습니다. 주소는 `http://127.0.0.1:4174/#taste`입니다.

![답 하나를 연 취향 기록](docs/screenshots/taste-ko.png)

```json
"taste": {"tool": "C:/Notes/taste.py"}
```

`tool`은 직접 만든 파이썬 프로그램입니다. 기록은 이 프로그램만 읽고 쓰며, 대시보드는 사본을 두지 않습니다. 화면을 열면 프로젝트 폴더에서 실행되니 믿는 프로젝트만 추가하세요. 프로그램이 받아야 할 명령과 `view`가 출력할 JSON의 항목은 [영문 README](README.md#taste-log)에 있습니다.

## 개발

```sh
python -B -m unittest test_dashboard test_phone
```

`GAMEDEVHUB_BROWSER_TESTS=1`을 지정하고 Playwright와 Chromium을 설치하면 터치 화면을 실제 브라우저로 시험합니다.

프로젝트 목록은 `~/.gamedevhub/settings.json`에 저장됩니다. 다른 폴더를 쓰려면 `GAMEDEVHUB_HOME`을 지정하세요.

[AGPL-3.0](LICENSE)
