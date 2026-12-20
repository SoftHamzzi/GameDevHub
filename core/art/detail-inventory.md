# 디테일 인벤토리와 검사

모델링 전에 레퍼런스 그림의 디테일을 **글과 숫자로 된 목록(JSON)** 으로 만들고, 같은 목록으로 모델을 검사한다.
적지 않은 디테일은 만들어지지 않고 검사되지도 않는다.


키트 도구: `tools/blender/check_inventory.py`(부트스트랩 6단계에서 `{{BLENDER_TOOLS_DIR}}/` 로 복사).

## 1. 왜 쓰는가

- 이미지 생성 모델은 같은 물건이라도 뷰마다 버튼 개수나 테두리 유무를 다르게 그릴 수 있다.
- Image-to-3D(Meshy)는 작은 돌출, 인셋, 얇은 테두리를 뭉개거나 주변 면에 합친다.
- 비전 모델(AI의 그림 판단)은 작은 요소의 **개수와 위치**를 잘 못 센다.
- 그래서 "그림을 보고 기억해서" 만들지 않는다. 작업 중 반복된 누락(전자레인지 유리 테두리, `00:00`
  표시창, 버튼 개수·간격, 자판기 칸 바닥 높이)이 이 방식을 낳았다(§2 표의 사례).

## 2. 체크 카테고리 13개

1~11은 원본 지침의 기본 목록이고 12~13은 예시 프로젝트에서 기록에서 찾은 반복 누락이다. **사용자가 새 유형의 누락을
지적하면 프로젝트 문서(`DOCS/art/3D/README.md` 의 카테고리 표)에 행을 하나 더하고, 검사기의 `CATEGORIES` 도 함께
늘린다**(같은 변경에서).

| # | 카테고리 | 실제로 빠졌거나 틀렸던 사례  |
|---|---|---|
| 1 | 외곽·실루엣: 모서리 둥글기, 면의 곡률 | 전자레인지 1차 "너무 둥글다", 2차 "너무 둥글둥글" |
| 2 | 면 분할과 분리선: 부품 경계, 문 둘레 틈 | Meshy 결과의 "몸체에 붙은 문" |
| 3 | 테두리·프레임·띠(색 다른 띠 포함) | 전자레인지 앞유리 둘레 검은 테두리 누락 |
| 4 | 인셋·돌출: 단차의 방향과 깊이 | 자판기 칸 틀 두께(그림 약 4.5, 모델 3) |
| 5 | 반복 요소: 개수, 행렬, 간격, 정렬, 크기 균일 | 전자레인지 버튼 위치·개수·간격, 통풍구 5줄 × 5칸 |
| 6 | 비대칭 요소: 한쪽에만 있는 부품이나 표시 | 레버 홈(왼쪽 열에만), 냉장고 경첩 쪽 |
| 7 | 표시부·그래픽: 디스플레이, 라벨, 아이콘 | 전자레인지 `00:00` 표시창 누락 |
| 8 | 투명·반투명 부위와 그 너머의 안쪽 구조 | Meshy의 "없는 유리", "빈 뒷면", 유리 너머 접시 |
| 9 | 소형 부품: 다리, 손잡이, 경첩, 나사 | 자판기 발 높이(그림 7 / 기획 4), 냉장고 손잡이 사라짐 |
| 10 | 색·재질 경계: 비슷한 색이어도 톤이 다른 면 | 판(`MI_Trim`)과 몸통(`MI_Body`)의 톤 차이 |
| 11 | 표현 요소: 하이라이트, AO, 그라데이션을 무엇으로 구현할지 | 유리 반사는 셰이더, 빛 관은 `MI_Accent2` UV 영역 |
| 12 | **위치·높이 기준선**: 여러 요소가 같은 중심선·높이를 쓰는가, 그림의 어느 픽셀에서 잰 값인가 | 칸 바닥 60→56, 결제 버튼 z 100→87.7. 눈대중으로 놓고 나중에 고친 사례 전부 |
| 13 | **적용 범위와 없는 곳**: 무늬·빗금·나사·노이즈가 어디에 있고 어디에 **없는지** | 문 빗금은 양옆과 문턱에만, 사용자가 벽 나사를 거절 |

## 3. 파일과 필드

- 에셋 하나에 인벤토리 하나: `DOCS/art/3D/inventory/<Asset>.inventory.json`. 템플릿은 `_template.json` 하나이고 모든
  에셋이 복사해 쓴다(키트 `templates/project/DOCS/art/3D/inventory/_template.json`).
