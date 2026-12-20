# Godot: 화면 글자 em dash 정규식 (`{{TEXT_LITERAL_REGEX}}`)

규칙 원본: `core/rules/conditional/no-em-dash-in-game-text.md`(교훈 L48). 이 규칙은 패턴 규칙(`match-on: tool-call`)이라 에이전트가 쓰는 글(도구 입력)이
정규식에 맞으면 규칙 본문이 끼어든다. 정규식은 "화면에 나올 글자 안의 em dash(—, U+2014)"만 잡고, 주석이나 문서의 em dash는
잡지 않아야 한다.

## 1. 값

```
"[^"\n]*—[^"\n]*"|\x27[^\x27\n]*—[^\x27\n]*\x27|,[^,"\n]*—
```

세 갈래:

| 갈래 | 잡는 것 | Godot에서 나오는 곳 |
|---|---|---|
| `"[^"\n]*—[^"\n]*"` | 큰따옴표 문자열 안의 em dash | `.gd`/`.cs` 문자열, `tr("...")`, `.tscn`의 `text = "..."`, `.tres` 문자열, `.po`의 `msgstr "..."`, CSV의 따옴표 칸 |
| `\x27[^\x27\n]*—[^\x27\n]*\x27` | 작은따옴표 문자열(`\x27` = `'`) | GDScript `'...'` 문자열 |
| `,[^,"\n]*—` | 쉼표 뒤 따옴표 없는 칸 | 번역 CSV(`keys,ko,en`)의 칸 |

`'` 대신 `\x27`를 쓴 이유: 규칙 틀이 `match: '{{TEXT_LITERAL_REGEX}}'`(YAML 작은따옴표)라서 값 안에 `'`가 있으면 YAML이
깨진다. `\x27`는 JavaScript와 Python 정규식 모두에서 `'`와 같다(하네스가 어느 쪽으로 돌려도 같다).

한계(알고 쓰는 것):

- 세 겹 따옴표 문자열(`"""..."""`)과 여러 줄 문자열은 줄 단위라 못 잡는다. 화면 글자는 번역 표에 두는 규칙(`localization.md`)이라
  드물다.
- 주석 안에 따옴표 쌍과 em dash가 함께 있으면 잡힌다(거짓 양성). 규칙 본문이 한 번 끼어들 뿐 막지는 않는다.
- 쉼표 갈래는 코드 줄의 `foo(a, b — c)` 같은 경우도 잡는다. GDScript 코드에 em dash가 들어갈 일이 거의 없어 둔다.

## 2. 적용 파일 (`{{GAME_TEXT_GLOBS}}`)

```
"{{GODOT_PROJECT_DIR}}/**/*.gd", "{{GODOT_PROJECT_DIR}}/**/*.cs", "{{GODOT_PROJECT_DIR}}/**/*.tscn", "{{GODOT_PROJECT_DIR}}/**/*.tres", "{{GODOT_PROJECT_DIR}}/locale/**/*.csv", "{{GODOT_PROJECT_DIR}}/locale/**/*.po"
```

`DOCS/`, `addons/`, `.godot/`는 넣지 않는다(화면 글자가 아님, 또는 남의 코드).

## 3. 맞는 예 / 안 맞는 예

실제로 돌린 결과(Python `re`, 2026-11-09, 11개 모두 기대대로; 같은 정규식을 Bun(JavaScript)에서도 5개로 확인):

| 줄 | 맞음? |
|---|---|
| `label.text = tr("팀 전멸 — 모든 물건을 잃었습니다")` | 맞음 |
| `msg = '준비 — 시작'` | 맞음 |
| `text = "상점 — 닫힘"` (`.tscn`) | 맞음 |
| `msgstr "팀 전멸 — 다시"` (`.po`) | 맞음 |
| `TEAM_WIPED,팀 전멸 — 모든 물건을 잃었습니다,Team wiped — all lost` (CSV) | 맞음 |
| `TEAM_WIPED,"팀 전멸 — 잃음, 다시",x` (CSV 따옴표 칸) | 맞음 |
| `# fee math — see plan` (주석) | 안 맞음 |
| `print("ok") # note — later` | 안 맞음 |
| `label.text = tr("TEAM_WIPED")` | 안 맞음 |
| `TEAM_WIPED,팀 전멸\n모든 물건을 잃었습니다,Team wiped` (줄바꿈으로 나눔: 올바른 방법) | 안 맞음 |
| `text = "1–2"` (en dash) | 안 맞음 |

## 4. 시험 방법

정규식을 바꿨으면 위 표를 다시 돌린다.

```bash
python -c "import re,sys; rx=re.compile(r'\"[^\"\n]*—[^\"\n]*\"|\x27[^\x27\n]*—[^\x27\n]*\x27|,[^,\"\n]*—'); [print(bool(rx.search(l)), l) for l in sys.stdin.read().splitlines()]" < samples.txt
```

Windows에서는 먼저 `export PYTHONUTF8=1`(bash) 또는 `$env:PYTHONUTF8=1`(PowerShell): 기본 코드 페이지로 읽으면 `—`가 깨져 전부
`False`가 된다. 이 명령은 Git Bash에서 `PYTHONUTF8=1`로 위 11줄을 넣어 돌려 기대대로 나온 것을 확인했다(2026-11-09).

`samples.txt`에 위 표의 줄을 한 줄씩 넣는다. 예상: 앞 6줄 `True`, 뒤 5줄 `False`. 하나라도 다르면 정규식을 고치기 전 상태로
되돌리고 원인을 적는다. 설치 뒤 실제 규칙이 끼어드는지는 AI 도구에서 위 "맞음" 줄 하나를 `.gd` 파일에 쓰게 해 보고 규칙 본문이
나타나는지로 확인한다(미확인: 패턴 규칙이 어느 도구 입력에 반응하는지는 하네스와 판에 따름, 하네스 README 「알려진 차이」).
