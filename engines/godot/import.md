# Godot 가져오기 (3D 모델, 텍스처, 소리, 자동화)

전체 아트 흐름은 `core/art/pipeline-overview.md`. 이 문서는 Blender에서 내보낸 파일이 Godot 안으로 들어가는 부분이다.
Blender 쪽 내보내기 규칙(모델러 에이전트가 받는 블록)은 `blender-export.md`.

출처(전부 문서 기준, 실제 Godot 설치에서 돌려 보지 않아 미확인):
- 축과 내보내기: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/model_export_considerations.html
- 형식: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html
- 이름 접미사: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html
- 가져오기 설정: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/import_configuration.html
- 가져오기 과정: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/import_process.html

## 1. 가져오기가 동작하는 방식

- 프로젝트 폴더(`res://`) 안에 파일을 두면 에디터가 가져온다. 결과물은 `.godot/imported/`(캐시, 커밋 안 함)에 생기고,
  원본 옆에 `<파일>.import`(가져오기 설정, **커밋함**)가 생긴다.
- 에디터 없이 가져오려면 Lead가 `godot_editor.py refresh`(= `--headless --import`). 하위 에이전트는 파일을 놓고
  "needs refresh"를 보고한다(`build.md` §1).
- 가져오기 설정을 바꾸는 방법: (a) 에디터 Import 독/고급 가져오기 창(사람), (b) `.import` 파일의 `[params]` 줄을 텍스트로
  고침(에이전트 가능, 그 뒤 새로 고침), (c) 가져오기 스크립트(§5). 에이전트는 (b)나 (c)를 쓴다.
- 폴더에 빈 `.gdignore` 파일을 두면 그 폴더는 가져오지 않는다(원본을 프로젝트 안에 둬야 할 때).

## 2. 3D 모델

### 형식: glTF 2.0 바이너리(`.glb`) 기본

| 형식 | 쓰는가 | 이유 |
|---|---|---|
| `.glb` | 기본 | Godot 권장. 한 파일, 재질·뼈·애니메이션 포함 |
| `.gltf` + `.bin` + 텍스처 | 텍스처를 따로 고칠 때 | 텍스처가 별도 파일이라 교체·diff 쉬움 |
| `.fbx` | 다른 도구가 FBX만 낼 때 | Godot 4.3+는 ufbx로 직접 읽는다. 축 변환 문제가 glTF보다 잦다 |
| `.blend` 직접 | 쓰지 않음 | 모든 기계에 Blender 3.0+가 있어야 하고(가져올 때 Blender를 실행), 원본을 프로젝트 안에 둬야 한다. 원본은 `{{SOURCE_ART_DIR}}`에 둔다 |
| Collada `.dae` | 쓰지 않음 | 유지 보수가 적다. 단, 빈 객체(empty)로 기본 충돌 모양을 만드는 기능은 Collada만 된다 |

### 단위와 축

- 1 Godot 단위 = 1 m. Blender 장면 단위도 미터, Unit Scale 1.0으로 맞춘다.
- Godot: 오른손 좌표, Y 위. 카메라와 노드의 앞은 −Z.
- **모델의 앞은 +Z**(glTF 규약). Blender로 말하면 내보낸 파일 안에서 모델 앞이 **−Y**를 본다(Blender +Y가 뒤). Godot에서
  모델을 돌릴 때는 `look_at(..., use_model_front = true)`와 `Vector3.MODEL_FRONT` 상수를 쓴다.
- **작업 파일(`.blend`)은 키트 공통 몸체 좌표(+X 앞, Z 위)로 만든다**(`core/art/detail-inventory.md` `frame`,
  `check_inventory.py`가 `.blend`의 월드 좌표를 그대로 이 좌표로 읽는다). +X 앞 → −Y 앞 변환은 **내보낼 때만** 한다:
  저장하지 않는 내보내기 실행에서 뿌리 객체를 Z축으로 −90° 돌리고 회전을 적용한 뒤 내보낸다(`blender-export.md` 2번,
  미확인). 작업 파일을 −Y 앞으로 돌려 저장하지 않는다. 돌려 저장하면 인벤토리 위치·깊이 검사가 틀린다.
  (인벤토리 §4 트리의 "-Z forward"는 카메라·노드 기준이고, 모델 파일은 +Z가 앞이다. 둘을 구분한다.)
