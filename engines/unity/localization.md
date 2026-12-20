# Unity 현지화

## 1. 도구: Localization 패키지

- 패키지 `com.unity.localization`(Unity 6.3에서는 패키지 1.5.x, 미확인. Unity 6000.7부터는 엔진 모듈 `Unity.Localization`
  네임스페이스로 옮겨졌다는 문서가 있다). 설치: Window > Package Manager, 또는 `Packages/manifest.json`에 추가(Lead가 패키지 변경 후
  `{{LEAD_BUILD_CMD}} --mode restart --save`).
- 출처: https://docs.unity3d.com/Packages/com.unity.localization@1.5/manual/StringTables.html ,
  https://docs.unity3d.com/Packages/com.unity.localization@1.5/manual/CSV.html ,
  https://docs.unity.com/en-us/engine/6000.7/manual/localization/translations/import-export-table-collections.md (미확인: 실행 안 함).

## 2. 구조

| 개념 | 뜻 | 위치(권장) |
|---|---|---|
| Locale | 언어(`ko`, `en`) | `Assets/Localization/Locales/` |
| String Table Collection | 키 목록 + 언어별 String Table | `Assets/Localization/Tables/<Area>` (예 `UI`, `Items`) |
| 키 | `area.thing.state` 같은 ASCII 이름 | 예 `shop.closed.title` |
| Smart String | `{score}` 같은 자리를 채우는 항목(키마다 Smart 켜기) | 표 편집기 |

- 코드: `LocalizedString` 필드(`[SerializeField] LocalizedString title;`)를 두고 `GetLocalizedStringAsync()` 또는 `StringChanged`
  이벤트로 받는다. UI 컴포넌트에는 `Localize String Event`를 붙인다.
- 문서 기본 언어는 `{{DOC_LANGUAGE}}`이지만 게임 글자의 원본 언어는 설계 문서가 정한다. 설계 문서의 글을 그대로 쓴다(설계가 준 대로).
- 화면 글자에 em dash를 쓰지 않는다(교훈 L48). 두 줄이 필요하면 값 안에 줄바꿈을 넣는다.

## 3. 에이전트가 표를 고치는 방법: CSV 왕복

String Table은 `.asset` YAML이라 손으로 고치면 깨지기 쉽다. 그래서 글은 CSV로 다룬다.

1. 내보내기(사용자 또는 Lead가 에디터에서 한 번): String Table Collection 창 > Export > CSV → `{{UNITY_PROJECT_DIR}}/Localization/<Area>.csv`
   (저장소에 커밋, `Assets/` 밖). CSV에는 키, ID, Smart 표시, 언어별 값, 주석 열이 있고 variant는 빠진다.
2. worker가 CSV를 고친다(키 추가, 값 수정). 키 ID 열은 새 행에서 비워 둔다(가져올 때 Unity가 채운다, 미확인).
3. 가져오기 전에 em dash 검사(`text-regex.md` 4절).
4. 가져오기: String Table Collection 창 > Import > CSV(사용자 또는 Lead). 스크립트로 하려면 Editor 코드에서
   `UnityEditor.Localization.Plugins.CSV.Csv.ImportInto(reader, collection)` / `Csv.Export(writer, collection)`를 쓴다(API 이름은 1.5
   문서, 미확인). 메뉴 스크립트 전체는 5.3절.
5. 가져온 뒤 `.asset` 변경을 CSV와 같이 커밋한다.

XLIFF도 지원한다(번역 업체용). PO 파일은 기본 지원이 없다(미확인).

## 4. 시험

- 규칙 단계: 없음(글은 데이터).
- 표시 단계: PlayMode 시험 하나가 언어를 바꾸고(`LocalizationSettings.SelectedLocale = ...`) 한 UI 키가 그 언어의 값으로 바뀌는지
  본다. 값 문자열 자체가 아니라 키와 언어를 단언한다.
- 글이 화면에 맞는지, 잘리지 않는지는 `사람 확인 필요`.

## 5. 끝까지 해 보는 예: 한국어·영어, 표 `UI`

전부 **미확인**: 실제 Unity에서 만들거나 돌리지 않았다. 메뉴·API 이름은 1.5 문서 기준이다. 처음 따라 할 때 다른 곳을 이
절에 고쳐 적는다. 언어 목록과 글은 예시다. 실제 언어와 글은 설계 문서가 정한다(설계가 준 대로, 이 키트는 글을 짓지 않는다).

### 5.1 처음 설정 (Lead, 에디터 열림)

1. 패키지 `com.unity.localization` 설치 → `{{LEAD_BUILD_CMD}} --mode restart --save`.
2. Edit > Project Settings > Localization > **Create**. 저장 위치 `Assets/Localization/LocalizationSettings.asset`.
3. 같은 창 **Locale Generator**: `Korean (ko)`, `English (en)` 선택 → Generate Locales, 폴더 `Assets/Localization/Locales/`.
   결과: `Korean (ko).asset`, `English (en).asset`.
