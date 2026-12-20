# Unity 오디오 가져오기

키트의 소리 흐름(core `core/audio/audio-pipeline.md`): Lead가 agent-audio MCP(`generate_audio`)로 한 소리에 두 개 이상의 후보(take)를
만든다 → `tools/audio/process_audio.py`로 앞뒤 무음 자르기·음량 맞추기 → **사용자가 듣고 고른다** → `{{AGENT_PREFIX}}-worker`가 엔진에
넣는다. 이 문서는 마지막 단계(Unity에 넣기)다.

## 1. 넣기 (worker)

```bash
python "{{TOOLS_DIR}}/import_audio.py" --project "{{UNITY_PROJECT_PATH}}" --cue CoinDrop --category SFX "{{SOURCE_AUDIO_DIR}}/CoinDrop/processed/take2.wav" "{{SOURCE_AUDIO_DIR}}/CoinDrop/processed/take5.wav"
```

- 결과: `Assets/Audio/SFX/CoinDrop/SFX_CoinDrop_01.wav`, `..._02.wav`(사용자가 고른 순서). 한 소리의 변주가 한 폴더에 모인다.
- 카테고리: `SFX`(3D 효과음), `UI`(화면 소리), `Music`, `Ambience`. 이름은 PascalCase ASCII.
- 이미 있으면 거부(종료 1). 같은 소리를 고쳐 바꿀 때는 `--force`: 같은 파일 이름으로 덮어써서 `.meta`의 GUID가 그대로라 참조가 산다.
- `.meta`는 만들지 않는다. Lead의 다음 `{{LEAD_BUILD_CMD}}`(에셋 새로 고침)에서 Unity가 가져오며 만든다. 그 뒤 소리와 `.meta`를 같이 커밋.
- 예상 출력(키트에서 가짜 프로젝트로 실행한 실제 출력):

```text
...\take2.wav -> Assets/Audio/SFX/CoinDrop/SFX_CoinDrop_01.wav
...\take5.wav -> Assets/Audio/SFX/CoinDrop/SFX_CoinDrop_02.wav
2 clip(s) for cue CoinDrop. Next: the Lead refreshes the Editor; commit the clips WITH their new .meta files.
```

| 종료 코드 | 뜻 | 할 일 |
|---|---|---|
| 0 | 복사함 | 보고에 "not built: 오디오 가져오기 필요" |
| 1 | 대상 파일이 이미 있음 | 같은 소리를 바꾸는 것이면 `--force`, 아니면 cue 이름 확인 |
| 2 | 인자 오류(이름 규칙, 없는 파일, 지원 안 하는 형식) | 메시지대로 |

## 2. 가져오기 설정 (자동)

`Assets/Editor/Kit/AudioImportPostprocessor.cs`가 **처음 가져올 때** 폴더로 설정을 정한다. 사람이 나중에 Inspector에서 바꾼 값은 유지된다.

| 폴더 | Load Type | 압축 | 기타 | 이유 |
|---|---|---|---|---|
| `Audio/SFX/` | Decompress On Load | ADPCM | Force To Mono | 짧고 자주 나는 소리: 재생 때 CPU 해제 비용이 없게. 3D 소리는 어차피 모노로 위치가 잡힌다 |
| `Audio/UI/` | Decompress On Load | ADPCM | 스테레오 유지 | 짧은 화면 소리 |
| `Audio/Music/`, `Audio/Ambience/` | Streaming | Vorbis 품질 0.7 | Load In Background | 긴 소리: 메모리에 다 올리지 않는다 |

이 값은 기술적 시작값(메모리·CPU)이지 게임 튜닝이 아니다. API: `AudioImporter.forceToMono`, `loadInBackground`, `defaultSampleSettings`
(`loadType`, `compressionFormat`, `quality`). 출처 https://docs.unity3d.com/6000.3/Documentation/ScriptReference/AudioImporter.html ,
https://docs.unity3d.com/6000.3/Documentation/ScriptReference/AudioImporterSampleSettings.html (문서로 확인, 컴파일 미확인).

## 3. 변주 재생: Audio Random Container

- Unity 6의 **Audio Random Container**(ARC) 에셋은 여러 클립 중 하나를 골라 재생한다: 볼륨·피치 무작위, Trigger Manual/Automatic,
  Playback Sequential/Shuffle/Random, "Avoid Repeating Last", Loop. `AudioSource`의 Resource 칸에 넣어 재생한다.
  출처 https://docs.unity.com/en-us/engine/6000.3/manual/audio/random-container/ui (미확인: 실행 안 함).
- 위치·이름: `Assets/Audio/<Category>/<Cue>/ARC_<Cue>.asset`(클립 옆).
- **만들기는 에디터에서 한다**(Assets > Create > Audio > Audio Random Container, 클립을 끌어 넣기). Unity 6.3 스크립트 참조에 ARC의
  공개 API 페이지가 없어(404, 2026-11-08) 스크립트로 만드는 방법을 확인하지 못했다(미확인). 그래서 지금 절차는:
  worker가 1절을 하고 보고에 "ARC 필요: ARC_CoinDrop (클립 2개, Avoid Repeating Last 켬)"을 적는다 → Lead가 사용자에게 부탁하거나,
  확인된 스크립트 방법이 생기면 그 방법을 이 절에 적는다.
- 볼륨·피치 범위 같은 소리 값은 설계가 정하지 않았으면 Unity 기본값으로 두고, 사용자가 들으며 조정한다.

## 4. 확인

- 들어보는 것(소리가 맞는지, 크기, 겹침)은 `사람 확인 필요`.
- 자동 확인(QA, 표시 단계): PlayMode 시험 또는 `unity command script eval`로 해당 `AudioSource.resource`가 ARC를 가리키는지, 클립 수가
  기대와 같은지. 재생 순서나 무작위 결과는 단언하지 않는다(엔진 내부).

## 5. 키트에서 확인한 것

| 확인 | 결과 |
|---|---|
| `import_audio.py --help`, `py_compile` | 통과 |
| 가짜 Unity 프로젝트(빈 `Assets/`)에 WAV 2개 | 위 출력, 종료 0, 두 파일 생김 |
| 같은 cue 다시(덮어쓰기 거부) | `exists: ...`, 종료 1 |
| cue 이름 `coin drop` | 인자 오류, 종료 2 |
