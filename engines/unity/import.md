# Unity로 모델 가져오기

Blender에서 만든 모델을 Unity에 넣는 절차다. 내보내기 쪽 규칙(축, 크기, 이름)은 [blender-export.md](blender-export.md)이고,
이 문서는 Unity 쪽 설정과 확인이다. **가져오기는 `{{AGENT_PREFIX}}-worker`가 한다.** 모델러(`blender-modeler`)는 FBX를
`{{SOURCE_ART_DIR}}`의 내보내기 폴더에 두는 데서 끝난다(가져오기 담당을 한 명으로 정해 두면 설정이 섞이지 않는다).

출처: FBX Importer Model 탭(6000.3)
https://docs.unity.com/en-us/engine/6000.3/manual/assets-and-media/asset-types/models/importing/fbximporter-model.md ,
EL4CTEO Blender 팩 `blender-export-pipelines/references/unity.md` (설치 방법은 키트 `core/art/blender-setup.md`).
Unity에서 실제로 가져와 보지 않았다(미확인).

## 1. 폴더와 이름

| 무엇 | 위치 | 이름 |
|---|---|---|
| Blender 원본, 내보낸 FBX(LFS) | `{{SOURCE_ART_DIR}}/<Kind>/<Name>/` | `SM_<Name>.fbx`, 뼈대 있으면 `SK_<Name>.fbx` |
| Unity로 가져온 모델 | `Assets/Art/<Kind>/<Name>/` | 같은 파일 이름 |
| 재질 | `Assets/Art/Materials/` | `MI_<Name>` (Blender 재질 슬롯 이름과 같게. Unreal과 같은 이름) |
| 텍스처 | `Assets/Art/<Kind>/<Name>/Textures/` | `T_<Name>_<Map>` (`BaseMap`, `Normal`, `MetallicSmoothness`) |
| 프리팹 | `Assets/Prefabs/<Kind>/` | `PF_<Name>` |

`Assets/Art/`는 `ColliderNamingPostprocessor.cs`가 보는 폴더다(코드의 `ArtRoot`). 바꾸면 둘 다 바꾼다.

## 2. 가져오는 순서 (worker)

1. FBX를 `Assets/Art/<Kind>/<Name>/`에 복사한다(덮어쓸 때는 같은 이름으로 덮어쓴다: `.meta`의 GUID가 유지돼야 프리팹·씬 참조가 산다).
   `.meta`는 만들지 않는다.
2. 보고에 "not built: 새 모델 가져오기 필요"라고 적는다. Lead의 다음 `{{LEAD_BUILD_CMD}}`(에셋 새로 고침 포함)가 가져온다.
3. 처음 가져올 때 `ColliderNamingPostprocessor.cs`가 Preserve Hierarchy를 켜고, `_Collider` 메시를 볼록 MeshCollider로 바꾼다.
4. 가져오기 설정(아래 3절)은 FBX의 `.meta` 안 `ModelImporter` 값으로 저장된다. 기본값과 다른 값이 필요하면 worker는 바꿀 값을
   보고에 적는다. Lead가 사용자에게 Inspector에서 바꿔 달라고 하거나, 후처리기(`OnPreprocessModel`)의 기본값을 바꾸는
   worker 브리핑을 낸다. `.meta`를 손으로 고치지 않는다(GUID가 같은 파일에 있다).

## 3. Model 탭 설정 (기본값과 이유)

| 설정 | 값 | 이유 |
|---|---|---|
| Scale Factor | 1 | Blender에서 `--preset unity`(FBX All 스케일 적용)로 내보내면 1 단위 = 1 m로 들어온다. Unity 물리는 1 단위 = 1 m를 기대한다 |
| Convert Units | 켬 | FBX 파일 단위(cm)를 Unity 단위(m)로 바꾼다 |
| Bake Axis Conversion | 정적 메시는 끔, 뼈대 메시에서 루트가 X -90°로 들어오면 켬 | 정적 메시는 Blender에서 Apply Transform으로 이미 처리. 뼈대에는 Apply Transform을 못 쓴다 |
| Preserve Hierarchy | 켬(후처리기가 처음에 켬) | `SOCKET_` 빈 오브젝트와 `_Collider` 자식이 사라지지 않게 |
| Import BlendShapes | 모양 키가 있을 때만 | |
| Generate Colliders | 끔 | 렌더 메시를 충돌로 쓰지 않는다. 충돌은 `_Collider` 메시로(4절) |
| Read/Write | 끔 | 런타임에 메시를 읽는 코드가 없으면 메모리만 쓴다 |
| Normals | Import | Blender의 매끄러움(Face)을 그대로 |
| Tangents | Import 또는 Calculate Mikktspace | 노멀 맵과 같은 기준 |
| Materials 탭 | Location은 기본값 그대로, 그다음 **Search and Remap**(Naming: 모델의 재질 이름, Search: 프로젝트 전체) | 슬롯 `MI_X`가 프로젝트의 `MI_X` 재질에 붙는다(미확인: 메뉴 이름) |
| 텍스처 포함 | 하지 않음(Blender `embed_textures=False`) | 텍스처는 따로 가져와 압축 설정을 관리 |

LOD: 메시 이름을 `<Name>_LOD0`, `_LOD1`, `_LOD2`로 하면 Unity가 LOD Group을 만든다(팩 `unity.md`, 미확인).

## 4. 충돌(collider) 규칙