- 형식은 JSON이다. Blender의 파이썬이 추가 설치 없이 읽는다. 사람이 읽는 표가 필요하면 JSON에서 만든다(같은
  내용을 손으로 두 곳에 쓰지 않는다, 교훈 L12).
- 스타일 규칙(Bevel, 재질 값)은 인벤토리에 복사하지 않는다. 스타일 토큰을 가리킨다.

### 3.1 최상위 필드

| 필드 | 뜻 |
|---|---|
| `schema` | 형식 판 번호(예: `"GameDevHub.inventory/1"`) |
| `asset` | 에셋 이름(`<Asset>`) |
| `reference` | `images`(승인 그림 경로), `closeups`(확대 그림 경로), `meshy`(Meshy 결과 폴더) |
| `source` | `blend`(작업 파일), `fbx_dir`(내보낸 파일 폴더). 실행 위치(`--root`, 기본 현재 폴더) 기준 상대 경로 |
| `frame` | 좌표 설명. 기본: cm, +X 앞, Z 위, 정면에서 보아 오른쪽이 +Y, 원점은 몸체 바닥 가운데 |
| `tolerance` | `pos_cm`(기본 0.5), `dim_cm`(기본 1.0) |
| `parts` | 예산과 재질 검사 대상 부품 객체 이름 |
| `budget` | `tris_max`(삼각형 합계), `draw_calls_max`(재질 칸 합계). 값은 `{{PERF_TARGET}}` 에서 정한 예산 |
| `allowed_slots` | 쓸 수 있는 재질 칸 이름(스타일 토큰 `SLOTS` 와 같게) |
| `materials` | 선택. `{칸: 후보}`. `--lint --tokens` 가 후보 목록과 대조 |
| `style_exceptions` | 선택. `{칸: "이유, 승인"}` 재질 후보 예외 |
| `style_legacy` | 선택. `true` 면 재질 대조가 WARN만 |
| `metallic_mid_ok` | 선택. Metallic 중간값을 허용할 재질 이름(이유는 노트에) |
| `regions` | 영역 이름 목록 |
| `sweep` | 영역 × 카테고리 표(§4.1) |
| `items` | 항목 목록(§3.2) |

### 3.2 항목(`items[]`) 필드 — 모두 필수

| 필드 | 뜻 |
|---|---|
| `id` | 고유 이름. `<에셋 약자>-<부위>-<요소>`(예: `MW-DOOR-FRAME`). 모델 부품 이름에 넣으면 검사가 찾기 쉽다 |
| `region` | 소속 영역 |
| `category` | 카테고리 번호(문자열 또는 목록) |
| `description` | 요소 설명 |
| `shape` | 모양, 돌출/인셋, 깊이 |
| `count_layout` | 개수, 행×열, 간격, 정렬 기준(어느 모서리나 중심선), 크기 균일 여부 |
| `position_size` | 부모 기준 비율 또는 cm. **잰 값과 추정한 값을 구분**(문장에 "측정", "추정", "기획") |
| `depth_order` | 앞뒤 관계(예: 테두리가 유리보다 앞) |
| `material` | 재질 칸 이름 |
| `implementation` | 지오메트리 / 텍스처 / 셰이더 |
| `priority` | `필수`(식별 디테일) / `권장` / `생략가능` |
| `source` | 어느 레퍼런스의 어느 영역(픽셀 범위)에서 확인했는가 |
| `confidence` | `확인됨` / `추정` / `확인불가` |
| `check` | `{"kind": "auto", "specs": [...]}` 또는 `{"kind": "visual", "how": "...", "why_visual": "..."}` |
| `unresolved_note` | 선택. 필수인데 확인불가인 채로 진행할 때의 이유(없으면 lint 실패) |

`priority`, `confidence` 값은 검사기가 위 한국어 낱말 그대로 비교한다. 프로젝트 문서 언어(`{{DOC_LANGUAGE}}`)가
한국어가 아니어도 이 값은 바꾸지 않는다(바꾸려면 검사기의 `PRIORITY`, `CONFIDENCE` 를 같은 변경에서 고친다).

**식별 디테일과 생략 가능한 디테일**: 식별 디테일은 "이게 빠지면 그 물건으로 안 보이는 것"(전자레인지의 유리창
테두리와 버튼 패널)이고 크게 만든다. 생략 가능한 디테일은 스타일상 빼는 것(작은 나사, 문구)이다. 무엇이 식별
디테일인지는 그림과 기획으로 정하고, 애매하면 사용자에게 묻는다.

## 4. 작성 절차

시점: 레퍼런스 승인 직후, Meshy 결과를 가공하기 전. 작성자는 모델러다.

