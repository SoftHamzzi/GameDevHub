# Unreal 화면 캡처와 아이콘 캡처 (QA 증거)

화면을 보는 확인 행에 **증거 파일**을 남기는 방법이다. 캡처는 사람이 판단할 재료이지 판정이 아니다.


## 1. 증거 규칙 (엔진 공통 규칙은 `core/workflow/test-policy.md`)

- 화면이 맞는지 보는 행, 움직임을 사용자가 봐야 하는 행은 캡처하고 **파일 경로를 증거 칸에** 적는다.
  경로는 `{{UE_PROJECT_DIR}}/Saved/QA/Captures/<행ID>/` 아래(예: `p1.png`, `<행ID>.gif`). `Saved/`는 git에 올리지 않으므로 사람이 볼 것은 필요할 때 문서 폴더로 복사한다.
- 캡처가 있어도 **보기 좋음, 읽기 쉬움, 느낌, 움직임이 자연스러운가**는 `사람 확인 필요`로 둔다. 자동 확인은 "값이 맞다, 겹치지 않는다, 크기가 18 px 이상이다" 같은 숫자까지다.
- 글자가 잘리는지, 화면 밖으로 나가는지 같은 규칙 확인은 숫자로(위젯 크기 계산 시험) 하고 캡처는 보조 증거로 붙인다.
- 같은 이름으로 다시 찍으면 이전 파일을 덮는다. 증거를 남기려면 행ID에 회차를 붙인다.
- 캡처 전에 에디터 배경 스로틀을 끈다(`qa-quirks.md` Q1, Q22). 안 끄면 프레임이 3 fps 정도로 온다.

## 2. 움직임과 한 장: `capture_gif.py`

`engines/unreal/tools/capture_gif.py`(설치: `{{TOOLS_DIR}}/capture_gif.py`, 옆에 `frames_to_gif.py`, ffmpeg는 PATH 또는 환경 변수 `FFMPEG`). 에디터 안 Python이다.
MCP에는 `unreal` 모듈을 쓰는 Python 실행 도구가 없으므로, PIE 중 Slate "Cmd" 칸에 `py ...` 줄을 친다(`mcp.md` §4, `qa-quirks.md` Q15).

```text
py "{{TOOLS_DIR}}/capture_gif.py" name=<행ID> seconds=3 fps=10 width=640
py "{{TOOLS_DIR}}/capture_gif.py" name=<행ID> frames=1        # PNG 한 장, GIF 없음
```

- 결과 줄은 Output Log의 `CaptureGif:` 접두사: 경로, 실제 캡처 간격. `EditorToolset.LogsToolset`로 읽는다.
- PIE는 첫 번째 PIE 클라이언트 창(`ui=1`이면 UMG 포함, `ui=0`이면 3D 화면만). 뷰포트 안 PIE에서 `ui=1`은 에디터 창 전체가 찍히므로 `ui=0`이나 새 창 PIE를 쓴다. PIE가 없으면 레벨 뷰포트(`HighResShot`).
- 프레임마다 게임 스레드가 멈추므로 실제 간격은 1/fps보다 길 수 있다(출력됨). GIF는 측정한 속도로 다시 샘플해서 움직임의 실제 속도를 지킨다.
- 한 장만 필요하면 `EditorAppToolset.CaptureViewport`(레벨 뷰포트)나 `CaptureEditorImage`(에디터 창 전부, PIE 창 포함)도 된다. 정해진 순간은 게임 쪽 명령으로 상태를 만든 뒤 찍는다(`qa-quirks.md` Q17).
- 엔진 경로는 5.8 소스로 확인했다. 엔진을 올리면 다시 확인한다(**미확인**: 5.8 밖).

## 3. 고른 플레이어 시점 캡처: 프로젝트 QA 명령 패턴

`capture_gif.py`는 "첫 PIE 클라이언트"만 찍는다(엔진의 화면 캡처 요청이 하나뿐이라서). 여러 플레이어 중 **고른 플레이어의 창**을 찍으려면 프로젝트가 서버 세계 콘솔 명령 두 개를 만든다. 이름은 프로젝트 접두사를 붙인다(`<prefix>.QA.LookAt`, `<prefix>.QA.Capture`).