- Blender에서 `<part>_Collider` 또는 `<part>_Collider_NN` 이름의 단순한 메시(상자·볼록 껍질)를 만든다.
- 가져올 때 `ColliderNamingPostprocessor.cs`가 그 자식 Transform에 `MeshCollider`(convex)를 붙이고 `MeshRenderer`·`MeshFilter`를 지운다.
- 볼록 MeshCollider는 삼각형 255개 이하다(PhysX 한계). 넘으면 후처리기가 콘솔에 오류(`[Kit] ... has N triangles`)를 낸다:
  모델러에게 단순화를 요청한다.
- 움직이는 물체에 렌더 메시를 충돌로 쓰지 않는다(볼록이 아니면 Rigidbody와 못 쓴다).

## 5. 소켓(붙이는 자리)

- Blender의 빈 오브젝트 `SOCKET_<Name>`이 Unity에서 같은 이름의 자식 Transform이 된다(Preserve Hierarchy 켬).
- 코드는 이름이 아니라 **직렬화된 참조**(`[SerializeField] Transform handSocket`)로 소켓을 잡는다. 프리팹에서 한 번 연결한다.
  이름으로 찾는 코드(`transform.Find("SOCKET_Hand")`)는 이름이 바뀌면 조용히 깨진다.

## 6. 왕복 확인(round-trip)

모델러가 Blender에서 내보낸 뒤 다시 가져와 크기를 확인하는 것(`blender-export.md` 9번)과 별개로, Unity 쪽은 QA가 확인한다:

1. 빈 씬에 기본 Capsule(높이 2 m)과 새 모델을 나란히 둔다.
2. 모델의 Renderer.bounds.size가 계획의 치수와 1 cm 안에서 같은지 `unity command script eval`로 읽는다.
3. 회전이 (0,0,0)이고 위가 +Y인지, 소켓·콜라이더 자식이 있는지 본다.
4. 결과를 확인표에. 모양이 보기 좋은지는 `사람 확인 필요`.

## 7. 텍스처

| 맵 | Texture Type | sRGB | 압축(기본 플랫폼) | 이유 |
|---|---|---|---|---|
| `T_<Name>_BaseMap` | Default | 켬 | 기본(Normal Quality) | 색 맵만 감마 공간 |
| `T_<Name>_Normal` | Normal map | 해당 없음 | 기본 | Normal map으로 두지 않으면 셰이더가 잘못 읽는다 |
| `T_<Name>_MetallicSmoothness` | Default | **끔** | 기본 | 데이터 맵. URP Lit은 금속도를 R, 매끄러움을 A에서 읽는다(미확인: 셰이더 설정) |

- 크기는 2의 거듭제곱(512, 1024, 2048). Max Size는 대상 기기(`{{PERF_TARGET}}`)에 맞게 Lead가 정한다.
- 이 설정을 자동으로 하려면 `AudioImportPostprocessor.cs`와 같은 방식의 `OnPreprocessTexture` 후처리기를 만든다(이름 접미사
  `_Normal`로 판정). 지금 키트에는 없다: 첫 프로젝트에서 텍스처가 열 개를 넘으면 worker에게 맡긴다.

## 8. 소리

소리 가져오기는 [audio.md](audio.md)(`import_audio.py` + `AudioImportPostprocessor.cs`).

## 9. 헤드리스 에셋 스크립트 패턴

사람이 Inspector에서 반복하는 일(프리팹 만들기, 에셋 대량 생성, 설정 일괄 변경)은 Editor 스크립트로 만든다.

- 위치: `Assets/Editor/<Area>/`(Editor 폴더 코드는 플레이어 빌드에 들어가지 않는다). 메서드는 `public static`.
- 진입점 둘을 같은 메서드에 단다: 메뉴(`[MenuItem("Tools/{{GAME_NAMESPACE}}/Make Item Prefabs")]`, 사람용)와 명령줄.
- 실행(Lead): 에디터가 열려 있으면 `unity command script eval "MyGame.EditorTools.ItemPrefabMaker.Run(); return 0;" --project-path P`
  (QA도 읽기 확인용으로는 쓴다). 에디터가 닫혀 있으면 `"{{UNITY_EXE}}" -batchmode -quit -projectPath P -executeMethod
  MyGame.EditorTools.ItemPrefabMaker.Run -logFile Logs/QA/headless.log`. 실패는 예외를 던지거나 `EditorApplication.Exit(1)`(종료 코드로 판정).
- 에셋을 바꾼 뒤 `AssetDatabase.SaveAssets()`를 부른다. 만든 에셋은 GUID가 새로 생기므로 `.meta`와 함께 커밋한다.
- 같은 입력에 두 번 돌려도 결과가 같게(이미 있으면 덮어쓰지 말고 값만 맞추기) 만든다. 재실행이 안전해야 Lead가 부담 없이 돌린다.
- 출처: `-executeMethod`, `-batchmode`, `-quit` https://docs.unity3d.com/6000.3/Documentation/Manual/EditorCommandLineArguments.html (미확인).

## 10. 확인 상태

| 항목 | 상태 |
|---|---|
| Model 탭 설정 이름과 뜻 | Unity 6.3 문서로 확인, 실제 Inspector에서 미확인 |
| `ColliderNamingPostprocessor.cs` | 문서 API로 작성, 컴파일·동작 미확인 |
| Search and Remap 동작 | 미확인 |
