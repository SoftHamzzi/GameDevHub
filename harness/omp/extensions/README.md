# destructive-guard 확장

omp 확장(`.omp/extensions/*.ts`)으로, 에이전트의 `bash` 호출에서 되돌릴 수 없는 명령을 실행 전에 막는다. 공통 스펙
[`core/guards/destructive.spec.json`](../../../core/guards/destructive.spec.json)의 omp 구현이다. 스펙을 바꾸면 이 가드와 시험도
같이 바꾸고, 스펙의 시험 사례를 모두 통과하는지 본다([`core/guards/README.md`](../../../core/guards/README.md)).

- 막는 것: 재귀 삭제(`rm -r`, `Remove-Item -Recurse` 또는 와일드카드, `rmdir /s`, `del /s`,
  `robocopy /MIR`·`/purge`, `[IO.Directory]::Delete(..., $true)`, `shutil.rmtree`)와 작업 트리를 지우는 git
  명령(`stash`, `reset --hard/--keep/--merge`, `checkout`, `switch`, `restore`(작업 트리), `clean`). git을
  전체 경로(`"C:/Program Files/Git/cmd/git.exe"`)나 `powershell -Command`, `bash -c` 안에서 불러도 막는다.
- 허용하는 것: OS 임시 폴더 안의 대상만 가리키는 삭제(정션으로 밖을 가리키면 막힘), 읽기 전용 git(`status`,
  `diff`, `stash list`, `clean -n` 등).
- 막히면 에이전트에게 돌아가는 말: `[destructive-guard] blocked: <이유>. Do not work around it; report blocked and ask the Lead.`

왜 있나: 공유 작업 트리에는 다른 에이전트와 사용자의 커밋 안 한 작업이 함께 있다. 하위 에이전트 한 명의
`git stash`나 `git checkout .` 한 번이 그 작업을 모두 지운다. 규칙 글(`RULES.md` 「Shared working tree」)만으로는
모델이 "정리"하려다 어기는 일이 있어, 실행 단계에서 막는다(교훈 목록 `docs/lessons.md`).

## 설치 (부트스트랩 4단계)

| 키트 파일 | 프로젝트 위치 | 이유 |
|---|---|---|
| `harness/omp/extensions/destructive-guard.ts` | `.omp/extensions/destructive-guard.ts` | omp가 이 폴더의 `.ts`를 확장으로 읽는다. 내용은 고치지 않는다(프로젝트 문자열 없음). |
| `harness/omp/extensions/destructive-guard.test.ts` | `.omp/extension-tests/destructive-guard.test.ts` | `extensions/` 안에 두면 omp가 시험 파일도 확장으로 읽으려 한다. 그래서 바깥 폴더. |

시험 파일은 자기 옆(`./destructive-guard.ts`) 또는 `../extensions/destructive-guard.ts`에서 가드를 찾는다.
키트 안과 설치 뒤 모두 그대로 돈다.

## 확인 (부트스트랩 9단계)

프로젝트 루트에서(폴더를 경로로 넘긴다. omp 내장 bash는 `cd`를 거부하므로 `cd`를 쓰지 않는다):

```bash
BUN_BE_BUN=1 omp test ./.omp/extension-tests/
```

omp 실행 파일이 bun을 품고 있어서 `BUN_BE_BUN=1`이면 bun처럼 돈다. bun이 따로 깔려 있으면
`bun test ./.omp/extension-tests/`도 같다.

기대 출력(2026-11-08, bun 1.4.4):

```text
 140 pass
 0 fail
 161 expect() calls
Ran 140 tests across 1 file.
```

실패 처리:
- `destructive-guard.ts not found` → 두 파일을 위 표의 위치에 두었는지 본다.
- `fail`이 1개 이상 → 가드나 시험을 고치지 말고 그대로 Lead에게 보고한다. 시험의 "blocked" 기대가 깨졌다면
  가드가 무엇인가를 통과시키고 있다는 뜻이다.
- omp 안에서 `/extensions`를 열어 `destructive-guard`가 보이는지도 확인한다(안 보이면 `.omp/extensions/` 위치 문제).

시험의 가짜 프로젝트 폴더는 `<드라이브 루트>/guard-test-project`이고(실제로 만들지 않음), `process.cwd()`를 쓰지
않는다. 임시 폴더 안의 복사본에서 시험을 돌리면 `process.cwd()`가 임시 폴더라 "막혀야 할" 명령이 모두 허용으로
보이기 때문이다. 정션 시험은 임시 폴더 안에 드라이브 루트를 가리키는 정션을 만들었다가 지운다.
