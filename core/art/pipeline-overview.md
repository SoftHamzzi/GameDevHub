# 3D 아트 파이프라인 한눈에 보기

이 문서는 3D 에셋 하나가 "그림 → Meshy → 인벤토리 → 2단계 모델링 → 검사 → 내보내기 → 엔진"을 지나는 길 전체를
순서대로 보여 준다. 각 단계의 자세한 방법은 링크한 문서에 있다. 이 문서는 **누가, 무엇을, 어떤 순서로, 무엇을
남기고 넘기는지**만 정한다.

엔진(Unreal / Unity / Godot)에 따라 달라지는 것은 마지막 "내보내기 규칙"과 "엔진 가져오기"뿐이다. 그 부분은
`engines/<engine>/blender-export.md`와 `engines/<engine>/import.md`가 맡는다(아래 §4).

## 0. 이 파이프라인을 켜기 전에

부트스트랩 2단계 질문 5번에서 사용자가 "3D 아트(Blender + Meshy 웹)"를 켰을 때만 이 폴더를 쓴다. 켰다면 아래가
모두 끝나 있어야 한다.

| 준비 | 확인 방법 | 문서 |
|---|---|---|
| Blender 설치, 환경 변수 `BLENDER_EXE` | `python {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --version` 이 `Blender x.y.z` 를 출력 | `blender-setup.md` §1 |
| Blender Lab MCP 애드온 + `blmcp` venv | `{{BLENDER_VENV_PYTHON}} -c "import blmcp"` 가 오류 없이 끝남 | `blender-setup.md` §2~3 |
| EL4CTEO 스킬 팩(복사 설치, 숨김) | `/extensions` 에 `blender-*` 스킬이 manual 로 보임 | `blender-setup.md` §4 |
| 도구 복사 | `{{BLENDER_TOOLS_DIR}}/blender_agent.py`, `check_inventory.py` 존재 | 부트스트랩 6단계 |
| 스타일 토큰 파일 | `{{STYLE_TOKENS_PATH}}` 존재(값은 아직 `None` 이어도 됨) | `style-tokens.md` §2 |
| 아트 문서 뼈대 | `DOCS/art/README.md`, `DOCS/art/00_art-direction.md`, `DOCS/art/3D/README.md`, `DOCS/art/3D/inventory/_template.json`, `DOCS/plan/_making-props.md` | 부트스트랩 4단계 (`templates/project/DOCS/`) |
| 이미지 생성 도구 | AI 도구의 이미지 생성 도구가 보임 | 하네스 README 「역할과 모델」(`image-generation`) |
| 블렌더 모델러 에이전트 | `/agents` 에 `blender-modeler` 가 보이고 본문에 엔진 내보내기 규칙이 붙어 있음 | 아래 §4 |

## 1. 전체 흐름

```
[0] 기획 확인          Lead      DOCS/design/ 에서 크기·기능·색 바꾸기 같은 게임 숫자를 읽는다
      ↓
[1] 레퍼런스 그림       Lead      generate_image 로 사면도 시트 → 사용자 승인       reference-images.md
      ↓
[2] Meshy 입력 준비     Lead      승인 그림을 Upload/<부품>/ 에 넣고 웹 설정 안내    reference-images.md §5
      ↓
[3] Meshy 생성          사용자    Meshy 웹에서 생성(API 금지) → 결과 파일을 넘김
      ↓
[4] 디테일 인벤토리      모델러    영역 × 13 카테고리 스윕 → inventory.json → --lint   detail-inventory.md
      ↓                          (필수 10개 이상이면 다른 검토자가 그림만 보고 빠진 것 찾기)
[5] 1차 패스(그림 맞춤)  모델러    Meshy 재기 → params 파일 → 빌드 스크립트 → 대조     modeling-method.md
      ↓                          → 사용자 승인(작은 비교 그림)
[6] 2차 패스(토큰 맞춤)  모델러    params 값을 스타일 토큰에 붙임 → --style 검사         style-tokens.md §4
      ↓                          (토큰 값이 사용자에게 정해진 뒤에만)
[7] 검사               모델러    check_inventory (Blender), qa_check, 예산, 대조 시트   detail-inventory.md §6
      ↓
[8] 내보내기            모델러    ENGINE_EXPORT_RULES 대로 + 다시 불러와 비교           engines/<engine>/blender-export.md
      ↓
[9] 보고와 사용자 확인   모델러→Lead→사용자  비교 시트, 차이표, 검사 합계, 보기용 .blend
      ↓
[10] 엔진 가져오기       엔진 worker  가져오기 스크립트, 재질 인스턴스, 충돌·소켓 확인    engines/<engine>/import.md
```

