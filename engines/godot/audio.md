# Godot 소리: 가져오기와 재생

소리 흐름 전체(생성 → 후처리 → 사용자 청취·선택)는 `core/audio/audio-pipeline.md`. 후처리 `tools/audio/process_audio.py`는 엔진
무관이다. 이 문서는 사용자가 고른 WAV가 Godot에 들어가 재생되는 부분이다.

출처(실제 설치로 확인 안 함, 미확인): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_audio_samples.html,
https://docs.godotengine.org/en/stable/classes/class_audiostreamrandomizer.html,
https://docs.godotengine.org/en/stable/classes/class_audiostreamplayer3d.html.

## 1. 가져오기: `tools/import_audio.py`

```bash
python "{{TOOLS_DIR}}/godot/import_audio.py" --src {{SOURCE_AUDIO_DIR}}/<batch> --project "{{GODOT_PROJECT_DIR}}" --dest res://audio/sfx
```

하는 일:

1. `--src`의 `*.wav`(이름이 `--match` 정규식에 맞는 것, 기본 전부)를 `--dest`로 복사한다. 이미 있는 파일이 하나라도 있으면
   **아무것도 쓰지 않고** exit 1(`--replace` 또는 `GODOT_AUDIO_REPLACE=1`로만 덮어씀). 이유: 사용자가 고른 소리를 모르게 바꾸지
   않는다(Unreal `import_audio.py`의 `AUDIO_REPLACE`와 같은 규칙).
2. 16비트 PCM인지 확인한다(아니면 exit 1, "run process_audio.py first").
3. 이름이 `Loop`로 끝나는 소리(`HumLoop`, 변형이면 `HumLoop_2`의 바탕 이름)는 WAV 끝에 RIFF `smpl` 덩어리(파일 전체 앞으로 반복)를
   붙인다. Godot WAV 가져오기의 Loop Mode 기본값 "Detect From WAV"가 이것을 읽어 반복한다(미확인). `.import` 파일을 고칠 필요가
   없다. `process_audio.py`가 같은 이름 규칙으로 반복 이음새를 교차 페이드하므로 딸깍 소리 없이 반복된다.
4. 변형 묶음 `<base>_<n>.wav`(예 `Impact_1`, `Impact_2`, `Impact_3`)는 `<base>.tres`(`AudioStreamRandomizer`, 무작위·직전 반복
   없음)를 만든다. 게임은 `Impact.tres` 하나만 재생하면 매번 다른 변형이 나온다.
5. `audio_manifest.json`: 소리마다 경로, 반복 여부, 변형 묶음, 피크·RMS dBFS. 음량 조정의 출발점 자료이고 값을 정하지는 않는다.
6. Godot 가져오기는 Lead의 `godot_editor.py refresh`(또는 열린 에디터가 초점을 받을 때). 스크립트는 에디터를 건드리지 않는다.

예상 출력(가짜 프로젝트에서 실제로 돌린 것, 2026-11-09):

```
COPY DoorOpen.wav -> res://audio/sfx/DoorOpen.wav
COPY HumLoop.wav -> res://audio/sfx/HumLoop.wav [loop]
COPY Impact_1.wav -> res://audio/sfx/Impact_1.wav
...
WRITE res://audio/sfx/Impact.tres (AudioStreamRandomizer, 3 variants)
MANIFEST res://audio/sfx/audio_manifest.json
DONE sounds=5 randomizers=1 (Lead: run godot_editor.py refresh to import)
```

만들어지는 `Impact.tres`:

```ini
[gd_resource type="AudioStreamRandomizer" format=3]

[ext_resource type="AudioStream" path="res://audio/sfx/Impact_1.wav" id="1"]
[ext_resource type="AudioStream" path="res://audio/sfx/Impact_2.wav" id="2"]
[ext_resource type="AudioStream" path="res://audio/sfx/Impact_3.wav" id="3"]

[resource]
playback_mode = 0
streams_count = 3
stream_0/stream = ExtResource("1")
stream_1/stream = ExtResource("2")
stream_2/stream = ExtResource("3")
```

실패와 할 일: `refusing to overwrite` → 바꿔도 되는지 사용자에게 묻고 `--replace`. `expected 16-bit PCM` → `process_audio.py`를
거치지 않은 파일. `no .wav files ... match` → `--src` 경로나 `--match` 확인.

`.tres` 형식은 Godot 4 텍스트 리소스 문법에 맞춰 손으로 쓴 것이다. 첫 프로젝트에서 에디터가 이 파일을 열어 변형 3개를 보여 주는지
확인한다(미확인). 안 열리면 에디터에서 같은 리소스를 한 번 만들어 저장한 파일과 비교해 스크립트를 고친다.

## 2. WAV 가져오기 설정 (`.import` 파일)

