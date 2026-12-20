# Godot: Blender 내보내기 규칙 (`ENGINE_EXPORT_RULES`)

`core/roles/blender-modeler.md`의 "Engine export rules" 아래에 들어가는 블록이다. 모델러 에이전트가 받으므로 영어다.
순서는 키트 엔진 공통 순서(KitArtAudio와 합의): 단위 → 축 → 형식·내보내기 설정 → 피벗 → 이름 → 충돌 → 소켓 → 뼈 →
왕복 확인 → 가져오기는 엔진 작업자 몫.

근거(실제 Godot에서 확인 안 함, 미확인): `import.md` 머리의 출처 목록, 특히
https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/model_export_considerations.html (축, 삼각형화,
변환 적용, 쉬는 자세), …/node_type_customization.html (충돌 접미사), …/available_formats.html (glTF 권장, `.blend` 직접 가져오기 조건).

내보낸 파일 검사: 키트 `tools/blender/check_inventory.py --fbx --engine godot`가 `source.fbx_dir`의 `.glb`/`.gltf`도 읽는다
(KitArtAudio 확인 2026-11-09, 상자 모델 `.glb`로 PASS). `-colonly` 같은 Godot 접미사 이름이 glTF 왕복에서 그대로 남는지는
확인하지 않았다(미확인). 첫 모델에서 아래 왕복 확인으로 본다.

## ENGINE_EXPORT_RULES

<!-- ENGINE_EXPORT_RULES:BEGIN -->
- Units and scale: Blender scene units Metric, Unit Scale 1.0; 1 Blender unit = 1 Godot unit = 1 m. Apply
  scale (Ctrl+A > All Transforms) on every exported object; object scale must read 1.0.
- Axes: author every asset in the kit body frame in the working `.blend`: +X front, Z up, +Y to the right
  seen from the front, origin at the bottom centre (the inventory `frame`; `check_inventory.py` reads `.blend`
  world coordinates as this frame). Godot is right-handed, Y up, and a model's front is Godot +Z, which is
  Blender -Y. Convert only at export, never in the saved `.blend`: in a headless run that does not save,
  rotate each root object -90 degrees about world Z around the world origin, apply rotation, then export
  (unverified on a real Godot import; the exported `.glb` itself was checked with Blender 5.2.3 on 2026-11-09:
  a part on the `.blend` +X front lands at glTF +Z, and a Blender re-import puts it at -Y):
  ```python
  import bpy, math
  from mathutils import Matrix
  R = Matrix.Rotation(-math.pi / 2, 4, "Z")  # +X front -> -Y front (glTF/Godot +Z)
  objs = [o for o in bpy.context.selected_objects]
  for o in objs:
      if o.parent is None:
          o.matrix_world = R @ o.matrix_world
  bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
  # then bpy.ops.export_scene.gltf(...) with the settings below; quit without saving
  ```
  Keep the glTF exporter's "+Y Up" on (default). Maps and terrain: Blender +Y = north in the exported file.
- Format: glTF 2.0 binary `.glb` (File > Export > glTF 2.0, Format "glTF Binary"). Exporter settings:
  Include > Limit to Selected Objects; Transform > +Y Up on; Data > Mesh > Apply Modifiers on, UVs, Normals,
  Tangents on; Data > Material > Export; Animation only when the brief asks. Add a Triangulate modifier
  (Beauty/Beauty) before export so quads and n-gons triangulate the same everywhere. Enable Backface Culling
  in each Blender material unless the part is meant to be double-sided (Godot copies the setting)
  (unverified). Do not export lights or cameras. Use `.gltf` + `.bin` + separate textures only when the
  brief asks for editable textures.
- Pivots: the object origin is the pivot Godot uses. Props: origin at the bottom centre (on the floor
  contact). Doors and lids: origin on the hinge axis. Handles and buttons: origin at the press or grab point.
- Names: file `<Category>_<Name>.glb`; objects PascalCase as in the detail inventory; material slots
  `MI_<Name>` exactly as in the style tokens (identical across engines, no `.001`).
- Collision: separate collision meshes named `<Part>-convcolonly` (convex, for anything that moves or is
  picked up) or `<Part>-colonly` (trimesh, static only), simple closed shapes, fewer than 64 faces each,
  no material. `<Part>-col` / `-convcol` keep the visible mesh and add collision; use them only if the brief
  says so. Other suffixes change node types too (`-noimp` skips an object, `-rigid`, `-navmesh`, `-occ`):
  never put a suffix on a name unless that behaviour is wanted.
- Sockets and attachment points: Empties named `SOCKET_<Name>` parented to the part they move with; in the
  `.blend` the Empty's +X axis points to the attached object's front (the export rotation turns it to -Y).
- Skeletons: export in rest pose; one Armature named `Armature`; bone names stay stable once an
  animation exists. With shape keys, enable "Export Deformation Bones Only". Do not include IK or control
  bones that do not deform.
- Round-trip proof before calling an export done: run the inventory check on the `.blend` (body frame) and on
  the export (`check_inventory.py -- <inventory.json> --fbx --engine godot`; it reads `.glb`/`.gltf` too, skips
  body-frame checks, and undoes the export rotation before comparing `dims_cm`, so the same inventory numbers
  pass in both runs), and in a fresh headless Blender import the `.glb` (`bpy.ops.import_scene.gltf`) and
  check object count, names including collision suffixes (`-colonly` survives the round trip: unverified),
  material slot names, raw dimensions within 1 mm of the inventory numbers with X and Y swapped (the export
  rotation puts inventory depth on Blender Y and width on Blender X), and that the front faces -Y; render one
  view; put the numbers in the report.
- Engine import is not yours: write exports only under `{{SOURCE_ART_DIR}}/<asset>/export/`. The
  `{{AGENT_PREFIX}}-worker` copies them into `{{GODOT_PROJECT_DIR}}/models/` and sets import options; the Lead
  runs the Godot import refresh.
<!-- ENGINE_EXPORT_RULES:END -->