각 단계의 담당은 바뀌지 않는다. 이유:

- **[3] Meshy는 사용자만 웹에서 만든다.** API는 쓰지 않는다. 웹 유료 플랜은 재생성 4번이 무료이고 API는 매번
  비용이 든다. 또 Meshy 키를
  설정 파일에 두면 비밀이 저장소에 남을 위험이 생긴다.
- **[10] 엔진 가져오기는 모델러가 하지 않는다.** 모델러는 Blender 파일과 내보낸 파일까지만 책임진다. 엔진 에디터의
  수명(빌드, 시작, 종료)은 Lead 몫이고, 엔진 작업은 엔진 worker 몫이다(키트 `core/rules/shared.md`, 교훈 L1).
- **Blender GUI 세션은 하나다.** 여러 모델러가 동시에 일하면 GUI는 한 명만 쓰고 나머지는 `headless`로만 돈다
  (`blender-setup.md` §5).

## 2. 단계별 산출물과 넘김 조건

| 단계 | 산출물 (경로는 `{{SOURCE_ART_DIR}}` 기준) | 다음 단계로 넘어가는 조건 |
|---|---|---|
| [1] | `Props/<Asset>/Concept/<Asset>_Sheet_vN.png` | 사용자가 "이걸로" 라고 승인. 승인 문장을 `DOCS/art/3D/` 의 에셋 노트나 계획 확인표에 날짜와 함께 적음 |
| [2] | `Props/<Asset>/MeshyInput/Upload/<Part>/1_front.png` … `4_right.png` (승인된 그림만) | 폴더에 승인된 그림만 있음 |
| [3] | `Props/<Asset>/Meshy/<Part>/` (GLB + Quad Remesh FBX, 사용자가 넘김) | 원본은 손대지 않고 복사, 해시를 노트에 적음 |
| [4] | `DOCS/art/3D/inventory/<Asset>.inventory.json` | `check_inventory.py --lint` 종료 코드 0. 필수 + 확인불가 항목은 해소했거나 `unresolved_note` 에 사유 |
| [5] | `Props/<Asset>/<asset>_params.py`, `build_<asset>.py`, `Blend/<Asset>.blend`, 비교 그림, 차이표 | 사용자 승인 |
| [6] | 같은 params 파일(토큰 이름으로 바뀜, `STYLE_EXCEPTIONS`), 2차 비교 그림 | `check_inventory.py --style` 종료 코드 0, 1차와 대조, 사용자 승인 |
| [7] | 검사 출력(합계 줄), `qa_check` 결과, 대조 시트 | FAIL 0. VISUAL 항목은 예/아니오를 모두 적음 |
| [8] | `Props/<Asset>/Export/*.fbx` 또는 `*.glb` | 다시 불러오기 비교 통과 (`ENGINE_EXPORT_RULES` 9번 항목) |
| [9] | 보고(모델러 → Lead) | Lead가 그림을 직접 보고, 사용자에게 보여 주고, 사용자가 승인 |
| [10] | 엔진 에셋 | 엔진 worker 보고 + 엔진 화면 확인(사람) |

`{{SOURCE_ART_DIR}}` 은 엔진 콘텐츠 폴더 **밖**이다(예: `MyGame/SourceArt`). 이유: `.blend`, Meshy 원본, 렌더는
엔진이 가져올 필요가 없고, 엔진 폴더 안에 두면 엔진이 매번 훑어서 느려지거나 엉뚱한 에셋을 가져온다. 큰 바이너리는
Git LFS로 관리한다(`templates/project/gitattributes.lfs.tmpl`).

## 3. 두 자료를 반드시 함께 본다

모델링은 **레퍼런스 그림**과 **Meshy 결과**를 둘 다 옆에 두고 한다. 둘 중 하나라도 없으면 시작하지 않고 Lead에게
보고한다.

| 자료 | 무엇의 기준인가 |
|---|---|
| 레퍼런스 그림 | 생김새: 모서리 둥글기, 테두리, 유리, 패널, 버튼, 손잡이, 다리, 통풍구 같은 디테일과 스타일 |
| Meshy 결과 | 입체 비율(폭·깊이·높이), 그림에 안 보이는 면(옆·뒤·아래), 부품의 대략 위치와 크기 |

- 둘이 다르면: 생김새와 디테일은 그림, 입체 비율과 안 보이는 면은 Meshy. 정할 수 없는 차이는 사용자에게 묻는다.
- 게임 숫자(기획 크기, 칸 수, 문 크기)는 둘보다 **기획 문서**가 우선이다. 기획과 그림이 다르면 차이표에 적는다.
- Meshy의 결함은 따라 하지 않는다: 녹은 버튼, 몸체에 붙은 문, 없는 유리, 울퉁불퉁한 면, 지나친 크기, 빈 뒷면.

