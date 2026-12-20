# Unreal 데이터 주도 (아이템·가격·확률·조정값은 코드가 아닌 데이터)

공통 규칙(`core/rules/shared.md` "Data-driven"): 아이템, 가격, 확률, 조정값은 DataTable/DataAsset에 둔다. 코드에 숫자를 박지
않는다. 설계는 언제든 바뀌므로 규칙을 모듈로 둔다. 이 문서는 그것을 Unreal에서 어떻게 하는지다.

**누가 숫자를 정하나:** 경제·가격·확률·조정 숫자는 사용자가 게임을 해 보며 정한다. AI 모의 실험으로 정하지 않는다(교훈 L32,
사용자 결정 4). 에이전트는 설계 문서에 있는 숫자를 데이터에 옮기기만 하고, 없는 숫자는 `미정`으로 보고한다. 시험용 임시 숫자가
필요하면 시험 픽스처 안에서만 쓰고 데이터 에셋에 넣지 않는다.

## 1. 어떤 그릇을 쓰나

| 그릇 | 언제 | 예 |
|---|---|---|
| **DataTable** + `FTableRowBase` 행 구조체 | 같은 모양의 행이 여럿(상점 물건, 날마다 가격, 구역) | `FVendShopItemRow`, `FVendDailyPriceRow` (`DayLoop/Shop/GameShopData.h`, `GameDayLoopData.h`) |
| **DataAsset** (`UPrimaryDataAsset` 하위 클래스) | 한 덩어리 설정(하루 규칙, 뽑기 확률, 연출 묶음) | `UVendFxConfig`(`Fx/GameFx.h`), 하루 설정, 방 설정 |
| **설정 클래스** (`UDeveloperSettings`, `UCLASS(config=Game)`) → `Config/DefaultGame.ini` | 생성자·CDO가 읽어야 해서 에셋을 불러올 수 없는 값(캐릭터 몸 크기처럼 클래스 기본값에 들어가는 것) | `UVendCharacterBodySettings`(`DefaultGame.ini` `[/Script/<Module>.GameCharacterBodySettings]`). 바꾸면 프로세스 재시작 필요 |
| **사용자별 설정** (`UCLASS(config=GameUserSettings)`) | 게임 진행과 무관한 컴퓨터별 선택(언어, 음량) | 언어 설정(`localization.md` §5) |

기본은 DataTable/DataAsset이다. 설정 클래스는 에셋을 쓸 수 없는 경우에만 쓰고, 이유를 헤더 주석에 적는다(예시 프로젝트에서
`GameCharacterBodySettings.h:7-9`처럼).

## 2. 만드는 법

```cpp
UCLASS(BlueprintType)
class MYGAME_API UMyShopConfig : public UPrimaryDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<UDataTable> Items;      // row: FMyShopItemRow
	UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 StartingWallet = 0;           // 0 = not set; Validate fails
	bool Validate(FString& Error) const;
};
```

- **C++ 기본값은 "없음"으로.** 숫자 기본값을 0이나 빈 값으로 두고 `Validate`가 그것을 거부하게 한다. C++ 기본값에 진짜
  숫자를 넣으면 코드에 숫자를 박은 것과 같고, 에셋을 빼먹어도 그럴듯하게 돈다(예시 프로젝트에서 `GameCharacterBodySettings.h:7-8`:
  "a missing section reads as zero and fails Validate").
- **`Validate(FString& Error) const`를 모든 설정 그릇에.** 범위, 개수, 필요한 참조(소리, Niagara, 행 표)를 검사하고 무엇이
  틀렸는지 한 줄로 쓴다(예: `UVendFxConfig::Validate`가 감쇠·항목 수·항목별 소리를 검사, `Fx/GameFx.cpp:15-30`).
- **시험:** 각 `Validate`에 시험 하나: 실제 에셋을 불러 `Validate`가 통과하는지, 그리고 일부러 망친 사본이 거부되는지
  (`testing.md` §1). 규칙 시험(가격, 지갑)은 데이터에서 숫자를 읽고, 시험 안에 같은 숫자를 다시 쓰지 않는다. 기대값이
  필요하면 "데이터의 값 X로 계산한 결과"로 단언한다.
- **게임 시작 때도 검사.** 서버(권한 쪽)가 시작할 때 `Validate`를 불러, 실패하면 오류 로그를 남기고 그 기능을 끈다. 잘못된
  데이터로 판을 진행하지 않는다.

## 3. 에셋 참조와 불러오기

- 게임 코드가 데이터를 찾는 길은 하나로: 게임 모드나 방 설정 같은 상위 DataAsset의 `UPROPERTY`(하드 참조
  `TObjectPtr<T>`, 또는 무거운 것은 `TSoftObjectPtr<T>` + `LoadSynchronous()`)에서 내려간다.
- 고정 경로 상수(`FSoftObjectPath(TEXT("/Game/.../DA_X.DA_X"))`)는 예시 프로젝트에서도 썼지만(`Fx/GameFx.cpp:38`) 에셋을 옮기면
  조용히 null이 된다. 쓰면 null일 때의 동작(예: "연출만 생략")을 정하고 시험으로 경로를 확인한다.
- 패키지에 들어가게: 코드가 경로 문자열로만 아는 에셋은 쿠커가 모를 수 있다. 상위 에셋에서 참조하거나
  `DirectoriesToAlwaysCook`(`DefaultGame.ini` `ProjectPackagingSettings`)에 폴더를 넣는다.

## 4. 서버와 클라이언트

- 서버와 클라이언트는 같은 에셋을 읽는다(같은 빌드에 들어 있음). 런타임에 숫자를 바꿔 퍼뜨리지 않는다.
- 계산(가격, 확률 뽑기)은 서버만 한다(권한 규칙). 클라이언트는 데이터를 표시(이름, 아이콘)에만 쓴다.
- 확률 뽑기 난수는 서버의 `FRandomStream`. 시험은 시드를 고정해 결과 분포가 아닌 규칙(합이 1, 빈 칸 없음, 재고 감소)을 단언한다.

## 5. 에셋 만들기와 고치기

- 데이터 에셋은 스크립트로 만든다: JSON(설계 숫자) → `create_<x>_assets.py`가 DataTable 행·DataAsset 값 채움(`import.md` §2).
  JSON이 숫자의 원본이고, 설계 문서의 어느 절에서 왔는지 JSON 머리 또는 계획에 적는다.
- 사람이 에디터에서 숫자를 고쳤으면 그 값을 JSON에도 옮긴다(다음 스크립트 실행이 덮지 않게, 스크립트는 기존 에셋을 덮지 않음).
- 읽기: 에이전트는 MCP `DataTableTools`/`DataAssetTools`(`mcp.md` §4)로 현재 값을 읽는다. 쓰기 도구는 Lead가 허락한 범위에서만.
- 숫자를 바꾸는 요청이 오면: 설계 문서(`DOCS/design/`)에 그 숫자가 `확정`인지 본다. 아니면 Lead가 사용자에게 묻는다.
