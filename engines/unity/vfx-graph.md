# Unity 시각 효과: VFX Graph와 Particle System

## 1. 무엇을 쓰나

| 도구 | 어디서 계산 | 쓰는 곳 | 렌더 파이프라인 |
|---|---|---|---|
| VFX Graph (`com.unity.visualeffectgraph`) | GPU | 수천 개 이상의 입자(비, 불꽃 소나기, 먼지 구름) | URP, HDRP |
| Particle System(Shuriken, 내장) | CPU | 적은 입자, 물리 충돌·스크립트 이벤트가 필요한 효과(파편, 작은 반짝임) | 전부 |

기본 규칙: 입자 수가 적고 게임플레이와 엮이면 Particle System, 많고 보기만 하면 VFX Graph. 같은 효과를 둘로 만들지 않는다.
WebGL·저사양 모바일은 VFX Graph의 compute shader 지원이 기기마다 다르다(미확인, 대상 플랫폼에서 확인).

출처: https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@latest (미확인: 이 키트에서 실행 안 함).

## 2. 이름과 위치

- `Assets/VFX/<Area>/VFX_<Name>.vfx`(VFX Graph), `Assets/VFX/<Area>/PS_<Name>.prefab`(Particle System 프리팹).
- 효과에서 바꿔야 할 값(색, 개수, 크기)은 그래프의 **Exposed Property**로 내보내고, 게임 코드는 `VisualEffect.SetFloat("SpawnRate", ...)`처럼
  그 이름으로 넣는다. 값 자체가 게임 튜닝이면 ScriptableObject에 둔다(`data-driven.md`).

## 3. 네트워크

- 효과는 표시다. 서버가 사건(예: "물건이 깨졌다")을 정하고 `[Rpc(SendTo.ClientsAndHost)]`나 `NetworkVariable` 변경으로 알리면 각
  클라이언트가 자기 효과를 재생한다. 효과의 무작위 모양을 기기끼리 맞추지 않는다.
- 서버 전용 빌드(dedicated server)에서는 효과를 만들지 않는다(`if (IsServer && !IsClient) return;` 같은 분기, 또는 서버 빌드에서 효과
  오브젝트 제외).

## 4. 에이전트가 할 수 있는 것

- `.vfx`는 노드 그래프 에셋이라 손으로 쓰면 깨지기 쉽다. **새 그래프 만들기와 노드 편집은 에디터에서 사람이** 한다(또는 Lead가 사용자에게 부탁).
- worker가 하는 것: 효과를 재생하는 코드(Exposed Property 이름으로 값 넣기, `Play()`/`Stop()`), Particle System의 수치를 바꾸는 코드,
  효과 프리팹을 참조하는 직렬화 필드.
- QA: 효과가 났는지는 `unity command capture`의 화면과 `script eval`로 `VisualEffect.aliveParticleCount > 0`을 본다. 보기 좋은지는
  `사람 확인 필요`. 성능 영향은 `testing.md` 9절 방법으로(효과 켬/끔 비교).

## 5. 끝까지 해 보는 예: 판매 때 동전 터짐 `VFX_CoinBurst`

전부 **미확인**: 실제 Unity에서 만들거나 돌리지 않았다. 노드·메뉴 이름은 VFX Graph 문서 기준이고 판마다 다를 수 있다. 처음
따라 할 때 다른 곳을 이 절에 고쳐 적는다. 아래 숫자(개수, 수명)는 모양을 보이는 **예시 값**이다. 실제 값은 아트 문서의 VFX
표에서 사용자가 정한다(초안 / 확정 / 미정).

### 5.1 준비 (Lead)

1. 패키지: Package Manager에서 `com.unity.visualeffectgraph`(렌더 파이프라인 판과 같은 판) 설치. 패키지 변경이므로 Lead가
   `{{LEAD_BUILD_CMD}} --mode restart --save`.
2. 확인: `Packages/manifest.json`에 `"com.unity.visualeffectgraph"` 줄이 있고 콘솔 오류가 없다
   (`unity command console get --project-path P -- --tail 50 --level error`).

### 5.2 그래프 (사람이 에디터에서)

