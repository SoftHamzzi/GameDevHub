# Unreal VFX (Niagara) 제작 방법

**상태: 설계안.** 예시 프로젝트에서 `DOCS/art/VFX_Niagara_파이프라인.md`(2026-11)를 일반화한 것이다. 그 문서는 PoC 전 설계였고, 사용자 결정
여덟 개(§14)가 열려 있었다. 아래에서 `[확인]`은 엔진 소스·공식 문서에서 확인한 사실, `[제안]`은 아직 실제로 돌려 보지 않은 방식이다.
새 프로젝트가 이 방식을 쓰려면 먼저 §8의 PoC를 사용자 승인 아래 돌린다.

## 1. 도구 범위 `[확인]`

엔진 MCP(`mcp.md`)의 `NiagaraToolsets`(Epic, Experimental, `AllToolsets`에 포함)가 Niagara 편집을 덮는다. 출처: 엔진
`Plugins/Experimental/Toolsets/NiagaraToolsets/Source/NiagaraToolsets/Private/NiagaraToolset_*.h`의 `meta=(AICallable)` 함수.

| 일 | 도구 | 한계 |
|---|---|---|
| 시스템 만들기 | `CreateNiagaraSystem(AssetName, AssetPath, TemplateSystem)` | **템플릿 필수.** 빈 시스템을 만들 수 없다 |
| 이미터 | `AddEmitter`, `RemoveEmitter`, `SetEmitterData`, `GetEmitterData` | 템플릿 이미터 기반 |
| 모듈 | `FindNiagaraScripts`, `GetNiagaraScriptDigest`, `AddModule`, `RemoveModule`, `SetModuleEnabled`, `AddSetParametersModule` | |
| 값 | `SetStackInputData`, `GetAvailableDynamicInputs`, `GetDynamicInputChain`, `AddUserVariables` | 커브 키 입력 형식 `미확인` |
| 렌더러 | `AddRenderer`, `RemoveRenderer`, `GetRendererSchema`, `SetRendererData` | |
| 레벨 컴포넌트 | `SetSystem`, `GetUserVariables`, `SetVariable`, `GetVariable` | |
| 오류 | `GetSystemCompileState`, `GetStackIssues`, `ApplyStackIssueFix` | |
| 읽기 | `GetSystemSummary`(가벼움), `GetEmitterTopology`, `GetEmitterInputValues`, `GetModuleInputValues` | 요약 먼저, 자세한 것은 필요할 때 |
| 머티리얼 그래프 편집 | 없음 | 기존 머티리얼만 쓴다 |
| 시간 지정 캡처 | 없음(`CaptureViewport`는 지금 화면 한 장) | §5 |
| 여러 편집을 한 Undo로 | 없음 | 명세 JSON이 원본, 편집 전 에셋 복제(§4) |
| 저장·복제 | Niagara 도구에 없음 | Python `unreal.EditorAssetLibrary`(`import.md`) |

같은 플러그인의 `Content/Python/skills/`에 Epic이 쓴 Niagara 안내(`fundamentals`, `renderers`, `optimization`, `custom_hlsl`,
`cleanup`, `blueprint_interop`, `level_placement`)가 있다. Builder 지시서에 "먼저 읽어라"로 넣는다.

헤드리스 스크립트에서 엔진 템플릿을 쓰려면 먼저
`unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Niagara/DefaultAssets/Templates/Systems"], True)`
(`import.md` §4).

## 2. 흐름 `[제안]`

```text
[1 의뢰]  사용자/Lead: 무엇이, 언제, 어떻게 (글 + 분위기 이미지 0~1장)
[2 명세]  Planner (파일만): VFX 명세 JSON
[3 승인]  Lead + 사용자: 명세 검토 (사람 확인 1)
[4 적용]  Builder (에디터, 한 번에 하나): 템플릿 복제 -> 이미터별 적용 -> 컴파일 오류 0
[5 캡처]  캡처 도구: 고정 조건, 지정 시각 PNG + 지표 JSON
[6 평가]  지표 스크립트(숫자 판정) + Critic(별도 컨텍스트, 모양·분위기만)
[7 패치]  이미터 단위 패치 -> 4로 (최대 4회)
[8 마감]  성능 검사 -> 게임 안에서 사람 확인 -> 데이터 에셋에 연결(별도 승인)
```

