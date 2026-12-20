# 레퍼런스 그림 만들기

모든 3D 에셋(소품, 가구, 캐릭터 파츠)은 모델링 전에 **레퍼런스 그림**을 먼저 만들고 사용자가 승인한다. 이 문서는
그 그림을 만드는 도구, 시트 형식, 프롬프트 규칙, Meshy 입력으로 바꾸는 방법을 정한다.

## 1. 도구와 담당

- 도구: AI 도구의 이미지 생성 도구(켜는 법은 하네스 README 「역할과 모델」의 `image-generation`). Lead가 직접 부른다.
- 담당: **Lead**가 그리고, **사용자**가 고른다. 모델러는 그림을 만들지 않는다. 이유: 그림 승인은 스타일 결정이고,
  스타일 결정은 사용자 몫이다(`core/rules/shared.md` 의 design 규칙). 모델러가 그림을 만들면 자기 모델에 맞춘 그림을
  기준으로 삼게 된다.
- 결과 파일: `{{SOURCE_ART_DIR}}/Props/<Asset>/Concept/<Asset>_Sheet_v<N>.png`. 판 번호는 올리기만 하고 덮어쓰지
  않는다(이전 판과 비교할 수 있어야 한다).

## 2. 시트 형식

### 2.1 소품·가구 (기본)

한 장에 아래가 모두 들어간다.

1. **네 방향 모습**: 앞(FRONT), 왼쪽(LEFT), 뒤(BACK), 오른쪽(RIGHT). 직교 투영에 가깝게(원근 왜곡 적게), 같은
   크기·같은 높이·같은 조명.
2. **이름표**: 각 모습 **아래**에 `FRONT`, `LEFT`, `BACK`, `RIGHT` 글자.
3. **디테일 확대 칸**: 디테일이 몰린 곳(컨트롤 패널, 문 테두리, 손잡이)을 따로 크게 그린 칸 1~3개.
4. **배경**: 단색 회색. 그림자·바닥·소품 없음.
5. 물체는 하나. 사람, 손, 크기 비교용 다른 물건을 넣지 않는다.

같은 부분은 칸마다 높이가 2% 안에서 같아야 한다. 다르면 다시 그린다(이미지 생성 모델은 다각도 사이의 일관성을
보장하지 않는다: 같은 물체라도 뷰마다 버튼 개수나 테두리 유무가 달라질 수 있다).

### 2.2 캐릭터 파츠 (귀, 꼬리 등)

한 장에 FRONT, BACK, LEFT, RIGHT, 3/4 다섯 칸, 이름표와 구분선. 이름표 없는 다섯 칸 그림은 Meshy가 두 물체로
만들었다. 캐릭터 기본 몸 시트는 사용자가 준 그림을 쓴다. 이미지 생성으로 만든
기본 몸 레퍼런스는 쓰지 않는다(같은 문서 §0).

### 2.3 그림이 나온 뒤 Lead가 확인할 것

| 확인 | 실패하면 |
|---|---|
| 네 방향에서 같은 요소의 개수(버튼, 다리, 통풍구 칸)가 같다 | 그 방향만 다시 생성하거나 그 칸을 빼고 사용자에게 알린다 |
| 같은 부분의 높이가 칸마다 2% 안 | 다시 생성 |
| 이름표가 각 모습 아래에 있다 | 다시 생성 |
| 게임 기획 숫자(크기 비율, 칸 수)와 맞는다 | 맞지 않는 곳을 사용자에게 보여 주고 어느 쪽을 따를지 묻는다 |
| 배경이 단색이고 물체가 하나 | 다시 생성 |

확인한 뒤 사용자에게 보여 주고 고르게 한다. 미리보기 창에 띄우는 법은 Lead 규칙의 이미지 미리보기
줄(하네스마다 다르다)을 따른다. 사용자의 승인 문장과 날짜를 에셋 노트에 적는다.

## 3. 레퍼런스로 쓰면 안 되는 것

- **Blender 렌더, 모델 위에 그림을 겹친 것**: 모델을 모델과 비교하면 원래 그림에서 점점 멀어진다. 레퍼런스는
  언제나 승인된 그림이다.
- **다른 게임의 스크린샷, 공식 아트, 게임 안 아이템 그림**: 분석 자료로만 본다. 생성 입력, 스타일 전이 대상,
  기준 샘플, 모델링 목표로 쓰지 않는다. 특정 아이템을 재현하면 "스타일 참고"가 아니라 복제가 된다.
- **사용자가 "잘못 생성됐다"고 한 그림**: 같은 이름의 다른 판이라도 쓰지 않는다. 지울지는 사용자에게 묻는다.

## 4. 프롬프트 규칙

### 4.1 이름 금지

**게임 이름과 작품 이름을 프롬프트, 문서, 파일 이름에 쓰지 않는다.** "◯◯처럼" 같은 지시는 AI가 원작 디자인에
가깝게 만들도록 유도한다. 대신 프로젝트 규칙 블록(아래)으로 형태·색·디테일을 말로 적는다.

프로젝트가 참고하는 게임(`{{REFERENCE_GAMES}}`)과 사용자의 인상(`{{STYLE_IMPRESSION}}`)은 `DOCS/art/00_art-direction.md`
에만 적고, 그 문서에서 프로젝트 규칙으로 바꾼 결과만 프롬프트에 넣는다.

### 4.2 프로젝트 규칙 블록

`DOCS/art/00_art-direction.md` 의 「프롬프트 규칙 블록」 절에 아래 모양으로 둔다. 처음에는 초안이고, 사용자가 정한
문장만 확정으로 바꾼다. 매 프롬프트 끝에 이 블록을 붙인다.