이유(교훈 사례, 예시 프로젝트에서 `DOCS/plan/00_가구만들기.md` §1): Meshy 치수만 보고 만든 전자레인지 1차는 너무 둥글고
디테일이 빠졌다. 그림을 잘라 확대해 대조한 3차에서 테두리, 유리 띠, 표시창, 버튼 배치가 맞아 크게 좋아졌다.

## 4. 엔진 내보내기 규칙 블록 (`{{ENGINE_EXPORT_RULES}}`)

Blender 쪽 작업은 엔진과 무관하다. 엔진이 다른 것은 **내보낼 때의 단위·축·형식·이름**뿐이다. 그래서 그 규칙은
엔진 폴더 한 곳에만 쓰고(교훈 L12: 같은 사실을 두 곳에 쓰면 한쪽이 낡는다), 부트스트랩이
`core/roles/blender-modeler.md` 의 `{{ENGINE_EXPORT_RULES}}` 자리에 붙여 넣는다. 하위 에이전트는 `AGENTS.md` 를
받지 못하므로(교훈 L1) 규칙은 에이전트 파일 본문에 들어가야 한다.

### 4.1 블록 형식 (모든 엔진 공통 계약)

`engines/<engine>/blender-export.md` 안에 아래 두 표시 줄 사이의 영어 목록으로 둔다. 표시 줄은 한 줄에 단독으로,
파일에 한 번만 나온다(`engines/README.md` §3 과 같은 형식).

```markdown
## ENGINE_EXPORT_RULES

(사람용 설명. 붙여 넣지 않는다.)

<!-- ENGINE_EXPORT_RULES:BEGIN -->
- Units and scale: ...
- ...
<!-- ENGINE_EXPORT_RULES:END -->
```

### 4.2 항목 순서 (10개, 모든 엔진이 같은 순서)

같은 순서를 지키면 모델러가 엔진을 바꿔도 같은 자리에서 같은 종류의 규칙을 찾는다.

| # | 항목 | 반드시 담을 것 | Unreal 예 (실제 사용) |
|---|---|---|---|
| 1 | 단위·크기 | Blender Unit Scale, 모델링 단위, 내보내기 크기 옵션, 엔진에서 1 단위가 몇 cm인지 | Unit Scale 1.0, cm 값 × 0.01로 모델링, FBX `apply_scale_options=FBX_SCALE_UNITS`, 1 uu = 1 cm |
| 2 | 축 | 앞·위 축과 내보내기 축 옵션, 가져온 뒤 맞는지 보는 법 | +X 앞, Z 위, `axis_forward=-Z`, `axis_up=Y` |
| 3 | 형식과 내보내기 설정 | FBX/glTF, 내보내기 함수와 옵션 전부(스무딩, 삼각화, 잎 뼈, 모디파이어 적용 여부) | FBX, `mesh_smooth_type=FACE`, `use_tspace=True`, 잎 뼈 없음 |
| 4 | 피벗 | 몸체·문·뚜껑의 원점 위치 | 몸체 바닥 가운데, 문·뚜껑은 경첩 축 |
| 5 | 이름 | 메시·스켈레탈·텍스처 접두사. **재질 칸 이름 `MI_*` 은 모든 엔진에서 똑같이 유지** | `SM_<Asset>_<Part>`, `SK_`, `T_`, 재질 칸 `MI_*` |
| 6 | 충돌 이름 | 충돌 메시의 이름 규칙(아래 4.3 과 `check_inventory.py --engine` 이 같은 규칙을 씀) | `UCX_<Part>_NN` (또는 `UBX_`/`UCP_`/`USP_`) |
| 7 | 소켓·붙이는 자리 | 빈 객체 이름 규칙, 엔진에서 무엇이 되는지 | `SOCKET_<Name>` 빈 객체 → 스태틱 메시 소켓 |
| 8 | 뼈대 이름 | 사람형 뼈대 이름 규칙(리타깃 대상) | UE 마네킹 이름(`pelvis`, `spine_01` …) |
| 9 | 다시 불러오기 증명 | 내보낸 파일을 빈 장면에 다시 불러와 크기·재질 칸·충돌·소켓·뼈 이름·삼각형 수가 같은지 보는 명령 | `export_asset.py` `reimport_ok` |
| 10 | 가져오기 담당 | 엔진 가져오기는 엔진 worker. 모델러는 하지 않는다 | `{{AGENT_PREFIX}}-worker` |