## 3. 명세 JSON (원본) `[제안]`

Niagara 에셋(`.uasset`, 바이너리, 하나에 수백 KB)은 비교·되돌리기가 안 된다. 명세 JSON이 원본이고 에셋은 거기서 다시 만드는
결과물이다(교훈 L12와 같은 생각: 원본은 한 곳).

```jsonc
{
  "id": "FireworkBurst",
  "version": 1,
  "duration": 1.5,
  "camera": { "preset": "Front3m", "fovDeg": 40, "targetScreenHeightPct": 60 },
  "bindings": { "color": "User.Color", "count": "User.Count", "scale": "User.Scale" },
  "paletteRef": "<art direction doc> palette section",
  "template": "/Game/Fx/Templates/NS_Burst",
  "beats": [
    { "t": 0.00, "what": "ignition flash starts" },
    { "t": 0.08, "what": "peak glow", "peakEmissive": 12 },
    { "t": 0.50, "what": "sparks at widest", "spreadRadiusCm": 180 },
    { "t": 1.50, "what": "all gone" }
  ],
  "emitters": [
    { "name": "Flash",  "role": "central flash", "simTarget": "CPU", "maxParticles": 1,  "lifetime": [0.12, 0.2] },
    { "name": "Sparks", "role": "radial sparks", "simTarget": "CPU", "maxParticles": 60, "lifetime": [0.6, 1.2] }
  ],
  "metricsTargets": { "peakLuminanceTime": 0.08, "spreadRadiusAt": { "0.5": 180 }, "endBy": 1.5 },
  "determinism": { "randomSeed": 1234 },
  "budget": { "maxParticlesTotal": 100, "gpuSim": false, "lightRenderers": 0 }
}
```

- 숫자(시간, 크기, 발광, 입자 상한)는 설계·사용자 값이다. 위 숫자는 모양 예시일 뿐이다. `budget`은 `{{PERF_TARGET}}` 측정
  뒤 사용자가 정한다.
- `bindings`: 게임 코드가 넣는 `User.*` 변수 약속(색, 개수, 크기). 검증은 `GetUserVariables`로 읽어 확인.
- 색은 팔레트 이름으로만. AI가 새 색을 만들지 않는다(스타일 토큰과 같은 규칙, `core/art/style-tokens.md`).
- 위치 제안: `{{UE_PROJECT_DIR}}/Content/<Milestone>/Data/Vfx_<Id>.json` 또는 `{{SOURCE_ART_DIR}}/VFX/<Id>/`. 레퍼런스 이미지는
  `{{SOURCE_ART_DIR}}/VFX/<Id>/Reference/`.

## 4. 역할과 줄 서기 `[제안]`

| 역할 | 할 일 | 에디터 | 누가 |
|---|---|---|---|
| Lead | 사용자 대화, 명세 승인, 에디터 수명(교훈 L21) | 직접 | Lead |
| Planner | 의뢰 → 명세, 패치 작성 | 불필요 | `{{AGENT_PREFIX}}-worker` 또는 일반 worker |
| Builder | 명세 → Niagara 에셋, 컴파일 오류 확인, 캡처 호출 | **필요, 한 번에 하나** | MCP를 쓰는 엔진 에이전트. 예시 프로젝트에서 미결정(QA는 구현 역할이 아님). Lead가 정해 지시서에 적는다 |
| Critic | 레퍼런스/명세 + 캡처/지표만 보고 평가 | 불필요 | 별도 컨텍스트. Builder의 작업 이력을 보지 않는다(자기 채점 방지) |
| 지표 스크립트 | PNG → 숫자 → 통과/실패 | 불필요 | Python, 프로젝트 QA 스크립트 폴더 |
| Reviewer | 최종 독립 검토 | 불필요 | `{{AGENT_PREFIX}}-reviewer` |

