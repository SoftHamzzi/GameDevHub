# Unreal 현지화 (게임 글자를 번역 표로)

게임에 언어가 둘 이상일 때만 필요하다. 어떤 언어를 지원하고, 원본 언어가 무엇이고, 번역 문구가 무엇인지는 **설계**다
(`DOCS/design/`, 사용자가 정함). 이 문서는 기술만 준다. 출처: 예시 프로젝트에서 `DOCS/plan/F3_새엘리베이터.md` U6·U11(:309-320),
`예시 프로젝트에서/Config/Localization/*.ini`, `Config/DefaultGame.ini:18-20`.

아래에서 `<Native>`는 원본 문화(예: `ko`), `<Other>`는 다른 문화(예: `en`)다. 문화가 더 있으면 `CulturesToGenerate=` 줄을 더한다.

## 1. 원칙

- 화면 글자는 모두 `FText`: C++은 `LOCTEXT`/`NSLOCTEXT`, 데이터는 DataTable·DataAsset의 `FText` 속성. 화면 글자를 `FString`으로
  조립하면 번역 표에 모이지 않는다.
- 숫자·이름을 끼우는 글자는 `FText::Format(LOCTEXT("FloorFmt", "{0}F"), N)`. 글자 조각을 이어 붙이지 않는다(번역 어순이 다르다).
- 화면 글자에 em dash 금지(교훈 L48, `text-regex.md`).
- 번역 문구는 Lead가 사용자에게 받은 대로 넣는다. 에이전트가 번역을 지어 확정하지 않는다(설계 규칙).

## 2. 설정 파일 (`{{UE_PROJECT_DIR}}/Config/Localization/`)

대상 이름 `Game` 하나. 네 파일이 같은 `[CommonSettings]` 머리를 쓴다:

```ini
[CommonSettings]
SourcePath=Content/Localization/Game
DestinationPath=Content/Localization/Game
ManifestName=Game.manifest
ArchiveName=Game.archive
NativeCulture=<Native>
CulturesToGenerate=<Native>
CulturesToGenerate=<Other>
```

`Game_Gather.ini`(글자 모으기):

```ini
[GatherTextStep0]
CommandletClass=GatherTextFromSource
SearchDirectoryPaths=Source/{{UE_GAME_MODULE}}
FileNameFilters=*.h
FileNameFilters=*.cpp
FileNameFilters=*.inl
ShouldGatherFromEditorOnlyData=false

[GatherTextStep1]
CommandletClass=GatherTextFromAssets
IncludePathFilters=Content/<글자가 있는 에셋 폴더나 파일>/*
ExcludePathFilters=Content/Localization/*
PackageFileNameFilters=*.uasset
ShouldGatherFromEditorOnlyData=false
SkipGatherCache=false

[GatherTextStep2]
CommandletClass=GenerateGatherManifest

[GatherTextStep3]
CommandletClass=GenerateGatherArchive
bPurgeOldEmptyEntries=true
```

`Game_Import.ini`(번역 넣기), `[CommonSettings]`에 `PortableObjectName=Game.po` 추가:

```ini
[GatherTextStep0]
CommandletClass=InternationalizationExport
bImportLoc=true
LocalizedTextCollapseMode=IdenticalNamespaceAndSource
POFormat=Unreal
```

`Game_Export.ini`(새 원문을 PO로 내보내기): Import와 같고 `bImportLoc=true` 대신 `bExportLoc=true`,
`ShouldPersistCommentsOnExport=true`. **반드시 모으기+넣기 뒤에** 돌린다. 먼저 돌리면 PO에 이미 있던 번역을 표에 넣기 전에
PO를 다시 써서 잃는다.

`Game_Compile.ini`(게임이 읽는 `.locres` 만들기), `[CommonSettings]`에 `ResourceName=Game.locres`, `bSkipSourceCheck=false`,
`bValidateFormatPatterns=true`, `bValidateSafeWhitespace=false` 추가:

```ini
[GatherTextStep0]
CommandletClass=GenerateTextLocalizationResource
```

`IdenticalNamespaceAndSource`를 쓰는 이유: 에셋 글자는 키가 자동 생성되어 사람이 알아볼 수 없다. 네임스페이스와 원문이 같으면
같은 항목으로 맞춘다.

## 3. 패키지 설정 (`Config/DefaultGame.ini`)

```ini
[/Script/UnrealEd.ProjectPackagingSettings]
InternationalizationPreset=EFIGSCJK
+CulturesToStage=<Native>
+CulturesToStage=<Other>
```

`InternationalizationPreset`은 패키지에 넣을 ICU 언어 데이터 묶음이다. 한국어·일본어·중국어가 있으면 `EFIGSCJK`.
영어·유럽어만이면 더 작은 `EFIGS`. `미확인`: https://dev.epicgames.com/documentation/en-us/unreal-engine/localization-overview-for-unreal-engine

## 4. 실행 (Lead, 에디터를 닫고)

모으기 → 넣기 → 컴파일을 한 번에(`Config/Localization/Game_GatherAndCompile.bat` 같은 한 줄로 두면 다시 돌리기 쉽다):

```bash
"{{UE_ROOT}}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "{{PROJECT_ROOT}}/{{ENGINE_PROJECT_FILE}}" -run=GatherText \
  -config="Config/Localization/Game_Gather.ini;Config/Localization/Game_Import.ini;Config/Localization/Game_Compile.ini" \
  -unattended -nop4 -nosplash -NullRHI -stdout
```

