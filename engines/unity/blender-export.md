# Blender → Unity 내보내기 규칙

부트스트랩 4단계에서 아래 `ENGINE_EXPORT_RULES` 블록이 `core/roles/blender-modeler.md`의 엔진 내보내기 절에 붙는다
(`blender-modeler`가 매 작업 읽는다). 순서는 `core/art/`·`tools/blender/` 작성자와 맞춘 열 항목이다: 단위·크기, 축, 형식과
내보내기 설정, 피벗, 이름, 충돌 이름, 소켓, 뼈대 이름, 왕복 확인, 가져오기 담당.

출처:
- EL4CTEO Blender 팩 `blender-export-pipelines` 스킬: `scripts/export_asset.py` 프리셋 `unity` =
  `apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y"`, `unity_skeletal` = 같은 값에
  `bake_space_transform=False`; `references/unity.md` (Smoothing Face, 삼각화, leaf bone 끔, deform bone만). 팩 설치는
  `core/art/blender-setup.md`(복사 설치, 교훈 L14).
- 팩 `blender-character-rigging`: `rig_check.py --profile unity`(Humanoid 매핑 확인).
- Blender 5.2 FBX 문서 https://docs.blender.org/manual/en/latest/files/import_export/fbx_legacy.html (Forward/Up, Apply Transform은
  실험적이며 뼈대에서 깨진다).
- Unity FBX Importer 문서 https://docs.unity.com/en-us/engine/6000.3/manual/assets-and-media/asset-types/models/importing/fbximporter-model.md
- 충돌 이름 `_Collider`와 후처리기는 KitArtAudio와 합의(2026-11-08). Unity 볼록 MeshCollider 255 삼각형 한계(미확인: PhysX 문서 기준).

Unity에서 실제로 왕복해 보지 않았다(미확인). 첫 모델에서 `import.md` 6절의 확인을 하고 이 블록의 `(unverified)`를 지운다.

## ENGINE_EXPORT_RULES

<!-- ENGINE_EXPORT_RULES:BEGIN -->
- Target: Unity {{ENGINE_VERSION}}, FBX. The import is done by `{{AGENT_PREFIX}}-worker`; your job ends with the FBX in
  `{{SOURCE_ART_DIR}}`.
- 1 Units and scale: model in meters at real size (1 Blender unit = 1 m = 1 Unity unit). Apply rotation and scale
  on every exported object (scale 1,1,1) before export. Unity physics assumes 1 unit = 1 m.
- 2 Axes: author every asset in the kit body frame in the working `.blend`: +X front, Z up, +Y to the right seen
  from the front, origin at the bottom centre (the inventory `frame`; `check_inventory.py` reads `.blend` world
  coordinates as this frame). Unity is Y-up and a model's front is Unity +Z, which the FBX conversion below
  (Forward `-Z`, Up `Y`) gives to Blender -Y. Convert only at export, never in the saved `.blend`: in the same
  headless run, before the exporter, rotate each root object -90 degrees about world Z around the world origin
  and apply rotation (`R = Matrix.Rotation(-math.pi / 2, 4, "Z")`; `o.matrix_world = R @ o.matrix_world` for
  every selected object without a parent; `bpy.ops.object.transform_apply(location=False, rotation=True,
  scale=False)`), e.g. `blender -b <file>.blend --python <rotate>.py --python export_asset.py -- --preset unity`,
  and do not save. Static meshes use Apply Transform (`bake_space_transform=True`) so they arrive with rotation
  (0,0,0) and scale 1; never use it with armatures (Unity's Bake Axis Conversion handles skeletal roots). All of
  this is unverified on a real Unity import: on the first asset, the worker confirms in Unity that the front
  faces +Z and reports it.
- 3 Format and settings: run the pack exporter `export_asset.py -- --preset unity` for static meshes and
  `--preset unity_skeletal` for skinned meshes (both: `apply_scale_options=FBX_SCALE_ALL`, forward `-Z`, up `Y`,
  smoothing Face, triangulated, no leaf bones, deform bones only, textures not embedded). One asset per file,
  `--batch` for several, each at the world origin.
- 4 Pivots: the object origin is the pivot Unity uses. Floor props: bottom center. Wall props: back center.
  Doors and lids: on the hinge axis. Modular kit pieces: the kit corner on the grid.
- 5 Names: files and meshes `SM_<Name>` (static) and `SK_<Name>` (skinned); material slots `MI_<Name>`, identical
  to the slot names used for every engine, because Unity remaps them by name to `MI_<Name>` materials. LODs
  `<Name>_LOD0`, `_LOD1`, `_LOD2`. ASCII only, no spaces.
- 6 Collision: separate simple meshes (boxes or convex hulls) named `<part>_Collider` or `<part>_Collider_NN`
  (NN = 01, 02, ...), parented under the asset root, at most 255 triangles each (Unity convex MeshCollider
  limit). On import they become convex MeshColliders and stop rendering (`ColliderNamingPostprocessor.cs`).
  Never rely on the render mesh as collision.
- 7 Sockets: attachment points are empties named `SOCKET_<Name>` (e.g. `SOCKET_Hand_R`), parented under the asset
  root, with the empty's axes as the attach orientation: in the `.blend` +X forward and +Z up, which the export
  rotation and FBX conversion turn into Unity +Z forward, +Y up (unverified). They survive because the import
  keeps Preserve Hierarchy on.
- 8 Skeleton: Humanoid characters follow the Unity Humanoid map (Hips, Spine, Chest, Neck, Head, arms, legs);
  check with `rig_check.py -- --armature <rig> --profile unity` and fix every unmapped required bone. Bind pose
  T-pose. Root motion on a `root` bone above Hips. Animation clips one FBX per clip named `<Rig>@<Clip>.fbx`, or all
  actions in one file.
- 9 Round trip: after export, run `check_inventory.py` on the `.blend` (body frame) and `--fbx --engine unity` on
  the export (it undoes the export rotation before comparing `dims_cm`, so the same inventory numbers pass in both
  runs), re-import the FBX into an empty Blender scene and confirm the world-space size matches the plan within
  1 cm with X and Y swapped by the export rotation (Blender's `Dimensions` panel does not show this: the FBX import
  puts a 90-degree X rotation on each object, so it lists width, height, depth; Blender 5.2.3 run 2026-11-09), the
  front faces Blender -Y, every object has scale 1, armature scale is 1 (not 100), and the
  collider and socket objects are present. Report the numbers. The engine-side check (size against a 2 m
  capsule) is QA's.
- 10 Import owner: never copy files into the Unity project's `Assets/`; `{{AGENT_PREFIX}}-worker` imports.
<!-- ENGINE_EXPORT_RULES:END -->