- 에디터 작업(적용, 캡처)은 한 줄로 선다. MCP 서버는 호출을 한 번에 하나 처리한다(`mcp.md` §1). 효과 A의 캡처가 끝나기 전에
  효과 B를 적용하지 않는다.
- 파일 작업(명세, 평가, 지표)은 병렬로 해도 된다.
- 명세 여러 개를 모아 에디터 세션 한 번에 적용·캡처한다. C++ 변경이 없으면 빌드가 없어 세션이 끊기지 않는다.
- Builder: 이미터 하나씩, `GetSystemSummary` 먼저. 컴파일 오류는 `GetStackIssues`로 원인을 읽고 그 이미터만 고친다. 같은 오류
  두 번이면 멈추고 보고(공통 규칙).
- 반복마다 `{{UE_PROJECT_DIR}}/Saved/VfxLoop/<Id>/iter<N>/`에 명세·PNG·지표·평가를 남긴다. 세션이 끊겨도 이어 간다. 편집 전
  대상 에셋을 `<Name>_iter<N>`으로 복제한다. 최종 채택본만 `Content/`에 남긴다.

## 5. 캡처 (지정 시각) `[제안]`

공식 도구에 시간 인자가 없다. 후보:

| 수단 | 지정 시각 | 상태 |
|---|---|---|
| 커스텀 Python 도구: Niagara 컴포넌트를 Desired Age 모드로, `set_desired_age(t)`(또는 seek delta) → SceneCapture2D로 렌더 → PNG | 가능할 것 | `미확인`(함수가 BlueprintCallable인 것은 헤더로 확인, 실제 실행 안 함). 1순위 |
| Sequencer + Movie Render Queue | 가능(프레임 지정) | 무겁다. MRQ Niagara 지원은 베타·기본 꺼짐. 최종 영상 확인용 |
| Sim Cache 후 스크럽 | 정수 프레임 | 캐시 단계가 하나 더 |
| PIE 중 콘솔·타이머 | 부정확 | 쓰지 않는다 |

커스텀 도구 만드는 법 `[확인: Epic 문서]`: `UToolsetDefinition` 하위 클래스에 Python `@toolset_registry.tool_call` 또는 C++
`UFUNCTION(meta=(AICallable))`. Python 도구는 어느 플러그인의 `Content/Python/` 아래에 두면 시작 때 발견되고, 콘솔
`ModelContextProtocol.RefreshTools`로 다시 읽는다(C++ 도구는 에디터 재시작). Python만 담은 콘텐츠 플러그인이면 C++ 빌드가 필요
없다. 도구를 새로 만드는 것은 Lead가 사용자에게 먼저 묻는다(`mcp.md` §6).

고정 조건(매번 같게):

1. 전용 빈 레벨(예: `/Game/VFX_Stage/Lvl_FxStage`): 무채색 배경 하나, 조명 고정.
2. 카메라 프리셋 1~2개(정면 3 m, 3/4), FOV·해상도(예 512×512) 고정.
3. 자동 노출 끔. 블룸·모션 블러는 켬/끔을 명세에 적고 고정. 게임 화면은 후처리가 다르므로 스테이지 통과 뒤 게임 안에서 사람이
   한 번 더 본다.
4. 시각: `beats` 시각 + 일정 간격(예 0.1 s), 워밍업 0.
5. 결정성: 이미터 Deterministic, 명세 시드, 컴포넌트 `RandomSeedOffset=0`.
6. **재현성 먼저:** 같은 조건 두 번 찍어 허용 오차 안인지 본다(평균 밝기 차 ≤ 3%, 확산 반경 차 ≤ 5%, 제안값). 안 되면 비교 단계로
   가지 않는다.

## 6. 검수 세 층 + 사람 `[제안]`