1. Project 창 `Assets/VFX/Shop/`에서 Create > Visual Effects > Visual Effect Graph, 이름 `VFX_CoinBurst`.
2. Blackboard에 속성 둘을 만들고 Exposed를 켠다: `SpawnCount`(Int), `Tint`(Color).
3. Spawn 문맥: 기본 Constant Spawn Rate 블록을 지우고 **Single Burst** 블록을 넣는다. Count 입력에 `SpawnCount`를 잇는다.
4. 그래프 빈 곳에 **Event** 문맥을 만들고 이름을 `OnBurst`로 바꿔 Spawn 문맥의 Start 입력에 잇는다(기본 `OnPlay` 이벤트는
   끊는다. 안 끊으면 장면 시작 때도 터진다).
5. Initialize Particle: Set Lifetime Random(예시 0.4~0.8 s), Set Velocity Random(위쪽 콘), Capacity는 `SpawnCount`의 상한
   이상.
6. Update Particle: Gravity 블록. Output Particle Quad: 동전 텍스처, Set Color에 `Tint`.
7. 저장. 장면에 빈 GameObject `ShopVfx`를 만들고 Visual Effect 컴포넌트에 `VFX_CoinBurst`를 넣는다.

### 5.3 코드 (worker)

값은 ScriptableObject에(`data-driven.md`), 재생은 서버가 사건을 알린 뒤 클라이언트마다:

`Assets/Scripts/Vfx/CoinBurstSettings.cs`:

```csharp
using UnityEngine;

namespace {{GAME_NAMESPACE}}.Vfx
{
    [CreateAssetMenu(menuName = "{{GAME_NAMESPACE}}/Vfx/Coin Burst Settings")]
    public class CoinBurstSettings : ScriptableObject
    {
        public int spawnCount;   // value from the art doc VFX table
        public Color tint = Color.white;
    }
}
```

`Assets/Scripts/Vfx/CoinBurstVfx.cs`:

```csharp
using Unity.Netcode;
using UnityEngine;
using UnityEngine.VFX;

namespace {{GAME_NAMESPACE}}.Vfx
{
    // Presentation only: the server announces a sale, every client plays its own burst.
    public class CoinBurstVfx : NetworkBehaviour
    {
        static readonly int SpawnCountId = Shader.PropertyToID("SpawnCount");
        static readonly int TintId = Shader.PropertyToID("Tint");

        [SerializeField] VisualEffect effect;
        [SerializeField] CoinBurstSettings settings;

        // Called by server-side shop code after a sale is decided.
        public void AnnounceSale(Vector3 at)
        {
            if (!IsServer) return;
            PlayBurstRpc(at);
        }

        [Rpc(SendTo.ClientsAndHost)]
        void PlayBurstRpc(Vector3 at)
        {
            effect.transform.position = at;
            effect.SetInt(SpawnCountId, settings.spawnCount);
            effect.SetVector4(TintId, settings.tint);
            effect.SendEvent("OnBurst");
        }
    }
}
```

- 에셋: `Assets/Data/Vfx/CoinBurstSettings.asset`(Create > {{GAME_NAMESPACE}} > Vfx > Coin Burst Settings). `spawnCount`는
  사용자가 정한 값을 넣는다. 비어 있으면(0) 아무것도 안 나므로 QA에서 바로 보인다.
- `ShopVfx`에 `NetworkObject`와 `CoinBurstVfx`를 붙이고 `effect`, `settings` 칸을 잇는다.
- 시험(정상 경로만, `testing.md`): 숫자 단언 없이 "판매 사건 뒤 `PlayBurstRpc`가 불렸다"는 정도. 모양은 사람 확인.

### 5.4 확인 (QA, Lead가 연 에디터에서)

```bash
unity command editor.playmode start --project-path P
unity status --until-ready --project-path P
# trigger one sale through the game's own debug path named in the plan, then within 0.3 s:
unity command script eval "return UnityEngine.Object.FindFirstObjectByType<UnityEngine.VFX.VisualEffect>().aliveParticleCount;" --project-path P
unity command capture game_view --project-path P -- --source camera --output-path Logs/QA/vfx_coinburst.png
unity command editor.playmode stop --project-path P
```

- 기대: `aliveParticleCount`가 0보다 크다, `Logs/QA/vfx_coinburst.png`에 동전이 보인다. 확인표: 효과가 났는가 = 자동(값과
  그림 경로), 보기 좋은가 = `사람 확인 필요`.
- 0이면: Event 이름(`OnBurst`)과 Exposed 속성 이름이 코드와 글자까지 같은지, `OnPlay`가 끊겼는지, `spawnCount`가 0인지.

## 6. 확인 상태

전부 미확인(문서 기준). 첫 효과를 만들면 이 문서에 실제 패키지 버전과 확인 날짜를 적고, 5절에서 다른 이름을 고친다.