4. Locale Selectors: 기본 목록 그대로 두고, **Project Locale**(원본 언어)을 설계 문서의 원본 언어로 고른다.
5. Window > Asset Management > Localization Tables > **New Table Collection**: 종류 String Table Collection, 이름 `UI`, 언어 둘
   다 체크, 폴더 `Assets/Localization/Tables/UI/`. 결과: `UI.asset`(모음), `UI Shared Data.asset`, `UI_ko.asset`, `UI_en.asset`.
6. 커밋: 위 `.asset`과 `.meta` 전부.

### 5.2 CSV (worker가 고친다)

처음 한 번 Lead가 표 `UI` > Export > CSV로 `{{UNITY_PROJECT_DIR}}/Localization/UI.csv`(프로젝트 폴더 안, `Assets/` 밖)를
만든다. **머리줄은 그 내보내기가 쓴 것을 그대로 둔다**(열 이름은 판마다 다를 수 있다, 미확인). 예상 모양(예시 글):

```csv
Key,Id,Korean(ko),English(en)
shop.closed.title,,가게가 닫혔습니다,The shop is closed
shop.sale.done,,판매 완료,Sold
shop.sale.coins,,{coins}코인을 받았습니다,You got {coins} coins
```

- 새 행의 `Id`는 비워 둔다(가져올 때 Unity가 채운다, 미확인).
- `{coins}` 같은 자리가 있는 키는 표 편집기에서 Smart를 켠다(CSV의 Smart 열이 있으면 그 열에 표시).
- 쉼표나 줄바꿈이 든 값은 큰따옴표로 감싼다. 두 줄은 값 안의 줄바꿈으로. em dash 금지(`text-regex.md` 4절로 검사).

### 5.3 가져오기 스크립트 (worker가 한 번 만든다, Lead가 돌린다)

`Assets/Editor/Localization/LocalizationCsv.cs`(`Editor` 폴더라 플레이어 빌드에서 빠진다):

```csharp
using System.IO;
using UnityEditor;
using UnityEditor.Localization;
using UnityEditor.Localization.Plugins.CSV;
using UnityEngine;

namespace {{GAME_NAMESPACE}}.EditorTools
{
    public static class LocalizationCsv
    {
        static string CsvPath(string table) =>
            Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Localization", table + ".csv");

        [MenuItem("Tools/Localization/Import UI CSV")]
        public static void ImportUi() => Import("UI");

        public static void Import(string table)
        {
            var collection = LocalizationEditorSettings.GetStringTableCollection(table);
            if (collection == null) throw new FileNotFoundException("String Table Collection not found: " + table);
            using (var reader = new StreamReader(CsvPath(table)))
                Csv.ImportInto(reader, collection);
            AssetDatabase.SaveAssets();
            Debug.Log("Imported " + CsvPath(table));
        }
    }
}
```

- 돌리기(에디터를 바꾸는 명령이라 Lead): 메뉴 Tools > Localization > Import UI CSV, 또는
  `unity command script eval "{{GAME_NAMESPACE}}.EditorTools.LocalizationCsv.Import(\"UI\"); return 0;" --project-path P`.
- 확인: 콘솔에 `Imported .../Localization/UI.csv`, `git status`에 `UI Shared Data.asset`·`UI_ko.asset`·`UI_en.asset` 변경. CSV와
  같이 커밋한다.
- 게임 코드가 asmdef를 쓰고 이 파일도 asmdef 안에 둘 때는 그 Editor asmdef가 `Unity.Localization.Editor`를 참조해야 한다(미확인).

### 5.4 화면에서 쓰기와 시험

- UI 글자(TextMeshPro)에 컴포넌트 **Localize String Event**를 붙이고 String Reference를 `UI` / `shop.closed.title`로, Update
  String 이벤트를 그 글자의 `text`에 잇는다.
- PlayMode 시험(정상 경로, 4절):

```csharp
using System.Collections;
using NUnit.Framework;
using UnityEngine.Localization.Settings;
using UnityEngine.TestTools;

namespace {{ENGINE_TEST_FILTER}}.Localization
{
    public class LocaleSwitchTests
    {
        [UnityTest]
        public IEnumerator SelectLocale_English_TableReturnsEnglishEntry()
        {
            yield return LocalizationSettings.InitializationOperation;
            var en = LocalizationSettings.AvailableLocales.GetLocale("en");
            LocalizationSettings.SelectedLocale = en;
            var op = LocalizationSettings.StringDatabase.GetTableAsync("UI");
            yield return op;
            Assert.That(op.Result.LocaleIdentifier.Code, Is.EqualTo("en"));
            Assert.That(op.Result.GetEntry("shop.closed.title"), Is.Not.Null);
        }
    }
}
```

  글 내용이 아니라 언어 코드와 키가 있는지를 단언한다(글은 바뀔 수 있는 데이터). PlayMode 어셈블리가 `Unity.Localization`을
  참조해야 한다(`testing.md` 2절 PlayMode asmdef의 `"references"`에 더한다, 미확인).
- 글이 화면에 맞는지, 잘리지 않는지는 `사람 확인 필요`.
