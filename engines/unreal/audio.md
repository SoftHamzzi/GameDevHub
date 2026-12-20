# Unreal 소리: 가져오기, 감쇠, 음량, 재생

소리를 만드는 쪽(agent-audio 설치, 생성 표, 후처리, 사용자 청취)은 `core/audio/audio-pipeline.md`가 원본이다. 흐름만 다시 적으면:
Lead가 agent-audio로 만든다 → 원본 WAV는 `Content/` 밖 `{{SOURCE_AUDIO_DIR}}`에 → 사용자가 듣고 고른다 → **여기부터 이 문서**:
엔진 작업자가 쓴 스크립트로 가져오고, 데이터 에셋에 연결하고, 코드가 데이터만 읽어 재생한다.

원본을 `Content/` 밖에 두는 이유: `Content/` 안의 WAV는 에디터가 자동으로 가져오려 하고(설정에 따라), 고르기 전 후보까지
에셋이 된다.

## 1. 가져오기 (`tools/import_audio.py`)

키트 스크립트. 설치 6단계에서 `{{TOOLS_DIR}}/import_audio.py`로 복사한다. 설정은 환경 변수:

| 변수 | 필수 | 뜻 | 기본 |
|---|---|---|---|
| `AUDIO_SOURCE` | 예 | WAV 폴더(프로젝트 기준 상대 또는 절대) | |
| `AUDIO_DEST` | 예 | 대상 콘텐츠 폴더 | 예 `/Game/Audio` |
| `AUDIO_MATCH` | | 파일 이름(확장자 뺀) 전체 일치 정규식 | 전부 |
| `AUDIO_PREFIX` | | 에셋 이름 앞머리 | `SW_` |
| `AUDIO_LOOP_SUFFIX` | | 이름이 이것으로 끝나면 `bLooping=True` | `Loop` |
| `AUDIO_REPLACE` | | `1`이면 있는 에셋을 덮어씀 | 덮지 않음 |

Lead가 에디터를 닫고 실행:

```bash
AUDIO_SOURCE={{SOURCE_AUDIO_DIR}}/M6 AUDIO_DEST=/Game/M6/Audio \
"{{UE_ROOT}}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" \
  -run=pythonscript -script="{{PROJECT_ROOT}}/{{TOOLS_DIR}}/import_audio.py" -unattended -nop4 -nosplash
```

- 기대: 로그에 `audio imported: <N> -> /Game/M6/Audio`. N이 고른 WAV 수와 같은지 본다.
- `already exists (set AUDIO_REPLACE=1 to overwrite): ...` → 가져오기 전에 멈춘 것이다(하나도 안 바뀜). 다시 가져올 생각이면
  `AUDIO_REPLACE=1`. 사람이 에디터에서 그 에셋을 고쳤으면 덮기 전에 묻는다.
- `no WAV in ... matches ...` → `AUDIO_MATCH` 또는 폴더 확인.
- 루프 이름 규칙(`<Id>Loop`)은 생성 표에서 정한다. 이름이 루프 여부의 단일 원본이다.
- 키트에서 시험한 결과(가짜 `unreal` 모듈, 2026-11-08): WAV 3개 → 3개 가져옴, `Fridge_HumLoop`만 루프; 다시 돌리면 3개
  모두 이름을 대고 거부; `AUDIO_REPLACE=1 AUDIO_MATCH=Fridge_.*` → 2개.

## 2. 감쇠(거리) 에셋

공용 감쇠 에셋 하나를 스크립트로 만들고 숫자는 JSON에서 읽는다:

```python
asset = create("ATT_GameSfx", "/Game/Audio", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
s = asset.get_editor_property("Attenuation")
s.set_editor_property("bAttenuate", True)
s.set_editor_property("bSpatialize", True)
s.set_editor_property("DistanceAlgorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
s.set_editor_property("AttenuationShape", unreal.AttenuationShape.SPHERE)
s.set_editor_property("AttenuationShapeExtents", unreal.Vector(data["inner_radius_cm"], 0, 0))
s.set_editor_property("FalloffDistance", data["falloff_distance_cm"])
asset.set_editor_property("Attenuation", s)
```

반지름과 감쇠 거리는 설계(또는 사용자가 들어 보고 정한 값)다. 에이전트가 정하지 않는다. 화면 밖 알림처럼 거리와 무관한
소리(2D)는 감쇠 없이 재생한다.

