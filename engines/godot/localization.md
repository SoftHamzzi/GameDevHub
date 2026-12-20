# Godot 현지화 (번역 표)

출처(실제 설치로 확인 안 함, 미확인):
https://docs.godotengine.org/en/stable/tutorials/i18n/localization_using_spreadsheets.html,
https://docs.godotengine.org/en/stable/tutorials/i18n/internationalizing_games.html,
https://docs.godotengine.org/en/stable/tutorials/i18n/localization_using_gettext.html.

## 1. 기본값: CSV 번역 표 + 키

| 선택 | 기본 | 이유 |
|---|---|---|
| 형식 | CSV(`res://locale/strings.csv`) | 표 하나라 사용자(디자이너)가 스프레드시트로 보고 고치기 쉽다. 외부 도구 불필요 |
| 키 | 대문자 ID(`TEAM_WIPED`) | 문서 권장. 원문을 고쳐도 키가 그대로라 번역이 안 끊긴다 |
| 코드 | `tr("TEAM_WIPED")`, Control 노드는 `text`에 키를 그대로 넣음(자동 번역) | 엔진 기본 |
| 대안 | gettext PO | 번역 회사·도구(Poedit, Weblate)가 PO를 원할 때. 복수형·문맥이 많을 때 |

## 2. 표 형식

`{{GODOT_PROJECT_DIR}}/locale/strings.csv` (UTF-8, BOM 없음, LF):

```csv
keys,_note,ko,en
TEAM_WIPED,"전멸 화면, 두 줄","팀 전멸
모든 물건을 잃었습니다","Team wiped out
All items were lost."
SHOP_CLOSED,,상점 닫힘,Shop closed
```

- 첫 줄: `keys`, 그 뒤 언어 열(`ko`, `en`, ...: Godot이 아는 로캘 코드). `_`로 시작하는 열(`_note`)은 설명용이라 가져오지 않는다.
- 쉼표·줄바꿈·큰따옴표가 든 칸은 큰따옴표로 감싸고, 칸 안 큰따옴표는 `""`로 쓴다.
- 화면 글자에 em dash를 쓰지 않는다. 두 문장은 칸 안 줄바꿈으로 나눈다(교훈 L48, `text-regex.md`).
- Excel은 CSV를 UTF-8로 저장하지 않는다. LibreOffice나 Google Sheets를 쓴다(출처 문서 경고).
- 복수형(`?plural` 열)과 문맥(`?context` 열)은 Godot 4.6부터. 그런 줄은 자동 번역이 안 되고 `tr_n()`/`tr()`로 직접 부른다.

## 3. 가져오기와 등록

1. CSV를 `res://locale/`에 두면 Godot이 번역으로 가져와 옆에 `strings.ko.translation`, `strings.en.translation`을 만든다
   (생성물, gitignore `*.translation`). 가져오기는 Lead의 `refresh` 또는 열린 에디터.
2. 등록: 프로젝트 설정 Localization > Translations에 `.translation` 파일들을 추가한다. 문서 한쪽은 가져올 때 자동으로 추가된다고
   하고 다른 쪽은 직접 등록하라고 한다(미확인). 그래서 `project.godot`에 직접 적어 둔다:
   ```ini
   [internationalization]
   locale/translations=PackedStringArray("res://locale/strings.ko.translation", "res://locale/strings.en.translation")
   ```
   (미확인: 키 이름과 형식. 에디터에서 한 번 등록한 뒤 `project.godot`에 생긴 줄을 이 문서에 맞게 확인한다.)
3. 기본 언어: `locale/fallback`(번역이 없을 때)과 게임 시작 시 `TranslationServer.set_locale("ko")`. 플레이어 선택은 저장 데이터에.

**주의:** 프로젝트 안 **모든** CSV를 번역으로 가져오는 것이 기본이다. 데이터 CSV를 프로젝트 안에 두면 번역 표가 되어 버린다.
데이터는 `.tres`로 두고(`data-driven.md`), 꼭 CSV가 필요하면 그 파일 가져오기 설정을 "Keep File"로 바꾼다(미확인 이름).

## 4. 코드에서

```gdscript
label.text = tr("SHOP_CLOSED")              # 코드에서 직접
$Title.text = "TEAM_WIPED"                  # Control은 키를 넣으면 자동 번역 (auto_translate_mode 기본 상속)
var msg := tr("COINS_LEFT").format({"n": coins})   # 값 끼우기: 표에 "남은 동전 {n}개"
```

- 서버가 화면 글자를 보내지 않는다. **키와 값**(`"COINS_LEFT", {"n": 3}`)을 보내고 각 클라이언트가 자기 언어로 바꾼다.
- 글꼴: Godot 기본 글꼴에는 한글이 없다(미확인). 한글 글꼴(예 Noto Sans KR, OFL)을 `res://fonts/`에 넣고 프로젝트 설정
  GUI > Theme > Custom Font 또는 기본 테마에 지정한다. 없으면 한글이 네모로 나온다.

## 5. 문자열 모으기 (POT 생성)

- 에디터 Project Settings > Localization > Template Generation(4.x에서 "POT Generation"이라고도 함)에 장면·스크립트를 넣고 Generate.
  `tr()` 호출과 Control `text`를 모은다. **에디터 전용**이라 Lead가(또는 사용자가) 한다(미확인 4.7 메뉴 이름).
- 명령줄로 모으는 공식 옵션은 조사에서 찾지 못했다(미확인). CSV 기본 흐름에서는 작업자가 새 화면 글자를 추가할 때 **같은
  변경에서** `strings.csv`에 키 줄을 추가하는 규칙으로 대신한다. 검토자는 `tr("` / `text = "` 의 새 키가 CSV에 있는지 grep으로 본다:

```bash
grep -rhoE 'tr\("[A-Z0-9_]+"\)' {{GODOT_PROJECT_DIR}}/src | sed -E 's/tr\("(.*)"\)/\1/' | sort -u > /tmp/used_keys.txt
cut -d, -f1 {{GODOT_PROJECT_DIR}}/locale/strings.csv | tail -n +2 | sort -u > /tmp/csv_keys.txt
comm -23 /tmp/used_keys.txt /tmp/csv_keys.txt   # 예상: 빈 출력. 나온 키는 표에 없는 키
```

(여러 줄 칸이 있는 CSV에서는 `cut`이 둘째 줄을 키로 오인한다. 그 줄들은 결과에서 무시하거나 Python `csv` 모듈로 읽는다.)

- PO를 쓰는 경우: POT를 에디터로 만들고 `msginit --locale=ko --input=messages.pot --output=ko.po`, 갱신은
  `msgmerge --update --backup=none ko.po messages.pot`(gettext 도구, Windows는 Git for Windows나 별도 설치, 미확인).

## 6. 시험

- 특정 언어로 실행: `"{{GODOT_EXE}}" --path {{GODOT_PROJECT_DIR}} --language ko` (`-l`). QA 시나리오나 화면 캡처에 쓴다.
- 자동 시험(2단계, 정상 경로): `TranslationServer.set_locale("en")` 뒤 `tr("SHOP_CLOSED")`가 키 자체가 아닌 값인지(빠진 번역
  찾기). 문장 내용 자체는 단언하지 않는다(원문은 사용자가 바꾼다).
- 의사 현지화(pseudolocalization, 글자가 길어져도 UI가 버티는지): 프로젝트 설정 Internationalization > Pseudolocalization
  (미확인 경로).