새 원문을 번역할 차례면 이어서 `-config="Config/Localization/Game_Export.ini"`로 한 번 더 → `Content/Localization/Game/<Other>/Game.po`에
`msgstr ""`인 새 항목이 생긴다 → Lead가 사용자에게 받은 번역을 채운다 → 처음 명령을 다시 돌린다.

- `-config` 경로는 `.uproject` 폴더 기준이다.
- 에디터를 닫는 이유: 에디터가 열고 있는 에셋·`.locres`와 파일을 다툰다(`editor-lifecycle.md` §4).
- 기대: 종료 코드 0, 로그에 `Error:` 줄 없음, `Content/Localization/Game/<Native>/Game.locres`와 `<Other>/Game.locres`가 새 시각으로
  생김(`ls -l`로 시각 확인).
- 확인: `grep -c "msgstr \"\"" Content/Localization/Game/<Other>/Game.po`. 파일 머리(첫 항목)도 `msgstr ""`이므로 기대값은 1이다.
  1보다 크면 번역이 빠진 항목이 있다. em dash 확인: `grep -c "—" Content/Localization/Game/*/Game.po` → 0.

## 5. 게임 안 언어 바꾸기

- 저장: `UCLASS(config=GameUserSettings)` 설정 객체의 `Culture` 문자열, 고르면 `SaveConfig()`. 판 진행과 무관한 컴퓨터별 값.
- 고르기 규칙(순수 함수로 두고 시험): 저장 값이 지원 문화면 그것 → 아니면 OS 언어
  (`FInternationalization::Get().GetDefaultLanguage()`의 언어 부분, `ko-KR`→`ko`) → 아니면 대체 문화. 지원 목록과 대체 문화는
  설정 값(`DefaultGame.ini`)이다.
- 적용: `UGameInstance::Init`에서 `FInternationalization::Get().SetCurrentCulture(...)`. **에디터(`GIsEditor`)에서는 부르지
  않는다**: 에디터 UI 언어까지 바뀐다. 시험은 고르기 함수를 직접 부르고, 문화를 바꾼 시험은 끝에 되돌린다(예시 프로젝트에서
  `UI/GameLanguageSettings.cpp`).
- 위젯은 `FInternationalization::Get().OnCultureChanged()`를 받아 다시 그린다.
- 패키지·`-game` 실행에서만 실제 번역이 보인다. 확인 행은 `-game`으로 띄워 설정 화면에서 언어를 바꾸고 스크린숏(사람 확인
  필요: 글자가 잘리지 않는지, 글꼴). 명령줄 `-culture=<Other>`도 있지만 게임이 `Init`에서 저장 값으로 다시 정하면 덮인다.

## 6. 글꼴

한국어·일본어·중국어는 엔진 기본 글꼴(Roboto)에 글자가 없어 네모로 나온다. 글꼴 에셋(Composite Font)에 그 언어 글꼴을 넣고
위젯이 그 글꼴을 쓰게 한다. 글꼴 파일 사용권을 확인한다(사용자가 정함).

### 6.1 글꼴을 명령줄(헤드리스)로 가져오기: 배운 것

원본 프로젝트가 글꼴(UI 스타일 계획 U1 §2)을 스크립트로 가져오며 막혔던 것이다. 새 프로젝트도 같은 순서를 따른다.

1. **원본 파일과 사용권:** 글꼴 TTF와 사용권 파일을 `SourceArt/Fonts/<이름>/`에 둔다. 같은 폴더 `README`에 받은 곳 URL, 날짜, 사용권(예: OFL)을 적는다. 사용권은 사용자가 정한다.
2. **임베딩 허용(`fsType`) 확인:** TTF `OS/2` 표의 `fsType`이 포함(embedding)을 막지 않는지 스크립트로 읽어 확인하고 값을 계획 문서에 적는다(`fontTools`가 없으면 바이트를 직접 읽는 짧은 함수).
3. **두 단계로 나눈다.**
   - 1단계 가져오기: **에디터 모드 실행**(커맨들릿 아님): `UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<script> -ScriptErrorsAreFatal -unattended -nosplash -nop4 -NullRHI -abslog=<log> -FORCELOGFLUSH`. 이유: 글꼴 면(`UFontFace`)을 가져오면 `PostEditChangeProperty`가 Slate를 쓰는데, 커맨들릿(`-run=pythonscript`)에는 Slate가 없어 실패한다(원본 `FontFace.cpp:214-225`).
   - 2단계 검증: `<PREFIX>_VERIFY_ONLY=1` 환경 변수를 주고 커맨들릿(`-run=pythonscript -script=...`)으로 디스크에서 다시 읽어 확인한다. 아무것도 저장하지 않는다.
4. 가져오기: `unreal.FontFileImportFactory`, 글꼴 면 로딩 정책 **`INLINE`**(에셋에 글꼴 데이터를 담아 패키지 때 따로 찾지 않게 한다). 합성 글꼴(Composite Font)에는 기본 글꼴 면 뒤에 **대체(fallback) 글꼴 면**을 둬서 주 글꼴에 없는 글리프를 받게 한다.
5. 확인 행: 한글이 네모(두부, U+10FFFD 모양)가 아닌지 렌더 시험으로 본다. 자동 확인은 에셋이 로드되고 면 개수·로딩 정책이 기대와 같음까지, 글꼴의 **느낌**은 `사람 확인 필요`.

UI 쪽 절차는 `core/workflow/ui-workflow.md`.