## 3. 음량 맞추기

생성한 소리는 크기가 제각각이다. 두 단계 중 하나 이상:

1. **후처리 단계에서 크기 맞춤**(권장): `core/audio/audio-pipeline.md`의 라우드니스 정규화(예시 프로젝트에서 M6: 한 번 소리 −16 LUFS,
   루프 −22 LUFS).
2. **에셋 음량 값**: WAV의 최고치와 RMS에서 배율을 계산해 데이터 에셋의 `Volume`에 넣는다(예시 프로젝트에서 M3b
   `generate_assets.py:89-98`):
   `gain = min(target_peak / peak, target_rms / rms, max_gain)`, 소수 둘째 자리. 목표값 세 개는 JSON. 16비트 PCM만(아니면 멈춤).

음량은 코드에 쓰지 않는다. 데이터 에셋 항목(소리 + 음량 + 감쇠)으로 두고 코드는 읽기만 한다(`data-driven.md`, 예
`UVendFxConfig::Entries`). 최종 크기의 "적당함"은 사람 확인 필요.

## 4. 재생 규칙

- **전용 서버는 소리를 내지 않는다:** 재생 함수 처음에 `if (GetNetMode() == NM_DedicatedServer) return;`(리슨 서버의 호스트는
  플레이어이므로 낸다).
- **게임 상태를 바꾸지 않는다:** 소리는 표시다. 소리가 끝났는지로 게임 규칙을 정하지 않는다.
- **이벤트 소리**(문 닫힘, 부서짐): 서버가 판단한 사건을 `Multicast_` RPC(자주 나면 `Unreliable`)로 알리고, 각 클라이언트가
  `UGameplayStatics::PlaySoundAtLocation(World, Sound, Location, Volume, Pitch, 0.f, Attenuation)`.
- **상태 소리**(냉장고 웅웅, 켜짐 동안): 복제된 상태 변수의 `OnRep_`에서 `UAudioComponent`를 켜고 끈다. 늦게 들어온 플레이어도
  상태로 맞는 소리를 듣는다.
- **잘림:** 들리는 거리 밖 소리는 엔진이 재생하지 않거나 끊는다(가상화). 다음 소리 시각을 "소리가 끝났다" 알림에 걸면 사슬이
  끊긴다. 시각은 월드 시간으로 잰다(아래).

## 5. 이어지는 무작위 소리 사슬 (같은 것 연속 금지)

부스럭거림처럼 짧은 소리 여러 개를 끊김 없이, 같은 것을 두 번 연속 내지 않고 이어 붙이는 방법(예시 프로젝트에서
`Tower/GameTrashCan.cpp:215-244`):

1. 목소리 두 개: `UAudioComponent` A, B를 번갈아 쓴다. 끝나 가는 소리의 꼬리는 다른 목소리에서 계속 울린다.
2. 고르기: 마지막 것을 뺀 나머지 중에서 뽑는다. `Pick = RandRange(0, Count - 2)`, `if (Pick >= Last) ++Pick`(Count > 1일 때).
3. 매번 피치(`RandRange(Pitch.X, Pitch.Y)`)와 음량(dB 범위 → `Pow(10, dB/20)` 배율)을 조금씩 바꾼다. 범위는 데이터.
4. 다음 시작 시각 = 지금 월드 시간 + `max(0, 길이 − 겹침초) / 피치`. 피치가 높으면 소리가 짧아지므로 나눈다. Tick에서 그 시각이
   되면 다음 것을 재생한다. 소리가 거리 밖이라 잘려도 사슬은 시각대로 이어진다.
5. 멈출 때는 두 목소리 모두 `FadeOut(fade초, 0)`.
6. 소리 목록은 `TSoftObjectPtr<USoundBase>` 배열(데이터), 재생할 때 `LoadSynchronous()`.

## 6. 확인표 증거

- 가져오기: `audio imported: N` 로그 줄과 N.
- 데이터 연결: `Validate` 시험 통과(모든 항목에 소리·음량 > 0·감쇠).
- 들리는지, 크기, 느낌: `사람 확인 필요`(PIE에서 사용자가 듣는다). 자동 시험은 규칙만 본다: 전용 서버 넷 모드에서 재생하지
  않는지, 같은 소리를 연속으로 고르지 않는지(고르기를 순수 함수로 두면 시험할 수 있다). 소리 크기는 단언하지 않는다.
