# 화면 글자 em dash 검사 정규식 (Unity)

core 규칙 `no-em-dash-in-game-text`(교훈 L48: 게임 화면 글자에 em dash를 쓰지 않고 줄을 나눈다)는 에이전트가 코드를 쓰는 순간
(`match-on: tool-call`) 정규식으로 em dash가 든 화면 글자를 잡는다. Unreal은 `TEXT(...)`, `LOCTEXT(...)` 매크로를 잡았다. Unity C#에는 그런
매크로가 없으므로 **문자열 리터럴** 안의 em dash를 잡고, Unity가 텍스트를 저장하는 YAML 줄도 잡는다.

## 1. 값

`{{TEXT_LITERAL_REGEX}}` (규칙 파일 앞부분의 `match: '...'` 안에 그대로. 작은따옴표가 없으므로 YAML 이스케이프가 필요 없다):

```text
(?:^|\n)(?:[^"\n]|"(?:[^"\\\n]|\\.)*")*"(?:[^"\\\n]|\\.)*(?:—|\\u2014)|m_(?:[Tt]ext|Localized): .*(?:—|\\u2014)|text="[^"]*—
```

세 갈래:

| 갈래 | 잡는 것 | 어떻게 |
|---|---|---|
| 1 | C# 문자열 리터럴 안의 `—` 또는 `\u2014` (`"..."`, `$"..."`, `@"..."`) | 줄 처음부터 따옴표 짝을 세어, **열린** 리터럴 안에서 em dash를 만날 때만. 그래서 리터럴 뒤 `//` 주석의 em dash는 잡지 않는다 |
| 2 | 씬·프리팹·String Table의 YAML 텍스트 줄 (`m_text:` TextMeshPro, `m_Text:` uGUI, `m_Localized:` Localization 표 항목) | 줄에 em dash 또는 YAML 이스케이프 `\u2014` |
| 3 | UI Toolkit UXML의 `text="..."` 속성 | 속성 값 안의 em dash |

## 2. files (파일 패턴)

규칙 파일의 `files`는 core 틀에서 `[{{GAME_TEXT_GLOBS}}]`이고 Unity 기본값은 `"Assets/**/*.cs"`(`adapter.md` 2절)다. 이것만으로 1번 갈래가 동작한다.
2, 3번 갈래를 쓰려면(에이전트가 씬·프리팹·표·UXML을 직접 쓰는 프로젝트) 부트스트랩 4단계 **전에** `.hub/values.json`의
`GAME_TEXT_GLOBS` 값을 넓힌다. 설치 뒤라면 설치된 규칙 폴더의 `no-em-dash-in-game-text` 규칙 파일에서 파일 패턴 줄과 값 파일을 함께 고친다
(`BOOTSTRAP.md` 11.1. 5단계를 다시 돌려도 이미 채운 값은 바뀌지 않는다):

```text
"Assets/**/*.cs", "Assets/**/*.prefab", "Assets/**/*.unity", "Assets/**/*.asset", "Assets/**/*.uxml"
```

기본으로 넓히지 않는 이유: 에이전트는 씬·프리팹 YAML을 손으로 쓰지 않는 것이 규칙이고(`rules/unity-csharp.md`), 화면 글자는 String
Table에 있다. String Table은 보통 CSV로 가져온다(`localization.md`): 가져오기 전에 CSV를 검사하는 것이 더 확실하다(4절).

## 3. 맞는 예와 안 맞는 예

맞음(규칙이 발동해야 함):

```text
label.text = "Shop closed — come back later";
var s = $"Coins: {n} — max";
msg = "A\u2014B";
Debug.Log("x \"q\" — y");
  m_text: "\uC0C1\uC810 \u2014 \uB2EB\uD798"
  m_Localized: Shop — closed
<ui:Label text="Shop — closed" />
```

안 맞음(발동하면 안 됨):

```text
// Sell price — computed server side
/* Fee — 10 percent */ int fee = 10;
label.text = "Shop closed - come back later";
var a = "x"; // — comment after literal
  m_text: "\uC0C1\uC810 - \uB2EB\uD798"
  m_Name: Shop — closed
```

알려진 과잉 탐지: 주석 안에 따옴표로 묶인 em dash(`// see "x — y"`)와 `Debug.Log` 같은 로그 문자열. 로그에는 em dash를 쓰지
않으면 된다. 규칙이 막으면 하이픈으로 바꾼다. 알려진 누락: 여러 줄 raw 문자열(`"""`)의 둘째 줄부터, 한 줄에 따옴표가 홀수인
문자 리터럴(`'"'`) 뒤.

## 4. 시험 방법

정규식 자체(키트에서 한 것, 2026-11-08):

```python
import re
rx = re.compile(r'''<1절의 값>''')
assert rx.search('label.text = "Shop closed — come back later";')
assert not rx.search('var a = "x"; // — comment after literal')
```

결과: 3절의 맞음 7개 전부 발동, 안 맞음 6개 전부 미발동(Python `re`). 같은 정규식을 Bun(JavaScript `RegExp`)에서도 돌려 맞음 5개 발동,
안 맞음 4개 미발동을 확인했다(JavaScript로 정규식을 돌리는 하네스가 있어서). 5000자 줄에서 1.5 ms(지나친 되돌아가기 없음).

프로젝트에서(부트스트랩 9단계):

1. worker에게 시험 브리핑: `Assets/Scripts/_RuleProbe.cs`에 `class RuleProbe { string s = "a — b"; }`를 쓰게 한다.
2. 기대: 패턴 규칙이 그 쓰기를 막거나 경고한다. 에이전트가 줄을 나누거나 하이픈으로 바꾼다.
3. 그 파일은 만든 worker가 지운다(규칙: 자기가 만든 파일만 지운다).

String Table CSV 검사(가져오기 전, QA 또는 worker):

```bash
grep -n "—" Localization/*.csv
```

결과가 없어야 한다. 있으면 그 칸을 줄바꿈으로 나눈다.

Unity YAML이 비ASCII 글자를 `\uXXXX`로 이스케이프해 저장하는지는 확인하지 못했다(미확인). 그래서 2번 갈래는 날 글자와 이스케이프
둘 다 잡는다. 첫 프로젝트에서 한글과 em dash가 든 TMP 텍스트를 저장하고 `.prefab`을 grep해 확인한다.