### 4.1 영역 스윕 (빠뜨림 막기)

1. 레퍼런스를 영역으로 나눈다: 정면의 문 / 컨트롤 패널 / 위 / 아래, 옆, 뒤, 바닥, 투명한 부분 너머의 안쪽.
2. 영역마다 13개 카테고리를 전부 본다.
3. `sweep` 에 영역 × 카테고리로 적는다. 칸 값은 그 칸에 해당하는 항목 `id` 목록, 또는 **`"없음"`**(뒤에 이유를
   붙여도 된다: `"없음: 뒷면 평판"`).
4. 빈칸은 lint 실패다. 이유: "건너뛴 곳"과 "실제로 없는 곳"이 구분되어야 한다.
5. 아주 단순한 소품(필수 항목 10개 미만)은 영역을 1~2개로 줄여도 된다. 카테고리 13칸은 그대로 채운다.

### 4.2 확대 확인

디테일이 몰린 영역(컨트롤 패널, 문 프레임)은 잘라 확대해서 본다. 해상도가 부족해 확인할 수 없는 값은 **추측으로
채우지 않는다.** `confidence: 확인불가` 로 두고 확대 레퍼런스를 추가로 요청하거나 생성한다(경로를
`reference.closeups` 에).

### 4.3 여러 뷰 교차 확인

같은 요소가 여러 뷰에 보이면 개수와 위치가 같은지 대조한다. 다르면 어느 뷰를 따랐는지와 이유를 그 항목 `source` 에
적는다. 우선순위는 `pipeline-overview.md` §3(생김새·디테일은 그림, 입체 비율과 안 보이는 면은 Meshy).

### 4.4 다른 검토자의 2차 검토

**필수 항목이 10개 이상**이거나 사용자가 한 번이라도 누락을 지적한 종류의 에셋이면, 인벤토리를 쓴 작업과 분리된
검토자(다른 에이전트나 사람)가 **레퍼런스만 보고** 빠진 항목을 찾는다. 이유: 작성자가 스스로 검토하면 같은 누락을
반복한다.

### 4.5 서식 검사

```bash
python {{BLENDER_TOOLS_DIR}}/check_inventory.py --lint DOCS/art/3D/inventory/<Asset>.inventory.json --tokens {{STYLE_TOKENS_PATH}}
```

통과 예:

```
LINT 통과
```

실패 예(실제 출력):

```
LINT 실패 3건
  - F01: 필드 source 없음
  - F02: kind=auto인데 specs가 비어 있다 (검사가 하나도 돌지 않는다)
  - 스윕 빈칸: front 카테고리 3 (해당 없으면 "없음")
```

lint가 보는 것: id 중복, 필수 필드, `priority`/`confidence` 값, 필수 + 확인불가 + `unresolved_note` 없음, `check.kind`,
`auto` 인데 `specs` 비어 있음, 모르는 spec type, spec별 필수 필드, 필수 항목이 `visual` 인데 `why_visual` 없음, 스윕
누락·빈칸·없는 id. `--tokens` 를 주면 `materials` 를 후보 목록과 대조한다(`style-tokens.md` §6.3).

종료 코드: 0 통과, 1 실패.

## 5. 자동 검사 종류 (`check.specs[].type`)

모든 spec에 `part`(Blender 객체 이름)가 있어야 한다. 좌표는 `frame` 의 몸체 좌표, 단위 cm. `"frame": "body"` 를 단
spec은 내보낸 파일 모드(`--fbx`)에서 SKIP이다(내보낸 FBX/glTF에는 몸체 기준 좌표가 없다).

| type | 필수 필드 | 선택 필드 | 무엇을 보나 | 쓰는 곳 |
|---|---|---|---|---|
| `part` | (아래 중 하나 이상) | `dims_cm`, `tol_cm`, `origin_cm`, `tris_max`, `slots`, `collision_min` | 부품이 있는가. 크기, 원점, 삼각형 수, 재질 칸 목록(순서까지), 충돌 메시 개수. `.blend` 에서는 크기 1·회전 0(변환 적용)도 본다 | 모든 부품 |
| `boxes` | `frame`, `half_cm`, `centers` 또는 `grid` | `min_faces`(기본 1), `max_faces`, `material`, `expect_count` | 상자들(중심 + 반폭) 안에 **면 중심**이 몇 개 있는가. 재질로 좁힐 수 있다 | 패널 존재, 재질 영역, 대략의 위치 |
| `box_empty` | `frame`, `box_cm` (`[[최소xyz],[최대xyz]]`) | | 상자 안에 면이 하나도 없는가 | 비어 있어야 하는 안쪽 공간(배출 칸) |
| `depth` | `frame`, `front_box_cm`, `back_box_cm`, `min_delta_cm` | `front_material`, `back_material` | 앞 상자의 가장 앞 면(X)이 뒤 상자보다 `min_delta_cm` 이상 앞인가 | 테두리가 유리보다 앞, 인셋 깊이 |
| `islands` | `expect_count` | `axis`(0/1/2, 기본 2), `pitch_cm`, `pitch_tol_cm`(기본 0.3) | 부품 안의 서로 떨어진 덩어리 수와, 그 중심의 간격 | **반복 요소의 개수와 간격**(버튼, 슬랫, 눈금) |