- 지도·지형: +X 동, −X 서, +Z 남, −Z 북. Blender에서 +Y 북.
- Blender glTF 내보내기의 "+Y Up"(기본 켜짐)이 Blender Z 위를 glTF Y 위로 바꾼다. 끄지 않는다.

### 내보내기 전 처리(모델러가 한다)

- 삼각형화: Triangulate 수정자 + 내보내기 창 "Apply Modifiers". Godot도 삼각형화하지만 N각형 결과가 예측 불가.
- 변환 적용(Apply All Transforms): 안 하면 에디터 선택 상자가 어긋난다.
- 뼈 있는 모델은 쉬는 자세(rest pose)로 내보낸다.
- 재질의 Backface Culling을 Blender에서 켠다. 꺼져 있으면 Godot 재질의 Cull Mode가 Disabled(양면)로 들어온다(미확인).
- 빛은 가져오지 않고 Godot에서 놓는다.

### 노드 이름 접미사 (충돌, 내비게이션 등)

Blender 객체 이름 끝에 붙이면 가져올 때 노드 종류가 바뀐다. 구분자는 `-`, `_`, `$` 중 하나, 대소문자 무관(미확인
`$`). 예 `CrateLid-colonly`.

| 접미사 | 결과 | 언제 |
|---|---|---|
| `-col` | 메시 유지 + 정적 몸체 + 삼각형 충돌(trimesh) | 보이는 메시 그대로 충돌, 정적 물체 |
| `-convcol` | 메시 유지 + 볼록 충돌 | 움직이는 물체에 가까운 모양 |
| `-colonly` | 메시 삭제, `StaticBody3D` + trimesh 충돌만 | 단순화한 충돌 전용 메시 |
| `-convcolonly` | 메시 삭제, 볼록 충돌만 | 단순화한 볼록 충돌 |
| `-noimp` | 가져오지 않음 | 작업용 객체 |
| `-occ` / `-occonly` | 가림막(occluder) 추가 / 가림막만 | 큰 벽 |
| `-navmesh` | 내비게이션 메시 | |
| `-rigid` | `RigidBody3D` | |
| `-vehicle`, `-wheel` | `VehicleBody3D`, `VehicleWheel3D` | |
| 애니메이션 `-loop`/`-cycle` | 반복 애니메이션 | |
| 재질 `-alpha`, `-vcol` | 투명, 정점 색 | |

충돌 규칙(이 키트 기본):

- 충돌 전용 메시는 **보이는 메시와 같은 이름 + `-colonly`/`-convcolonly`**(예 `Crate` + `Crate-convcolonly`). 움직이는 물체는
  `-convcolonly`(trimesh는 움직이는 몸체에 안 맞는다).
- `tools/blender/check_inventory.py --engine godot`가 이 접미사를 센다(키트 Blender 도구).
- 접미사 기능을 끄는 옵션: 가져오기 설정 `nodes/use_node_type_suffixes`, `nodes/use_name_suffixes`(미확인 이름).
  끄지 않는다.

### 붙이는 점(소켓)

Blender 빈 객체(Empty)는 `Node3D`로 들어온다. 이름 규칙 `SOCKET_<이름>`(예 `SOCKET_Handle`). 게임 코드는
`get_node("SOCKET_Handle")`로 찾는다. 빈 객체의 −Y(Blender) = Godot +Z 방향이 붙일 물체의 앞.

### 이름

- 파일: `<Category>_<Name>.glb`(예 `Prop_VendingMachine.glb`), `res://models/<category>/`.
- 재질 슬롯: `MI_<Name>`(엔진 공통, 키트 스타일 토큰과 같은 이름). Godot은 glTF 재질 이름을 그대로 쓴다.
- 뼈: Blender 뼈 이름 그대로 들어온다. 캐릭터를 바꿔 끼울 애니메이션을 쓰려면 Godot의 `SkeletonProfileHumanoid`
  리타깃(가져오기 고급 창 > Skeleton > Retarget)으로 맞춘다(미확인).

