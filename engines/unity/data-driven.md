# Unity 데이터 주도: ScriptableObject

core 규칙: 물건, 가격, 확률표, 점수표, 튜닝 값은 데이터 컨테이너에 두고 코드에 박지 않는다. 설계는 언제든 바뀐다.
Unity의 컨테이너(`{{DATA_ASSET_KINDS}}`)는 **ScriptableObject 에셋(`.asset`)**이다.

## 1. 왜 ScriptableObject인가

| 후보 | 장점 | 단점 | 결정 |
|---|---|---|---|
| ScriptableObject `.asset` | Inspector에서 편집, 다른 에셋(프리팹, 스프라이트, 사운드)을 직접 참조, YAML 텍스트라 diff 가능, 빌드에 자동 포함 | 대량 표는 Inspector 편집이 느림 | **기본** |
| JSON/CSV(`StreamingAssets` 또는 `TextAsset`) | 표 편집기·스크립트로 대량 편집 | 에셋 참조를 이름으로 해야 함(오타가 런타임에야 드러남) | 큰 표만, ScriptableObject로 가져오는 도구와 함께 |
| 코드 상수 | 없음 | 설계 변경마다 코드 수정과 컴파일 | 금지 |

## 2. 만드는 법 (worker)

```csharp
using UnityEngine;

namespace MyGame.Shop
{
    [CreateAssetMenu(menuName = "MyGame/Shop/Item Definition", fileName = "Item_")]
    public class ItemDefinition : ScriptableObject
    {
        [SerializeField] private string id;            // stable key used in saves and the network
        [SerializeField] private int basePrice;        // value from DOCS/design, set by the user
        [SerializeField] private GameObject prefab;

        public string Id => id;
        public int BasePrice => basePrice;
        public GameObject Prefab => prefab;
    }
}
```

- 클래스 하나에 파일 하나, 파일 이름 = 클래스 이름(`rules/unity-csharp.md` 1절).
- 에셋 위치: `Assets/Data/<Area>/<Kind>_<Name>.asset`(예 `Assets/Data/Shop/Item_Coffee.asset`).
- **에셋(.asset) 만들기**는 에디터 일이다(Create 메뉴). worker는 클래스를 쓰고, 에셋 목록과 값(설계 문서의 값)을 보고에 표로 적는다.
  Lead는 사용자에게 만들어 달라고 하거나, Editor 스크립트(메뉴 하나로 설계 표에서 에셋을 만드는 도구)를 worker에게 맡긴다. 그 도구가
  생기면 이 절에 적는다.
- 런타임에 에셋 값을 **쓰지 않는다.** 에디터에서 Play 중에 바꾼 값은 에셋 파일에 저장된다(Play를 멈춰도 남는다). 바뀌는 값은
  런타임 상태(보통 C# 객체, `NetworkVariable`)에 복사해 쓴다.
- 네트워크: 서버와 클라이언트가 같은 빌드의 같은 에셋을 가진다. 네트워크로는 에셋 자체가 아니라 `Id`(문자열이나 정수)를 보낸다.
  서버는 받은 `Id`로 자기 에셋을 찾아 값을 쓴다(클라이언트가 보낸 가격을 믿지 않는다).

## 3. 값은 누가 정하나

- 숫자(가격, 확률, 튜닝)는 설계 문서(`DOCS/design/`)에 있고 사용자가 정한다. 에이전트는 옮기기만 한다.
- **밸런스 숫자는 AI 모의 실험으로 정하지 않는다.** 사용자가 플레이하며 조정한다(core 기본 규칙, 교훈 L32).
- 설계에 `미정`인 값은 에셋에 임시 값을 넣지 말고 보고에 "미정: <항목>"으로 올린다.

## 4. 시험

- 규칙 시험(EditMode)은 에셋을 직접 불러오지 않고 `ScriptableObject.CreateInstance<ItemDefinition>()`으로 시험용 값을 만든다.
  기대값은 계획에서(교훈 L28). 비공개 직렬화 필드는 시험용 생성 메서드(`internal static ItemDefinition CreateForTest(...)`)와
  `InternalsVisibleTo("{{GAME_NAMESPACE}}.Tests.EditMode")`로 채운다.
- "모든 상점 물건에 프리팹이 있다" 같은 데이터 무결성 확인은 EditMode 시험에서 `AssetDatabase.FindAssets("t:ItemDefinition")`로
  전부 읽어 검사한다(에디터 시험 어셈블리에서만).