1. `<prefix>.QA.LookAt <PlayerIndex> <TargetKind> <Index|Nearest|Name> [DistanceCm=200]`
   - 서버가 그 플레이어를 바닥 위 목표 앞에 세우고 그 플레이어의 카메라를 목표로 돌린다. 목표 종류와 색인이 맞지 않으면 가능한 목록을 로그에 낸다. 로그 한 줄(`QA LookAt ...`).
   - 시험 전용 명령이다. `#if !UE_BUILD_SHIPPING`로 막고, 서버 권한 안에서만 위치를 바꾼다(서버 권한 원칙은 그대로: 클라이언트가 보내는 값이 아님).
2. 한 프레임 이상 기다린다(약 1초).
3. `<prefix>.QA.Capture <PlayerIndex> <file.png> [UI]`: 그 플레이어의 창을 PNG로 쓴다. 상대 경로는 프로젝트 폴더 기준(`Saved/QA/Captures/<행ID>/p1.png`). `UI`가 없으면 3D 화면, 있으면 UMG 포함. 로그 한 줄(`QA Capture <전체 경로>`). PlayerIndex는 서버의 플레이어 순서(호스트 0).
4. QA는 Cmd 칸에 두 줄을 차례로 치고, 로그 줄로 경로를 확인해 증거 칸에 적는다.

전용 서버 + 클라이언트(`PIE_Client`) 시험은 프로젝트가 별도 방 준비 명령이 필요할 수 있다(원본은 `DedicatedNullRoom 1/0`: Null 서브시스템 방을 만들지 않으면 서버가 모든 클라이언트를 끊었다. 이 경우 에디터를 `UE_EDITOR_EXTRA_ARGS`의 `-CustomConfig=Null -nosteam`으로 시작해야 한다). 이것은 프로젝트별 사정이므로 해당 프로젝트의 QA 블록 한 줄로 둔다(`qa-quirks.md` 기록 순서).

## 4. 게임 안 아이콘 캡처 → 가져오기 → 검증

UI 아이콘(물건, 카드 등)을 3D 모델에서 만드는 순서다. 아이콘 그림은 에셋 수만큼 필요한데 사람이 일일이 그리지 않고, **게임이 실제로 쓰는 액터를 그대로 찍는다**.

1. **캡처 명령(게임 안, 시험 전용 콘솔 명령):** `<prefix>.QA.CaptureIcons`가 목록의 각 항목마다 진짜 액터를 `SceneCapture2D` 앞에 세우고(투명 배경, 한 가지 각도·조명 규칙), 정사각형 PNG를 `{{UE_PROJECT_DIR}}/Saved/Icons/<ID>.png`에 쓴다. 한 번 누르면 전부 만든다. 로그에 몇 장 썼는지.
2. **가져오기 스크립트(에디터 모드 Python, 에셋 스크립트 규칙은 `import.md` §2):** `Saved/Icons/*.png`를 `/Game/UI/Icons/T_Icon_<ID>`로 가져온다. 크기 256(프로젝트 값), 텍스처 그룹 UI, mip 없음, sRGB. 그다음 각 항목의 데이터 에셋 아이콘 칸을 채운다. **PNG가 하나라도 없으면 저장하기 전에 실패한다**(반쪽 가져오기 금지). 다시 실행하면 같은 이름의 텍스처를 덮어쓴다(멱등).
3. **검증 모드:** `<PREFIX>_ICONS_VERIFY_ONLY=1`로 같은 스크립트를 다른 프로세스에서 돌려 디스크에서 다시 읽는다: 모든 텍스처가 있고 크기·그룹·mip이 맞고 데이터 에셋 칸이 이 텍스처를 가리키는지. 저장하지 않는다. 이 로그 한 줄이 자동 행의 증거다.
4. **사람용 아이콘 시트:** 사람이 한눈에 볼 수 있게 아이콘 전체를 한 장 시트 PNG(`Saved/QA/Captures/<행ID>/icon_sheet.png`)로 모아 증거로 붙인다. 이것이 "읽기 쉬움, 구별됨"을 보는 `사람 확인 필요` 행의 재료다.
5. **고르는 순서(Select order):** 아이콘 하나가 여러 곳에서 쓰이면(예: 작은 아이콘, 큰 아이콘, 상태별 아이콘) 고르는 우선순위를 데이터에 적고, 시험이 그 순서대로 고르는지 확인한다.

프로젝트 값(액터 종류, 크기, 폴더)은 `DOCS/art/UI/README.md`의 결정 표에 있고, 이 문서에는 없다. UI 작업 전체는 `core/workflow/ui-workflow.md`.