| 설정 | 값 | 이유 |
|---|---|---|
| Loop Mode | Detect From WAV(기본) | `smpl` 덩어리로 정한다. 다른 값: Disabled, Forward, Ping-Pong, Backward. 시작·끝 위치는 표본 단위(끝 −1 = 파일 끝) |
| Compress Mode | 기본 Quite OK Audio(QOA) | 크기와 품질 균형. 아주 짧고 자주 나는 소리에서 문제가 들리면 PCM. IMA ADPCM은 음질이 낮다 |
| Force Mono | 3D 소리는 모노로 이미 만든다(`process_audio.py`) | 3D 위치 소리는 모노여야 방향이 맞다 |

음악·긴 환경음은 Ogg Vorbis(`.ogg`)가 작다. Ogg/MP3 가져오기 설정은 Loop와 Loop Offset(초)이다(WAV의 `smpl`은 읽지 않음).

## 3. 재생: 노드와 감쇠

| 노드 | 언제 |
|---|---|
| `AudioStreamPlayer3D` | 세계 안 위치가 있는 소리(기계, 발소리, 충돌). 거리 감쇠와 방향 |
| `AudioStreamPlayer` | 위치 없는 소리(UI, 음악) |
| `AudioStreamPlayer2D` | 2D 게임 |

`AudioStreamPlayer3D` 감쇠 설정:

- `attenuation_model`: 기본 Inverse Distance(역거리). 실내 소품은 Inverse Square Distance가 더 빨리 줄어든다. 게임 느낌이라 사용자가 듣고 고른다.
- `unit_size`: 소리가 줄기 시작하는 거리 감각(크면 멀리까지 크게).
- `max_distance`: 이 거리 밖에서는 안 들림(0 = 무제한). 성능과 혼잡을 위해 정한다.
- `max_db`, `volume_db`: 음량. **값은 데이터**(§5).
- 버스: 프로젝트의 `default_bus_layout.tres`에 `Master` 아래 `SFX`, `Music`, `UI` 버스를 두고 `bus` 속성으로 보낸다. 사용자 음량
  설정은 버스 음량으로.

반복음(기계 웅웅): 하나의 `AudioStreamPlayer3D`에 `HumLoop.wav`, `autoplay` 또는 상태에 따라 `play()`/`stop()`. 같은 물체의 사건음
(문 열림)은 **두 번째 플레이어**로 낸다. 한 플레이어에 다른 소리를 `play()`하면 반복음이 끊긴다(Unreal에서 AudioComponent 두 개로
나눈 것과 같은 이유, 미확인 Godot 세부: 한 플레이어는 한 스트림만 재생, 다중 재생은 `max_polyphony`).

## 4. 무작위·반복 방지 재생

- 변형이 있는 사건음은 §1의 `AudioStreamRandomizer` `.tres`를 스트림으로 쓴다. `playback_mode`: 0 = 무작위·직전 반복 없음(기본),
  1 = 완전 무작위, 2 = 차례대로.
- 같은 소리를 조금씩 다르게: `random_pitch`(1.0 = 없음, 예 1.05 = ±5% 범위), `random_volume_offset_db`(예 2.0). 이 값들도 감각 값이라
  사용자가 듣고 정한다. 스크립트 기본은 둘 다 효과 없음.
- 짧은 시간 겹침: `max_polyphony`(기본 1)를 2~4로 하면 같은 플레이어에서 겹쳐 난다.

## 5. 음량을 데이터로

음량·감쇠 거리·피치 범위는 조정값이다. 코드 상수로 두지 않고 Resource에 둔다(`data-driven.md`).

```gdscript
# res://src/data/sound_def.gd
class_name SoundDef
extends Resource

@export var id: StringName
@export var stream: AudioStream          # .wav or the AudioStreamRandomizer .tres
@export var volume_db: float = 0.0
@export var max_distance: float = 0.0    # 0 = engine default (no limit)
@export var bus: StringName = &"SFX"
```

`res://data/sounds.tres`(`SoundDef` 배열)를 게임이 읽어 플레이어에 적용한다. 사용자가 인스펙터에서 듣고 고친다.
`audio_manifest.json`의 피크·RMS는 소리끼리 크기 차이를 볼 때 참고만 한다.

## 6. 네트워크

소리는 표현이다. 서버는 사건(`play_sound(id, position)`, `@rpc("authority", "call_local", "unreliable")`)이나 상태(`is_running`)만
보낸다. 각 클라이언트가 자기 플레이어로 재생한다. 반복음은 동기화된 상태에서 켜고 끈다(늦게 들어온 플레이어도 듣게).

## 7. 시험

- 자동 시험(2단계, 정상 경로): 사건이 나면 해당 플레이어가 `playing`이 되는지, 상태가 꺼지면 반복음이 멈추는지.
- 소리 크기·느낌: 숫자 단언 없음. 확인표에 "사람 확인 필요".