### 주요 가져오기 설정

| 설정 | 권장 | 이유 |
|---|---|---|
| Root Scale / Apply Root Scale | 1.0 / 켬 | 미터로 내보냈으면 1.0. 켜면 크기가 메시에 들어가 자식 노드가 커지지 않는다 |
| Meshes > Ensure Tangents | 켬(기본) | 법선 맵에 필요. 가능하면 Blender가 내보낸 탄젠트를 쓴다 |
| Meshes > Generate LODs | 작은 소품은 끔, 큰 물체 켬 | 가까이서만 보는 물체는 LOD가 쓸모없고 가져오기만 느려진다 |
| Meshes > Light Baking | Static Lightmaps(정적 배경만) | UV2 생성 |
| glTF Embedded Texture Handling | Extract Textures | 텍스처가 바깥 이미지가 되어 크기·설정을 따로 조정 |
| Import Script | §5 | 반복 수정 자동화 |

### 왕복 확인 (모델을 바꿀 때마다)

1. 모델러가 `.glb`를 `res://models/...`에 내보낸다(같은 이름 덮어쓰기는 브리프가 허락할 때만).
2. Lead `refresh` → `IMPORT_ERRORS=0`.
3. 작업자나 QA가 확인 씬(`res://scenes/qa/model_check.tscn`)을 창 모드로 띄워 캡처하거나, 헤드리스 스크립트로 노드 트리를
   출력해 충돌 노드(`StaticBody3D`/`CollisionShape3D`), 소켓, 재질 이름이 기대와 같은지 본다.

## 3. 텍스처

- PNG(무손실 원본). 가져오기 기본은 VRAM 압축(3D) / 손실 없음(2D, 미확인 자동 판별).
- 법선 맵: Godot은 OpenGL 방향(Y+)을 쓴다. Blender도 OpenGL이라 그대로(미확인).
- 픽셀 아트 2D: 가져오기 Filter 끔(또는 프로젝트 설정 기본 텍스처 필터 Nearest).

## 4. 소리

`audio.md`와 `tools/import_audio.py`. 요약: WAV는 원본 그대로 복사하고 반복 정보는 WAV 안 `smpl` 덩어리로,
무작위 묶음은 `AudioStreamRandomizer` `.tres`로.

## 5. 반복 작업 자동화: 가져오기 스크립트

Unreal의 "헤드리스 Python 에셋 스크립트"에 해당한다. Godot에서는 가져오기 때마다 도는 `@tool` 스크립트다.

```gdscript
@tool
extends EditorScenePostImport

# Called once per import of the scene this script is assigned to.
func _post_import(scene: Node) -> Object:
	for node in scene.find_children("SOCKET_*", "Node3D"):
		node.set_meta("socket", true)
	return scene  # must return the scene
```

- 붙이는 법: `.import` 파일 `[params]`의 `import_script/path="res://src/import/prop_post_import.gd"`(미확인 키 이름; 에디터
  고급 가져오기 창 Import Script로 넣은 뒤 `.import` 파일에서 키를 확인한다).
- 규칙: 원본 데이터를 지우거나 덮어쓰지 않는다, 같은 입력이면 같은 결과(여러 번 가져와도 같은 결과), 오류는 `push_error`로
  알려 `refresh`의 `IMPORT_ERRORS`에 잡히게 한다.
- 작업자가 쓰고, Lead가 `refresh`로 돌린다(교훈 L21: 가져오기 = 에디터).
- 일괄 데이터 생성(JSON → `.tres` 여러 개)은 가져오기 스크립트가 아니라 Python으로 `.tres` 텍스트를 직접 쓴다
  (`data-driven.md` §4). 기존 파일 덮어쓰기 거부 + 두 번째 확인 단계(`--verify-only`)를 둔다.