- `grid` 형식: `{"start": [x,y,z], "pitch": [dx,dy,dz], "count": [nx,ny,nz]}`.
- `collision_min` 은 `--engine` 이 필요하다(엔진별 이름 규칙: `pipeline-overview.md` §4.3). 옛 이름 `ucx_min` 도 읽는다.
- 면 "중심"으로 세므로 큰 면(벽)은 중심이 상자 밖일 수 있다. 상자는 일부러 넉넉하게 잡는다. 목적은 "있다 / 개수가
  맞다 / 대략 그 자리다"이고, 정밀 치수는 `part` 가 맡는다.
- `islands` 는 덩어리가 서로 붙은 합친 메시에는 쓸 수 없다. 그때는 `visual` 로 두고 `why_visual` 에 이유를 적는다.

### 5.1 최상위 검사 (인벤토리에 있으면 언제나)

- `budget`: `parts` 의 삼각형 합계 ≤ `tris_max`, 재질 칸 합계(그리기 호출) ≤ `draw_calls_max`.
- `allowed_slots`: `parts` 의 재질 칸이 목록 안인가(FBX를 여러 개 읽어 붙은 `.001` 은 떼고 비교).
- Metallic: `.blend` 에서 Principled BSDF의 Metallic 값이 0.05~0.95 사이면 FAIL(텍스처가 연결돼 있으면 건너뜀,
  예외는 `metallic_mid_ok`). 노드는 이름이 아니라 **종류**로 찾는다(Blender UI가 한국어면 노드 이름이 번역된다,
  `blender-lessons.md`).

### 5.2 자동과 사람의 나눔

| 항목 | 자동 | 비고 |
|---|---|---|
| 크기, 변환 적용, 피벗 | 예 (`part`) | FBX 모드에서는 크기만 |
| 재질 칸 이름, Metallic 0/1 | 예 | 거칠기, Base Color 범위는 아직 없음 |
| 삼각형 수, 그리기 호출 | 예 | |
| 반복 요소 개수·간격 | 예 (`islands`, `boxes`) | 목록 밖 여분 요소는 못 찾음 |
| 인셋·돌출·앞뒤, 빈 공간, 영역 재질 | 예 (`depth`, `box_empty`, `boxes.material`) | |
| Bevel 적용 상태, 이름 접두사 | 아니오 | 시각 검사, 스타일 검사(`--style`) |
| 색감, 재질 표현, 형태 인상, 스타일 일관성, 모서리 모양, 무늬 | 아니오 (사람) | 확대 대조 시트 + 항목별 예/아니오 |

**"전체적으로 비슷한가"로 점수를 매기지 않는다.** VISUAL 항목도 항목마다 예/아니오를 적는다. 개수·간격·정렬은 눈
검사로 통과시키지 않고 숫자 검사를 쓴다.

## 6. Blender 검사 실행

프로젝트 루트에서 실행한다(`source.blend` 경로의 기준이 현재 폴더다. 다르면 `--root <dir>`).

```bash
# 작업 파일(.blend)을 열어 검사 (저장하지 않는다)
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --factory-startup --python-exit-code 1 -P {{BLENDER_TOOLS_DIR}}/check_inventory.py -- DOCS/art/3D/inventory/<Asset>.inventory.json --engine {{ENGINE_ID}} --tokens {{STYLE_TOKENS_PATH}}

# 내보낸 파일 폴더(source.fbx_dir)의 *.fbx, *.glb, *.gltf 전부를 빈 장면에 불러와 검사 (플래그 이름은 --fbx 그대로)
{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --factory-startup --python-exit-code 1 -P {{BLENDER_TOOLS_DIR}}/check_inventory.py -- DOCS/art/3D/inventory/<Asset>.inventory.json --fbx --engine {{ENGINE_ID}}
```