```
[Project Art Rules]
Shape: <형태 언어 한 줄. 예: bold simple box-like masses; only the largest edges visibly rounded>
Panels: <면 나누기. 예: dark bands, feet and frames split the faces>
Color: <색 역할. 예: one low-saturation main color, 1-2 secondary, 1-2 accents on buttons and displays only>
Wear: <낡음 정도. 예: minimal; almost no rust, stains or dirt>
Detail: <디테일. 예: only identifying details, drawn large; skip the rest>
Views: front, left, back, right + close-up panels. Labels FRONT, LEFT, BACK, RIGHT under each view.
Background: plain grey. One object only. No text other than the labels.
```

- 분야별 블록(3D, 캐릭터, VFX)은 작업에 필요한 것만 넘긴다. 긴 지침을 매번 다 넘기면 문맥 비용이 커진다.
- 색은 `00_art-direction.md` 팔레트의 **이름**으로 말한다(예: "Cream", "Mint"). 수치(RGB)는 그림 도구가 지키지
  못하므로 넣지 않는다.

### 4.3 프롬프트 예 (소품)

```
A small countertop microwave oven, game prop reference sheet.
Front, left, back and right orthographic views in one row, each with its label (FRONT, LEFT, BACK, RIGHT)
centered under it. Two close-up panels on the right: the control panel and the door frame.
Same height and lighting in every view. Plain grey background, one object only.
[Project Art Rules]
...
```

## 5. Meshy 입력으로 바꾸기

Meshy는 **사용자가 웹에서** 만든다(API 금지, 이유는 `pipeline-overview.md` §1). Lead는 올릴 그림과 설정을 준비해
안내한다.

### 5.1 한 장 시트인가, 멀티뷰 네 장인가

| 경우 | 입력 | 이유 |
|---|---|---|
| 소품·가구 (기본) | **멀티뷰 4장**, 글자 없음. 시트에서 네 방향을 잘라 각각 한 장 | 각 방향을 따로 주면 Meshy가 입체를 더 잘 맞춘다 |
| 안쪽 디테일이 많은 것 (예: 엘리베이터 안) | **한 장 시트**, 각 모습 아래 `FRONT/LEFT/BACK/RIGHT` 이름표 | 이름표가 있어야 Meshy가 칸을 같은 물체의 다른 방향으로 읽는다 |
| 캐릭터 파츠 | 다섯 칸 한 장(이름표 + 구분선) | 위 2.2 |

이름표 없는 여러 칸 그림은 쓰지 않는다. Meshy가 칸마다 다른 물체로 만들었다.

### 5.2 올릴 파일 만들기

```
{{SOURCE_ART_DIR}}/Props/<Asset>/MeshyInput/Upload/<Part>/
    1_front.png
    2_back.png
    3_left.png
    4_right.png
```

- 순서: **앞이 첫 장**, 이어서 뒤, 왼쪽, 오른쪽. 파일 이름 앞 숫자가 올리는 순서다.
- 이 폴더에는 **승인된 그림만** 둔다. 후보나 실패작을 섞어 두면 사용자가 잘못 올린다.
- 자르기: 시트에서 각 모습을 같은 크기의 정사각형으로 자르고, 물체를 가운데 두고, 이름표 글자는 잘라 낸다.

### 5.3 사용자에게 안내할 Meshy 웹 설정

설정 이름은 Meshy 버전에 따라 바뀐다. 사용자가 다른 화면을 보고 있으면 그 화면을 기준으로 다시 맞춘다.

| 설정 | 값 | 이유 |
|---|---|---|
| 메뉴 | Image to 3D | 그림에서 만든다 |
| 모델 | 최신 모델(작성 시점 Meshy 7) | |
| Multi-View | 켬(멀티뷰일 때), 앞 → 뒤 → 왼쪽 → 오른쪽 순서로 올림 | 최대 4장 |
| Smart Topology | 끔 | Multi-View와 함께 쓸 수 없다. 블록아웃 용도라 토폴로지는 중요하지 않다 |
| Auto Split, Pose | 끔 | 부품을 멋대로 나누거나 자세를 바꾼다 |
| Image Enhancement | 끔(그림 품질이 충분하면) | 입력을 다시 그려 디테일이 바뀔 수 있다 |
| Texture | 없음 | 재질은 Blender에서 라이브러리로 입힌다 |
| "Generate Multi-View" (그림 한 장으로 다른 방향을 Meshy가 그리는 기능) | 쓰지 않음 | 승인되지 않은 그림이 생긴다 |
| 결과 | GLB + Quad Remesh FBX 를 받아 `{{SOURCE_ART_DIR}}/Props/<Asset>/Meshy/<Part>/` 에 둠 | |

- Meshy 웹 유료 플랜은 같은 입력으로 재생성 4번이 무료다. 마음에 안 들면 재생성을 먼저 권한다.
- Meshy의 높이 추정은 틀릴 수 있다(5 m 물체가 6.0 m로 나온 사례). 크기는 항상 기획 숫자로 다시 맞춘다
  (`modeling-method.md` §2).
- Remesh(자동 사각면)는 관절 고리를 만들지 않는다. 굽는 캐릭터의 납품 메시로 쓰지 않는다
  (`modeling-method.md` §5).

### 5.4 받은 파일 다루기

1. 원본은 손대지 않는다. 복사본을 만들고 원본의 SHA-256 을 노트에 적는다.
   ```
   python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <file>
   ```
2. 사용자 다운로드 폴더 경로는 문서에 적지 않는다(기계 경로). 프로젝트 안 복사본 경로만 적는다.
