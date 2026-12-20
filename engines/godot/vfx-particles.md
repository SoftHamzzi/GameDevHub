# Godot VFX: 파티클 파이프라인

아트 문서 층(`core/art/art-direction-guide.md`)에서 VFX가 들어갈 자리의 Godot 판이다. Unreal의 Niagara 문서에 해당한다.
출처: https://docs.godotengine.org/en/stable/tutorials/3d/particles/index.html 와 그 하위 문서(process material, subemitters,
attractors, collision, trails), https://docs.godotengine.org/en/stable/classes/class_gpuparticles3d.html . 실제 설치로 돌려 보지
않아 전부 미확인.

## 1. 구성 요소

| 부분 | Godot | 하는 일 |
|---|---|---|
| 방출기 | `GPUParticles3D` (2D: `GPUParticles2D`) | 개수(`amount`), 수명(`lifetime`), 한 번만(`one_shot`), 한꺼번에(`explosiveness`), 미리 돌리기(`preprocess`), 좌표계(`local_coords`) |
| 동작 | `ParticleProcessMaterial`(`process_material`) | 방출 모양, 방향·퍼짐, 초기 속도, 중력, 감쇠, 크기·색 곡선(`scale_curve`, `color_ramp`), 회전, 애니메이션 프레임 |
| 그리기 | `draw_pass_1` = 메시(보통 `QuadMesh`) + 재질 | 재질은 `StandardMaterial3D`: Billboard Mode "Particle Billboard", Transparency Alpha 또는 Additive(Blend Mode Add), Vertex Color Use As Albedo(색 곡선을 받으려면) |
| 하위 방출 | `sub_emitter` | 터질 때·충돌할 때 다른 방출기 실행 |
| 장 | `GPUParticlesAttractor3D`, `GPUParticlesCollision3D` | 끌어당김, 바닥 충돌 |
| 대체 | `CPUParticles3D` | Compatibility 렌더러나 아주 적은 개수. 에디터 메뉴 "Convert to CPUParticles3D"로 변환 |

## 2. 만드는 순서

1. **문서 먼저**: 아트 문서의 VFX 표에 이름, 쓰이는 순간(게임 사건), 길이(초), 색, 크기(m), 개수 상한을 적는다. 숫자의
   결정은 사용자 몫(초안 / 확정 / 미정).
2. **텍스처**: 연기·불꽃 같은 낱장 또는 프레임 묶음(flipbook) PNG를 `res://vfx/textures/`. 프레임 묶음이면 재질
   Particles Anim(`particles_anim_h_frames`, `v_frames`)과 process material의 Animation 속도를 맞춘다. 원본(Blender 렌더,
   생성 그림)은 `{{SOURCE_ART_DIR}}/vfx/`.
3. **장면 하나에 효과 하나**: `res://vfx/<Name>.tscn`, 뿌리 `GPUParticles3D`(여러 층이면 `Node3D` 아래 여러 방출기).
   process material과 재질은 그 장면 안 하위 리소스로 두거나, 여러 효과가 함께 쓰면 `.tres`로 뺀다.
4. **한 번만 나는 효과**: `one_shot = true`, `emitting = false`로 저장, 게임 코드가 `restart()`(또는 `emitting = true`). 끝나면
   `finished` 신호로 숨기거나 풀(pool)에 돌린다. 매번 `instantiate()`하면 첫 프레임에 셰이더 컴파일 끊김이 날 수 있다(미확인):
   자주 쓰는 효과는 장면 시작 때 하나씩 만들어 두고 다시 쓴다.
5. **보이는 상자**: `visibility_aabb`가 효과를 다 덮어야 한다. 작으면 카메라가 상자를 벗어날 때 효과가 사라진다. 에디터
   메뉴 "Generate Visibility AABB"(미확인 이름)로 만든 뒤 조금 키운다.

## 3. 네트워크와 데이터

- VFX는 표현이다. 서버는 "무슨 일이 어디서 일어났다"만 보낸다(예 `@rpc("authority", "call_local", "unreliable")`
  `play_effect(effect_id: StringName, position: Vector3)`). 클라이언트가 그 자리에서 효과를 재생한다. 파티클 상태를 동기화하지
  않는다(무겁고 의미 없음).
- 효과 이름 → 장면 경로 표는 데이터 Resource(`data-driven.md`)로 둔다. 게임 규칙 값(피해량 등)은 VFX에 넣지 않는다.
- 늦게 들어온 플레이어는 지난 효과를 못 본다(RPC는 기록되지 않는다). 계속 보여야 하는 것(불타는 기계)은 동기화된 상태
  (`is_burning`)에서 클라이언트가 켜고 끈다.

## 4. 성능 확인

- 측정: 게임 실행 `--print-fps`, 디버거 Monitors(드로 콜, 정점), 효과를 켠 상태와 끈 상태 비교. 목표는
  `{{PERF_TARGET}}`(프로젝트 값).
- 줄이는 순서: `amount` → 화면을 덮는 반투명 겹침(overdraw: 큰 쿼드 여러 장) → `fixed_fps`(기본 30, 낮추면 덜 계산) →
  `draw_order`, 그림자 끄기(`cast_shadow = off`).
- 시험: VFX에는 숫자 단언 없음(느낌, "사람 확인 필요"). 자동 시험은 "사건이 났을 때 효과 노드가 `emitting`이 됐다" 정도의
  정상 경로만(시험 2단계).

## 5. 끝까지 해 보는 예: 판매 때 동전 터짐 `CoinBurst`

