# GameDevHub

[![AGPL-3.0 라이선스](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/downloads/)
[English](README.md) · **한국어**

기획, 에디터, 출시 결정은 사람이 맡고 AI와 함께 게임을 만드세요. 기존 게임 저장소에 역할별 권한, 계획부터 QA까지의 작업 흐름, 로컬 도구를 설치합니다.

```mermaid
flowchart LR
    Hub[GameDevHub] --> Flow[작업 흐름과 에이전트 역할]
    Hub --> Guard[구조와 작업 안전 점검]
    Hub --> Asset[GameAssetHub MCP]
    Hub --> Map[ProjectMap 대시보드]
```

## 화면 미리보기

**ProjectMap**은 저장소를 읽어 소스 의존 관계, 기획·계획 진행률, 역할별 도구 권한을 보여 줍니다.

| 소스 구조 | 에이전트 역할과 권한 |
| --- | --- |
| ![프로젝트 지표와 탐색할 수 있는 소스 의존 관계 지도](docs/screenshots/project-map-overview.png) | ![에이전트 조직도와 선택한 역할의 권한 상세](docs/screenshots/project-map-agents.png) |

**GameAssetHub**는 기본 설치에 포함됩니다. 로컬 스튜디오에서 애셋을 살펴보고 저장한 수정 의견을 AI 에이전트에 전달할 수 있습니다.

| 3D 스튜디오 | 오디오 파형 |
| --- | --- |
| ![솔리드와 사각 모서리를 표시한 랜턴, 애셋 폴더와 모델 정보](docs/screenshots/assethub-studio.png) | ![파형과 탐색 막대, 반복 재생을 갖춘 오디오 데크](docs/screenshots/assethub-audio.png) |
| **이미지 스케치와 영역 따기** | **한 번에 AI 전달 및 MCP 연결** |
| ![검수 의견을 표시한 캐릭터 콘셉트와 스케치 도구](docs/screenshots/assethub-sketch.png) | ![대기 중인 수정 요청, 연결된 AI 대상, MCP 클라이언트 설정](docs/screenshots/assethub-ai-delivery.png) |

## 빠른 시작

### 방법 1 (추천): AI 에이전트에게 그대로 붙여넣기

```text
https://github.com/SoftHamzzi/GameDevHub.git 저장소를 클론하고 BOOTSTRAP.md를 읽어서 현재 게임 프로젝트에 GameDevHub(워크플로, GameAssetHub MCP, ProjectMap 포함)를 설치해 줘. 자동 감지할 수 없는 항목만 나에게 물어봐 줘.
```

### 방법 2: 터미널에서 직접 실행하기

**Python 3.11 이상**과 **Git**이 필요합니다. 엔진에서 게임 프로젝트를 만든 뒤 GameDevHub를 내려받은 폴더에서 실행합니다.

```sh
python setup.py --project "/path/to/game" --harness omp
```

```powershell
.\bootstrap.ps1 --project 'C:/Projects/ExampleGame' --engine unreal --harness claude-code
```

`--engine`을 생략하면 엔진을 찾습니다. 인수 없이 `python setup.py`를 실행하면 대화형으로 설치합니다. 기본으로 [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub)와 [ProjectMap](tools/project_map/README.md)을 설치합니다. `--skip-asset-hub-clone`으로 네트워크 없이 설정을 만들고, 같은 옵션에 `--verify`를 붙여 파일을 쓰지 않고 확인할 수 있습니다. AI에게 설치를 맡기려면 [BOOTSTRAP.md](BOOTSTRAP.md)를, 새 언리얼 프로젝트라면 [첫날 체크리스트](docs/ue-day1-checklist.md)를 읽습니다.

## 지원 엔진과 하네스

| 엔진 | 지원 하네스 |
| --- | --- |
| [Unreal Engine](engines/unreal/adapter.md) · C++와 에디터 Python | [omp](harness/omp/README.md) · [Claude Code](harness/claude-code/README.md) |
| [Unity](engines/unity/adapter.md) · C# | [Codex](harness/codex/README.md) · [Mixdog](harness/mixdog/README.md) |
| [Godot](engines/godot/adapter.md) · GDScript와 C# 안내 | 네 하네스 모두 세 엔진과 함께 사용 가능 |

omp와 Claude Code에는 프로젝트 MCP 설정을 등록합니다. Codex와 Mixdog는 프로젝트 또는 세션 수준의 MCP 설정으로 하위 에이전트를 격리할 수 없으므로 Lead 전용 설정 조각을 만듭니다. [하네스별 권한 안내](BOOTSTRAP.md#4-connect-live-tools)를 참조하세요.

## 주요 안전장치

- **결정은 사람이 합니다.** Lead가 기획 승인, 에디터 시작과 종료, 출시를 맡습니다. 계획에는 자동 확인과 사람이 확인할 항목을 구분합니다.
- **필요한 권한만 부여합니다.** 하네스가 지원하는 범위에서 역할별 도구와 MCP 서버를 명시합니다. 엔진과 외부 도구의 복잡한 작업은 하나의 `heavy-worker` 역할이 맡습니다. 하위 에이전트가 MCP 권한을 물려받는 세션에서는 위임하지 않습니다.
- **비싼 실수를 일찍 찾습니다.** 헤더 의존 증가, `friend` 추가, 등록되지 않은 런타임 에셋 경로, 번호 기반 Content 폴더를 검사합니다. 언리얼 생성기는 격리 사본에서만 `-AgentMode`로 실행합니다.
- **로컬에서 동작합니다.** ProjectMap은 루프백 주소만 사용합니다. 설치 도구는 에디터 실행, 전역 하네스 설정 변경, Git 스테이징 및 커밋을 하지 않습니다. 공유 전 생성 파일과 기기별 설정을 검토하세요.

## 디렉터리 안내

| 경로 | 내용 |
| --- | --- |
| [`core/`](core/) | 작업 흐름, 스킬, 규칙, 역할, 아트·오디오 지침과 파괴적 명령 가드 |
| [`engines/`](engines/) | 엔진 어댑터, 코드 규칙과 도구 |
| [`harness/`](harness/) | 네 하네스 설치기와 전용 설정 |
| [`templates/project/`](templates/project/) | 프로젝트 규칙, 현황, 기획, 계획과 아트 양식 |
| [`tools/`](tools/) | 렌더러, 구조·위생 검사, ProjectMap과 테스트 |
| [`docs/`](docs/) | 설치와 작업 안전장치 안내 |
| [`examples/`](examples/) | 설정값 예시와 작은 가상 프로젝트 |

## 라이선스

[GNU AGPL v3.0](LICENSE) · © 2026 SoftHamzzi