재질 칸 이름을 엔진마다 바꾸지 않는 이유: 재질 칸은 스타일 토큰(`SLOTS`)과 인벤토리 `allowed_slots`, 검사기,
엔진 쪽 재질 인스턴스 연결이 모두 같은 이름으로 묶여 있다. 엔진별로 이름을 바꾸면 검사기와 토큰을 엔진마다 따로
둬야 한다.

### 4.3 충돌 이름 규칙과 검사기

`check_inventory.py` 의 `part.collision_min` 검사는 `--engine` 값에 따라 아래 규칙으로 충돌 메시 개수를 센다.
엔진 폴더의 6번 항목과 같은 규칙이어야 한다(다르면 둘 중 하나를 고친다).

| `--engine` | 충돌 객체 이름 | 엔진에서의 결과 | 확인 상태 |
|---|---|---|---|
| `unreal` | `UCX_<Part>`, `UBX_`, `UCP_`, `USP_` + 선택 `_NN` | 볼록·상자·캡슐·구 충돌 | 예시 프로젝트에서 사용 |
| `godot` | `<Part>` 로 시작하고 `-colonly` / `-convcolonly` / `-col` / `-convcol` 로 끝남(구분자 `-`, `_`, `$`, 대소문자 무관). 부품 자신이 `-col`/`-convcol` 을 달면 1개로 셈 | 가져올 때 StaticBody3D 충돌 생성 | `미확인` (출처 https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html) |
| `unity` | `<Part>_Collider`, `<Part>_Collider_NN` | 프로젝트의 가져오기 후처리 스크립트(`engines/unity/tools/ColliderNamingPostprocessor.cs`)가 볼록 MeshCollider로 바꾸고 렌더러를 지움. 볼록 충돌 메시는 255 삼각형 이하로 만든다 | `미확인` (Unity 모델 가져오기 문서에 이름 기반 충돌 규칙이 없어 프로젝트 스크립트로 만듦. 출처 https://docs.unity.com/en-us/engine/6000.6/manual/assets-and-media/asset-types/models/importing/fbximporter-model.md) |

## 5. 사람이 반드시 보는 곳

자동 검사가 통과해도 아래는 사람(사용자) 확인 없이 넘기지 않는다. 계획 확인표에는 `사람 확인 필요` 로 적는다.

- [1] 레퍼런스 그림 승인, [5] 1차 패스 승인, [6] 2차 패스 승인, [9] 최종 모습.
- 귀여움, 친근함, 스타일 느낌, 색 느낌, 엔진 화면에서의 발광 세기.

이유: 수치가 좋아져도 겉모습은 나빠질 수 있다(예시 프로젝트에서 캐릭터 R8 사례, [`examples/sample-project/README.md`](../../examples/sample-project/README.md)).
AI의 시각 판단은 참고 의견이다(`art-direction-guide.md` §5).

## 6. 같은 실수를 막는 규칙 모음 (이유와 출처)

| 규칙 | 이유 / 출처 |
|---|---|
| 사용자의 Blender를 닫거나 그 파일을 덮어쓰지 않는다. 프로세스 이름으로 끄지 않는다 | 사용자의 작업을 날릴 수 있다. 도우미는 자기가 띄운 PID만 끈다(`blender-setup.md` §5) |
| 실패한 시도도 보기 파일로 남긴다. 사용자 판단 전에 시도를 버리지 않는다 | 모델러가 실패로 본 시도를 사용자가 가장 좋다고 골랐다 |
| 지우기는 정확한 경로로, 자기가 만든 파일만 | 와일드카드 정리로 남의 `.blend1` 13개를 되살릴 수 없게 지운 일(같은 문서 §6.4) |
| 레퍼런스로 Blender 렌더나 겹친 그림을 쓰지 않는다 | 모델을 모델과 비교하면 원래 그림에서 멀어진다(`reference-images.md` §3) |
| 게임 이름·작품 이름을 프롬프트, 문서, 파일 이름에 쓰지 않는다 | 원작 디자인을 복제하게 유도한다(`reference-images.md` §4) |
| "전체적으로 비슷하다"로 통과시키지 않는다. 인벤토리 항목마다 예/아니오 | 비전 모델은 작은 요소의 개수·위치 판단에 약하다(`detail-inventory.md` §1) |
| 같은 항목이 3번 실패하면 사람에게 넘긴다 | 끝없는 재시도를 막는다(`detail-inventory.md` §6) |
| 원인을 안다고 말하기 전에 확인한다 | Lead가 "원인을 알아 고칠 수 있다"고 했으나 틀린 사례 |
