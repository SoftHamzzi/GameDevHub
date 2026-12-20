# Godot 데이터 주도: Resource(`.tres`)

규칙(모든 게임 공통, `core/rules/shared.md`): 아이템, 가격, 확률, 조정값은 코드가 아니라 데이터에 둔다. 숫자는 사용자가
정한다(사용자 결정 4: 균형 숫자는 AI 모의 실험으로 정하지 않는다, 교훈 L32). 이 문서는 그 규칙의 Godot 구현이다.

출처: https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html (Resource 스크립트는 Unity ScriptableObject와
비슷하고, Unreal DataTable은 문자열 → Resource 사전으로 다시 만들 수 있다고 설명). 실제 설치로 확인 안 함, 미확인.

## 1. 왜 Resource인가

| 후보 | 쓰는가 | 이유 |
|---|---|---|
| `class_name X extends Resource` + `.tres` | 기본 | 텍스트(diff·검토 가능), 에디터 인스펙터에서 사용자가 바로 고침, 타입 검사, 다른 Resource를 참조 가능 |
| JSON | 바깥 도구가 만들 때만 | 타입 없음, 인스펙터 편집 없음 |
| CSV | 쓰지 않음(프로젝트 안) | Godot이 프로젝트 안 CSV를 번역 표로 가져간다(`localization.md` §3) |
| 상수(`const PRICE := 100`) | 금지 | 규칙 위반. 사용자가 고칠 수 없다 |

## 2. 정의 (작업자)

```gdscript
# res://src/data/item_def.gd
class_name ItemDef
extends Resource

@export var id: StringName
@export var display_key: String          # translation key, e.g. "ITEM_COLA"
@export var price: int = 0
@export_range(0.0, 1.0) var drop_chance: float = 0.0
@export var icon: Texture2D
```

```gdscript
# res://src/data/item_table.gd
class_name ItemTable
extends Resource

@export var items: Array[ItemDef] = []

func find(item_id: StringName) -> ItemDef:
	for item in items:
		if item.id == item_id:
			return item
	return null
```

- 모든 `@export`에 기본값을 둔다(문서 권고: 기본값이 없으면 인스펙터 생성·편집에 문제).
- Resource 클래스를 다른 스크립트 **안의 내부 클래스**로 만들지 않는다. `.tres`는 스크립트 경로를 저장하므로 내부 클래스는
  저장되지 않는다(출처 문서 경고).
- 새 `class_name`이므로 Lead의 새로 고침이 필요하다("needs refresh").
- C#: `[GlobalClass] public partial class ItemDef : Resource`, `[Export]` 속성, 매개변수 없는 생성자 필수.

## 3. 값 (사용자, 또는 브리프가 준 값을 작업자가)

`res://data/items.tres`:

```ini
[gd_resource type="Resource" script_class="ItemTable" load_steps=5 format=3]

[ext_resource type="Script" path="res://src/data/item_table.gd" id="1"]
[ext_resource type="Script" path="res://src/data/item_def.gd" id="2"]

[sub_resource type="Resource" id="item_cola"]
script = ExtResource("2")
id = &"cola"
display_key = "ITEM_COLA"
price = 100
drop_chance = 0.25

[sub_resource type="Resource" id="item_chips"]
script = ExtResource("2")
id = &"chips"
display_key = "ITEM_CHIPS"
price = 150
drop_chance = 0.1

[resource]
script = ExtResource("1")
items = Array[ExtResource("2")]([SubResource("item_cola"), SubResource("item_chips")])
```

(형식은 Godot 4 `.tres` 문법을 따른 예. `load_steps`, `script_class`, 타입 있는 배열 줄의 정확한 꼴은 에디터가 저장한 파일과
비교해 확인한다, 미확인.)

- 숫자는 계획·디자인 문서(`DOCS/design/`, 확정 값)에서 온다. 미정이면 `0`이나 표시용 값으로 두고 확인표에 "미정"으로 적는다.
  작업자가 값을 지어내지 않는다.
- 행이 많아지면(수십 개 이상) 한 파일 안 `sub_resource` 대신 항목마다 `res://data/items/<id>.tres`로 나누고 표가 그 파일들을
  `ext_resource`로 참조한다(한 줄 바뀌어도 한 파일만 diff).

## 4. 읽기

```gdscript
const ITEMS: ItemTable = preload("res://data/items.tres")

func price_of(item_id: StringName) -> int:
	var def := ITEMS.find(item_id)
	assert(def != null, "unknown item %s" % item_id)
	return def.price
```

- **읽기 전용으로 쓴다.** 같은 경로의 Resource는 한 번 불러오면 모두가 같은 객체를 공유한다. 런타임에 `def.price = 0`을 하면
  모든 곳이 바뀐다. 개별 상태(남은 개수 등)는 별도 변수나 `def.duplicate()`에 둔다.
- 대량 생성: 바깥 표(JSON, 사용자 스프레드시트)에서 `.tres`를 만들 때는 Python으로 위 텍스트를 쓴다. 규칙(Unreal 에셋 스크립트와
  같은 꼴): 기존 파일이 있으면 덮어쓰기 거부(`--replace`로만), 쓴 뒤 두 번째 실행 `--verify-only`가 다시 읽어 값이 원본 표와 같은지
  확인. 스크립트는 작업자가 쓰고, 결과 `.tres`는 Lead의 `refresh` 뒤 `godot_check.py`가 아니라 시험(§6)으로 확인한다.

## 5. 서버와 클라이언트가 같은 데이터를 읽는 법

- 서버와 클라이언트는 같은 내보내기(같은 `.pck`)에서 같은 `.tres`를 읽는다. 데이터를 네트워크로 보내지 않는다.
- 네트워크로는 **ID만** 보낸다(`StringName`, `int`). Resource 객체를 RPC 인자로 보내지 않는다(객체 직렬화는 보안상 기본으로
  막혀 있고, 크다. 미확인 세부).
- 판정(가격 계산, 확률 굴림)은 서버만 데이터로 한다. 클라이언트는 같은 데이터로 **표시만** 한다(가격표, 아이콘).
- 판이 다른 클라이언트(데이터가 다른)가 붙는 것을 막으려면 서버가 접속 때 데이터 판 번호(예 `res://data/version.tres`의
  `int`)를 비교한다. 첫 프로젝트에서 필요할 때 만든다.

## 6. 시험

- 1단계(규칙) 시험은 데이터 파일의 숫자를 기대값으로 쓰지 않는다. 기대값은 계획 문서에서 온다(교훈 L28). 시험용 표는 시험
  안에서 `ItemDef.new()`로 만든다:
  ```gdscript
  func test_fee_is_ten_percent_of_price() -> void:
  	var def := ItemDef.new()
  	def.price = 100
  	assert_int(Shop.fee_for(def, 0.1)).is_equal(10)
  ```
- 데이터 무결성 시험(2단계): 모든 `id`가 겹치지 않음, 확률이 0~1, 참조한 아이콘이 있음, 모든 `display_key`가 번역 표에 있음.