- `{{ENGINE_ID}}` 는 `unreal`, `unity`, `godot` 중 하나. 환경 변수 `GAMEDEV_ENGINE` 으로 줘도 된다. `--fbx` 에서는
  반드시 있어야 한다: Unity·Godot은 내보낼 때만 뿌리 객체를 Z축으로 -90° 돌리므로(엔진별 `blender-export.md`),
  검사기가 불러온 형상을 그만큼 되돌린 뒤 `dims_cm` 과 `islands` 를 잰다. 그래서 같은 인벤토리 숫자가 `.blend` 와
  내보낸 파일에서 함께 통과한다.
- 반드시 도우미의 `headless` 로 돌린다. 맨 `blender -b` 는 쓰지 않는다(낮은 우선순위로 띄워야 사용자의 터미널 입력이
  느려지지 않는다, `blender-setup.md` §5).
- `--python-exit-code 1` 이 있어야 검사 실패가 종료 코드로 나온다.
- 검사기는 파일을 읽기만 한다. `.blend` 는 열기만 하고 저장하지 않으며, 내보낸 파일은 빈 장면에 불러온다.
- glTF는 날카로운 모서리와 UV 경계에서 정점을 나눠 저장한다. 그대로 세면 상자 하나가 덩어리 6개가 된다(키트 검증
  실행에서 실제로 `덩어리 6개 (기대 1)` 이 나왔다). 그래서 `--fbx` 모드의 `islands` 는 같은 위치의 정점을 하나로 보고
  센다. 같은 실행에서 고친 뒤 결과: `[PASS  ] F01 islands 덩어리 1개, 간격 통과`, `합계 {'PASS': 5, 'SKIP': 1, 'VISUAL': 1}`,
  종료 코드 0(`.glb` 내보내기, `--engine unreal`).

출력 예(키트 검증 실행, Blender 5.2.3 LTS):

```
[PASS  ] F01                    part       Body 확인
[PASS  ] F01                    box_empty  상자 안 면 0
[PASS  ] F01                    islands    덩어리 1개, 간격 통과
[VISUAL] F02                    visual     compare 384px front render
[PASS  ] BUDGET                 tris       삼각형 합계 12 (최대 100)
[PASS  ] BUDGET                 draw_calls 그리기 호출(재질 칸 합) 1 (최대 2)
[PASS  ] MATERIAL               slots:Body 재질 칸 이름 통과
합계 {'PASS': 6, 'VISUAL': 1} (VISUAL = 사람 눈 검사 대상, SKIP = 이 모드에서 못 잼)
```

실패 예: `[FAIL  ] F01 part 충돌 godot 0 < 1`, `[FAIL  ] MATERIAL metallic:MI_Body Metallic 0.50 (0 또는 1이어야 함, 예외는 metallic_mid_ok)`.

| 종료 코드 | 뜻 | 할 일 |
|---|---|---|
| 0 | FAIL 없음 | VISUAL 항목을 대조 시트로 보고 예/아니오를 보고에 적는다 |
| 1 | FAIL 하나 이상 | §7 |
| 그 밖 / `ERROR: env BLENDER_EXE is not set ...` | 설정 문제 | `blender-setup.md` §1 |

검사기가 **통과만 하는 것이 아님**을 처음 한 번 확인한다: 사본에서 요소 하나를 옮기거나 개수를 바꾸면 그 항목이
FAIL이 되어야 한다.

## 7. 실패했을 때

1. `FAIL` 줄 목록을 만든다.
2. 고치고, 실패한 항목과 그 수정이 영향을 줄 수 있는 항목(같은 부품, 같은 영역)을 다시 본다(스크립트는 전체를
   돌리고 보고는 이 범위를 본다).
3. **같은 항목이 3번 실패하면** 모델러는 멈추고 Lead에게 사용자 질문으로 넘긴다. 이유: 같은 실패의 반복은 대개 기준
   (그림, 기획, 허용 오차) 자체의 충돌이고, 그 판단은 사용자 몫이다.
4. 사용자가 누락을 지적하면 먼저 인벤토리에 항목을 추가하고, 그다음 모델을 고친다. 새 유형이면 카테고리 표에도 행을
   더한다.

## 8. 허용 오차

기본은 위치 0.5 cm, 크기 1.0 cm(인벤토리 `tolerance` 에서 바꾼다). 소수점 아래까지 맞추지 않는다: 의미 있는
어긋남만 잡는다. 허용 오차는 **사용자 결정**이다(초안으로 시작해 실제 에셋 몇 개를 거쳐 정한다). 결정 전에는 문서에
`미정`으로 둔다.