전부 **미확인**: 실제 Godot에서 열거나 돌리지 않았다. 속성 이름은 Godot 4 클래스 문서 기준이다. 처음 따라 할 때 에디터가
파일을 다시 저장하며 바꾼 곳(예: `uid`, 속성 순서)은 그대로 두고, 이름이 틀린 곳은 이 절에 고쳐 적는다. 아래 숫자(개수, 수명,
속도, 크기)는 모양을 보이는 **예시 값**이다. 실제 값은 아트 문서의 VFX 표에서 사용자가 정한다.

### 5.1 효과 장면 `{{GODOT_PROJECT_DIR}}/vfx/CoinBurst.tscn`

```ini
[gd_scene load_steps=4 format=3]

[sub_resource type="ParticleProcessMaterial" id="ParticleProcessMaterial_burst"]
direction = Vector3(0, 1, 0)
spread = 35.0
initial_velocity_min = 2.0
initial_velocity_max = 3.5
gravity = Vector3(0, -9.8, 0)
scale_min = 0.6
scale_max = 1.0

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_burst"]
transparency = 1
shading_mode = 0
vertex_color_use_as_albedo = true
billboard_mode = 3
albedo_color = Color(1, 0.85, 0.3, 1)

[sub_resource type="QuadMesh" id="QuadMesh_burst"]
material = SubResource("StandardMaterial3D_burst")
size = Vector2(0.1, 0.1)

[node name="CoinBurst" type="GPUParticles3D"]
emitting = false
amount = 24
lifetime = 0.6
one_shot = true
explosiveness = 1.0
visibility_aabb = AABB(-1, -0.5, -1, 2, 2.5, 2)
process_material = SubResource("ParticleProcessMaterial_burst")
draw_pass_1 = SubResource("QuadMesh_burst")
```

- `transparency = 1` Alpha, `shading_mode = 0` Unshaded, `billboard_mode = 3` Particle Billboard(열거 값, 미확인).
- `load_steps` = 하위 리소스 3 + 1. 손으로 리소스를 더하거나 빼면 같이 고친다(1절 표, `agent-blocks.md` 작업자 블록).
- 확인: `python "{{TOOLS_DIR}}/godot/godot_check.py" ...`은 스크립트만 본다. 장면은 에디터에서 한 번 열어 오류가 없는지 Lead가
  본다(에디터가 다시 저장해 `uid`를 붙이면 그 변경도 커밋).

### 5.2 효과 표 `.tres`

`{{GODOT_PROJECT_DIR}}/vfx/vfx_table.gd`:

```gdscript
class_name VfxTable
extends Resource

## Effect id -> scene. Presentation data only; no game rule values here.
@export var scenes: Dictionary = {}
```

`{{GODOT_PROJECT_DIR}}/vfx/vfx_table.tres`:

```ini
[gd_resource type="Resource" script_class="VfxTable" load_steps=3 format=3]

[ext_resource type="Script" path="res://vfx/vfx_table.gd" id="1_table"]
[ext_resource type="PackedScene" path="res://vfx/CoinBurst.tscn" id="2_burst"]

[resource]
script = ExtResource("1_table")
scenes = {
&"coin_burst": ExtResource("2_burst")
}
```

### 5.3 재생 코드 `{{GODOT_PROJECT_DIR}}/vfx/vfx_player.gd`

```gdscript
extends Node3D
## Plays effects where the server says an event happened. Presentation only.

@export var table: VfxTable
var _pool: Dictionary = {}  # StringName -> GPUParticles3D, one per effect, reused


func _ready() -> void:
	for id in table.scenes:
		var fx: GPUParticles3D = table.scenes[id].instantiate()
		add_child(fx)
		_pool[id] = fx


## Server side: call after the server decided the event (for example a sale).
func announce(effect_id: StringName, at: Vector3) -> void:
	if multiplayer.is_server():
		play_effect.rpc(effect_id, at)


@rpc("authority", "call_local", "unreliable")
func play_effect(effect_id: StringName, at: Vector3) -> void:
	var fx: GPUParticles3D = _pool.get(effect_id)
	if fx == null:
		push_warning("unknown effect %s" % effect_id)
		return
	fx.global_position = at
	fx.restart()
```

- 메인 장면에 `Node3D` `VfxPlayer`를 두고 이 스크립트와 `table = vfx_table.tres`를 넣는다. 서버 쪽 상점 코드가 판매를 정한 뒤
  `$VfxPlayer.announce(&"coin_burst", position)`.
- 미리 만들어 두고 `restart()`로 다시 쓰므로 첫 재생의 셰이더 컴파일 끊김을 줄인다(2절 4번, 미확인).

### 5.4 시험과 화면 캡처 (QA)

- 자동 시험(정상 경로만, gdUnit4): `play_effect(&"coin_burst", Vector3.ZERO)`를 부른 뒤 그 방출기의 `emitting`이 `true`인지.
  개수·모양은 단언하지 않는다.
- 캡처: 헤드리스 실행은 그림을 그리지 않으므로(더미 렌더러) 창 모드 인스턴스에서 찍는다. 시나리오 스크립트가 효과를 부른
  뒤 0.2초 기다려 기록 폴더에 저장한다:

```gdscript
func _capture_coin_burst(record_dir: String) -> void:
	$VfxPlayer.play_effect(&"coin_burst", Vector3(0, 1, 0))
	await get_tree().create_timer(0.2).timeout
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(record_dir.path_join("vfx_coin_burst.png"))
```

  실행: `python "{{TOOLS_DIR}}/godot/run_instances.py" --godot "{{GODOT_EXE}}" --project "{{GODOT_PROJECT_DIR}}" --count 1
  --duration 10 --scenario VfxCoinBurst`(`--headless-server` 없이). 그림은 `--record-dir` 아래 `vfx_coin_burst.png`.
- 확인표: 효과가 났는가 = 자동(시험 이름, 그림 경로), 보기 좋은가 = `사람 확인 필요`.
