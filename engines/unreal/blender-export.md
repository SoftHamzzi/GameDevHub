# Blender → Unreal 내보내기 규칙

부트스트랩 4단계에서 아래 `ENGINE_EXPORT_RULES` 블록이 `core/roles/blender-modeler.md`의 엔진 내보내기 절에 붙는다
(`render.py --export-rules engines/unreal/blender-export.md`). 모델러는 매 작업 이 규칙을 받는다. 하위 에이전트는
`AGENTS.md`를 받지 못하므로(교훈 L1) 규칙은 에이전트 파일 본문에 있어야 한다. 항목 순서는 `core/art/pipeline-overview.md`
§4.2의 열 개다. 이 블록은 3D 아트를 쓰는 프로젝트에서만 설치된다.


헤드리스로 가져온 결과), EL4CTEO 팩 `export_asset.py`(설치는 `core/art/blender-setup.md`, 교훈 L14).

사람용 설명(블록에 들어가지 않음):

- **단위 두 갈래.** 예시 프로젝트에서 소품은 Blender Unit Scale 1.0에 cm 값×0.01로 모델링(1 Blender 단위 = 1 m)하고 FBX를
  `FBX_SCALE_UNITS`로 냈다. 캐릭터는 장면 `scale_length 0.01`(1 Blender 단위 = 1 cm)로 냈다. 어느 쪽이든 Unreal 쪽에서 크기가
  맞는지는 **가져온 뒤 바운드를 기획 cm와 비교**해서만 안다. 헤드리스 가져오기(Interchange)는 소품 FBX를 미터로 읽어
  `build_scale3d=100`이 필요했다(`import.md` §4). 그래서 1번 규칙은 "Blender에서 무엇을 쓰든 다시 불러온 크기가 기획 cm"이고,
  배율 보정은 엔진 작업자의 가져오기 스크립트가 한다.
- **팩 기본값을 쓰지 않는 이유.** EL4CTEO `export_asset.py`의 기본은 1 m 단위, `-Y` 앞, `//export/` 폴더다. 그대로 쓰면 크기와
  축이 틀어지고 파일이 엉뚱한 곳에 생긴다. 프리셋 `unreal`을 쓰되 크기·축·경로를 명시한다.
- **좌표계.** Blender 몸체 좌표(+X 앞, Z 위, 정면에서 보아 오른쪽이 +Y)는 `core/art/modeling-method.md`가 정한다. Unreal은 왼손
  좌표라 가져올 때 Y 부호가 뒤집힌다: 위치 (x, y, z) → (x, -y, z). 메시 모양은 엔진이 알아서 맞추지만, 숫자(소켓 위치, 뼈 회전
  표)를 손으로 옮길 때는 이 부호를 적용한다.
- **충돌 이름.** `tools/blender/check_inventory.py --engine unreal`이 6번과 같은 규칙으로 센다(`pipeline-overview.md` §4.3).
  한쪽을 바꾸면 다른 쪽도 바꾼다.

## ENGINE_EXPORT_RULES

<!-- ENGINE_EXPORT_RULES:BEGIN -->
- Target: Unreal Engine {{ENGINE_VERSION}}, FBX. Write exports under `{{SOURCE_ART_DIR}}`, never into the Unreal `Content/` folder.
- 1 Units and scale: 1 Unreal unit = 1 cm. Props: Blender Unit Scale 1.0, model at real size with design centimetres x 0.01
  (1 Blender unit = 1 m), export with `apply_scale_options="FBX_SCALE_UNITS"`. Characters: scene `unit_settings.scale_length = 0.01`
  (1 Blender unit = 1 cm), `apply_unit_scale=True`. Apply rotation and scale on every object before export. Report each part's
  bounding box in centimetres; the engine worker compares it with the imported bounds.
- 2 Axes: the asset faces +X, Z is up, the origin is on the floor. FBX `axis_forward="-Z"`, `axis_up="Y"`; skeletal meshes also
  `primary_bone_axis="Y"`, `secondary_bone_axis="X"`, armature object named `Armature`.
- 3 Format and settings: FBX via the pack exporter `export_asset.run(preset="unreal")` with scale, axes and output path set
  explicitly (its defaults of 1 m units, -Y forward and `//export/` do not apply). `mesh_smooth_type="FACE"`, triangulate,
  `use_tspace=True`, `add_leaf_bones=False`, modifiers applied, textures not embedded. One asset per file, at the world origin.
- 4 Pivots: body origin at the bottom centre; doors, lids and flaps at their hinge axis; a part mounted on another part (a handle
  on a door) at its mount point. Moving parts are separate meshes.
- 5 Names: English, PascalCase, ASCII. Static mesh `SM_<Asset>_<Part>`, skeletal mesh `SK_<Asset>`, texture `T_<Asset>_<Map>`,
  material `M_<Name>`. Material slot names stay `MI_<Token>` exactly as in the style tokens (the engine binds material instances by
  these names). No `.001` suffixes anywhere.
- 6 Collision: simple collision meshes named `UCX_<Mesh>_NN` (convex), `UBX_<Mesh>_NN` (box), `UCP_<Mesh>_NN` (capsule) or
  `USP_<Mesh>_NN` (sphere), where `<Mesh>` is the exact name of the render mesh object; each convex hull must be convex and
  closed. If the brief says the engine uses its own physics shape, export no collision meshes.
- 7 Sockets: empties named `SOCKET_<Name>` parented to the mesh become static mesh sockets named `<Name>` on import (for
  example `SOCKET_CordExit`); place them at the attach point with +X pointing the attach direction.
- 8 Skeleton: humanoid bones use the UE5 mannequin names (`root`, `pelvis`, `spine_01`..`spine_05`, `neck_01`, `head`,
  `clavicle_l/r`, `upperarm_l/r`, `lowerarm_l/r`, `hand_r`/`hand_l`, `thigh_l/r`, `calf_l/r`, `foot_l/r`, `ball_l/r`), deform
  bones only, no leaf bones. The engine worker's import check requires `pelvis` and `hand_r`.
- 9 Round-trip proof: after export, import every exported FBX into an empty scene and compare against the source: bounding box
  per part (cm), material slot names, collision and socket object names, bone names and count, triangle count. Report the
  comparison table; any difference is a failure to fix before reporting.
- 10 Import owner: the Unreal import (`Content/` assets) is done by `{{AGENT_PREFIX}}-worker` through a project import script.
  Never import into Unreal yourself and never write into `Content/`.
<!-- ENGINE_EXPORT_RULES:END -->