| 층 | 누가 | 무엇 |
|---|---|---|
| 1 구조 | 스크립트·MCP | 컴파일 오류 0(`GetStackIssues`), `User.*` 변수 존재, 이미터 수 상한, CPU 시뮬, 입자 상한, 라이트 렌더러 수 |
| 2 지표 | 스크립트 | 시간 곡선이 명세 목표 안에 있나(아래 표) |
| 3 모양 | Critic(시각 모델) | 레퍼런스 한 칸과 캡처 한 칸을 한 쌍씩: 닮았나, 팔레트 맞나, 모양이 스타일에 맞나 |
| 4 사람 | 사용자 | 타이밍 느낌, 게임 화면에서 잘 보이나, 재미. `사람 확인 필요` |

움직임 판단은 시각 모델이 약하다. 그래서 시간 판정은 숫자(층 2)가 하고 시각 모델은 정지
그림 비교만 한다.

지표(처음 허용 오차, PoC에서 조정. 같은 시험 수십 번 반복하지 않는다: 재현성 2회, 민감도 1회):

| 지표 | 정의 | 허용 |
|---|---|---|
| 평균 밝기 곡선 | 시각별 화면 평균 휘도 | 최대 시각 ±0.1 s, 값 ±25% |
| 최대 밝기 | 시각별 최댓값 | ±30% |
| 확산 반경 | 배경과 다른 픽셀의 범위(cm 환산) | ±25% |
| 색 평균 | 비배경 픽셀 평균 색과 팔레트 색의 색상각 | ±15° |
| 끝 시각 | 비배경 픽셀이 사라지는 시각 | `endBy` + 0.2 s 이내 |

## 7. 반복과 멈춤 `[제안]`

1. 점수 = 0.6 × (지표 통과 비율) + 0.4 × (Critic 모양 점수). 가중치는 시작값.
2. 실패를 **이미터별 패치**로: 한 패치는 한 이미터의 한 목적. 끝난 이미터는 `locked: true`.
3. 점수를 내린 패치만 되돌린다(명세 JSON에서 빼고 다시 적용. 에디터 Undo에 기대지 않음).
4. 멈춤: 점수 ≥ 0.9이고 게이트 모두 통과, 또는 4회, 또는 2회 연속 개선 없음. **마지막이 아니라 최고 점수 회차**를 채택
   (ParticleGen arXiv 2608.00629과 같은 규칙).
5. 그 뒤 사람 확인으로 넘긴다.

## 8. 먼저 PoC `[제안]`

| 단계 | 확인할 것 | 실패하면 |
|---|---|---|
| 0 | `list_toolsets`에 `NiagaraToolsets.*`가 있나 | 플러그인 켜기(`mcp.md` §2) |
| 1 | 템플릿 복제 → 값 하나 바꾸기 → 컴파일 오류 0 → 다시 읽기 | Python 스크립트로 같은 편집 한 번, 그래도 안 되면 중단 |
| 2 | 캡처 도구 + 재현성 | 지표를 넓은 대역 비교로 한 번, 안 되면 중단 |
| 3 | 반복 루프가 점수를 올리나 | "한 번 생성 + 사람 수정"으로 줄임 |

PoC 결과물은 게임 설정에 연결하지 않는 별도 폴더에 둔다. 단계마다 결론을 문서에 남긴다.

## 9. 게임에서 재생하는 규칙 `[확인: 예시 프로젝트에서 코드]`

- 이미터는 CPU 시뮬을 기본으로(GPU 이미터는 이벤트·충돌 제약, 필요하면 따로 PoC).
- 전용 서버는 VFX를 재생하지 않는다(`GetNetMode() == NM_DedicatedServer` 이면 반환). VFX는 게임 상태를 바꾸지 않는다.
- 재생은 한 함수로 모은다(예: 예시 프로젝트에서 `GameFx::Play(WorldContext, Fx, Location, Intensity, VolumeScale)`, `Fx/GameFx.h`). 효과 목록
  (Niagara + 소리 + 개수·크기·음량)은 데이터 에셋(`data-driven.md`), 코드는 읽기만.
- 메시가 Niagara보다 나은 효과도 있다. 명세 단계에서 "Niagara가 맞나"를 먼저 묻는다.
- 생성 이미지를 레퍼런스로 쓸 때 그 도구의 약관 확인은 사용자 몫이다.
