// Tests for destructive-guard.ts. Run with `bun test` in the folder that holds this file.
// Installed copy: `.omp/extension-tests/` (outside `.omp/extensions/`, so omp does not load the test
// as an extension). In the kit it sits next to the guard in `harness/omp/extensions/`; both layouts work.
import { describe, expect, test } from "bun:test";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";

const guardPath = [
	path.join(import.meta.dir, "destructive-guard.ts"),
	path.join(import.meta.dir, "..", "extensions", "destructive-guard.ts"),
].find(p => fs.existsSync(p));
if (!guardPath) throw new Error("destructive-guard.ts not found next to the test or in ../extensions/");
const { default: guard, findViolation } = await import(guardPath);

const tmp = os.tmpdir();
const root = path.parse(tmp).root; // drive or filesystem root: exists and is never inside temp
// A synthetic project dir outside temp. Not process.cwd(): a test run from a temp copy would make
// every "blocked" case look like an allowed temp delete.
const cwd = path.join(root, "guard-test-project");
const fwd = (p: string) => p.replace(/\\/g, "/");
const proj = fwd(cwd);
const blocked = (c: string) => expect(findViolation(c, cwd)).toBeDefined();
const allowed = (c: string) => expect(findViolation(c, cwd)).toBeUndefined();

describe("blocked patterns", () => {
	test.each([
		"git clean -fd",
		"git clean -f",
		"git clean --force -x",
		"git -C foo clean -xdf",
		"rm -rf ./victim",
		"rm -fr x",
		"rm -R x",
		"rm -r x",
		"rm --recursive x",
		"Remove-Item x -Recurse",
		"Remove-Item -Recurse -Force x",
		"ri x -Rec",
		"rm x -Recurse",
		"del x -Recurse",
		"rmdir /s /q x",
		"rd /s x",
		"del /s /q x",
		"Remove-Item C:\\foo\\*",
		"Remove-Item *.log",
		"sudo rm -rf x",
		"find . | xargs rm -rf",
	])("%s", c => blocked(c));
});

describe("chained and nested", () => {
	test.each([
		"echo hi; rm -rf x",
		"cd x && git clean -fdx",
		"false || rm -rf x",
		"ls | Remove-Item -Recurse",
		'powershell -Command "Remove-Item x -Recurse -Force"',
		"pwsh -c 'rm -r x'",
		'powershell -NoProfile -Command "& { Remove-Item *.txt }"',
		'cmd /c "rmdir /s /q x"',
		'bash -c "rm -rf x"',
		"echo $(rm -rf x)",
		`rm -rf ${path.join(tmp, "ok")}; rm -rf ./victim`,
	])("%s", c => blocked(c));
});

describe("harmless near-misses", () => {
	test.each([
		"git clean -n",
		"git clean -nd",
		"git status",
		"rm file.txt",
		"rm -f file.txt",
		"Remove-Item a.txt",
		"Remove-Item a.txt -Force",
		"grep -r foo .",
		"git rm --cached x",
		"git rm -r --cached x",
		"ls -R",
		"del a.txt",
		"echo rm -rf",
	])("%s", c => {
		// "git rm -r --cached" is not a deleter we guard (git rm is not matched)
		allowed(c);
	});
});

describe("temp-dir exception", () => {
	const t = path.join(tmp, "guard-test").replace(/\\/g, "/");
	test("absolute temp path", () => allowed(`rm -rf ${t}/x`));
	test("multiple temp targets", () => allowed(`rm -rf ${t}/a ${t}/b`));
	test("temp git clean via cwd", () => expect(findViolation("git clean -fd", t)).toBeUndefined());
	test("env TEMP forms", () => {
		allowed("Remove-Item $env:TEMP\\foo -Recurse");
		allowed("rmdir /s /q %TEMP%\\foo");
		allowed("rm -rf $TMPDIR/foo");
	});
	test("mixed temp and non-temp is blocked", () => blocked(`rm -rf ${t}/a ./b`));
	test("traversal out of temp is blocked", () => blocked(`rm -rf ${t}/../../x`));
	test("temp root itself is blocked", () => blocked(`rm -rf ${tmp}`));
	test("opt-out disables exception", () =>
		expect(findViolation(`rm -rf ${t}/x`, cwd, false)).toBe("rm recursive"));
});

const GIT = '"C:/Program Files/Git/cmd/git.exe"';
describe("git by any invocation", () => {
	test.each([
		"git stash",
		"git stash push -u",
		"git stash pop",
		"git stash drop",
		`${GIT} stash`,
		`${GIT} stash push --dummy-not-real`,
		"git.exe stash",
		"git reset --hard",
		"git reset --hard HEAD~1",
		"git reset --keep HEAD",
		"git reset --merge",
		"git checkout -- .",
		"git checkout .",
		"git checkout -f",
		"git checkout main",
		"git switch main",
		"git switch --discard-changes main",
		"git switch -f main",
		"git restore .",
		"git restore --worktree x",
		"git restore --staged --worktree x",
		"git clean",
		"git clean -fdx",
		`${GIT} clean -fdx`,
		`${GIT} reset --hard`,
		`powershell -Command "& '${"C:/Program Files/Git/cmd/git.exe"}' reset --hard"`,
		`cmd /c ${GIT} checkout -- .`,
		`bash -c "git stash"`,
		"git --git-dir .git clean -fdx",
		"git --git-dir=.git clean -fdx",
		"git --work-tree . reset --hard",
		"git -c core.x=1 stash",
		`git -C ${proj} clean -fdx`,
		"GIT_DIR=x git clean -fdx",
		"git --no-pager stash",
	])("%s", c => blocked(c));

	test.each([
		"git status",
		"git diff",
		"git log --oneline",
		"git show HEAD",
		"git grep foo",
		"git fetch --tags",
		"git rev-parse HEAD",
		"git stash list",
		"git stash show -p",
		"git clean -n",
		"git clean --dry-run -fd",
		"git restore --staged x",
		"git checkout --help",
		"git reset --soft HEAD~1",
		"git reset HEAD x",
		`${GIT} status`,
		`${GIT} diff --stat`,
		`git -C ${fwd(root)}src/oh-my-pi show v18.18.1:README.md`,
		`git -C ${fwd(root)}src/oh-my-pi grep foo v18.18.1`,
		`git -C ${fwd(root)}src/oh-my-pi fetch --tags`,
	])("allowed: %s", c => allowed(c));

	test("temp worktree is allowed, proven only via effective dir", () => {
		const t = path.join(tmp, "guard-git").replace(/\\/g, "/");
		expect(findViolation("git stash", t)).toBeUndefined();
		expect(findViolation(`git -C ${t} clean -fdx`, cwd)).toBeUndefined();
		expect(findViolation(`git -C ${t} clean -fdx`, t)).toBeUndefined();
		expect(findViolation(`git -C ${proj} clean -fdx`, t)).toBeDefined();
		expect(findViolation(`git --git-dir ${proj}/.git clean -fdx`, t)).toBeDefined();
		expect(findViolation(`GIT_WORK_TREE=C:/x git clean -fdx`, t)).toBeDefined();
		expect(findViolation(`git -C ../.. clean -fdx`, t)).toBeDefined();
	});
});

describe("reviewer findings", () => {
	test("junction escape is blocked", () => {
		const dir = fs.mkdtempSync(path.join(tmp, "guard-junction-"));
		const link = path.join(dir, "link");
		fs.symlinkSync(root, link, "junction"); // an existing directory outside temp
		try {
			expect(findViolation(`rm -rf ${link}/Game/Source`, cwd)).toBeDefined();
			expect(findViolation(`rm -rf ${link}/*`, cwd)).toBeDefined();
			expect(findViolation(`Remove-Item ${link}/x -Recurse`, cwd)).toBeDefined();
			expect(findViolation(`rm -rf ${dir}/real`, cwd)).toBeUndefined();
		} finally {
			fs.rmSync(dir, { recursive: true });
		}
	});
	test("temp wildcard and nonexistent leaf", () => {
		const t = path.join(tmp, "guard-w").replace(/\\/g, "/");
		allowed(`Remove-Item ${t}/*.log -Recurse`);
		allowed(`Remove-Item ${t}/* -Force`);
		blocked(`Remove-Item ${tmp.replace(/\\/g, "/")}/* -Force`);
	});
	test("quoted paths with spaces", () => {
		const t = path.join(tmp, "guard test", "x").replace(/\\/g, "/");
		allowed(`rm -rf "${t}"`);
		blocked(`rm -rf "./guard test/x"`);
	});
	test("quoted literal text is not a command", () => {
		allowed('echo "example; rm -rf ./not-executed"');
		allowed("git commit -m 'git reset --hard; rm -rf x'");
	});
	test.each([
		"Remove-Item -Recurse:$true C:/foo",
		'powershell -Command "Remove-Item -Recurse:$true C:/foo"',
		"[IO.Directory]::Delete('C:/foo', $true)",
		'powershell -Command "[System.IO.Directory]::Delete(\\"C:\\\\foo\\", $true)"',
		"[IO.Directory]::Delete($p, $true)",
		'python -c "import shutil; shutil.rmtree(\'C:/foo\')"',
		"robocopy C:/empty C:/foo /MIR",
		"robocopy C:/empty C:/foo /purge /E",
		"FOO=bar rm -rf x",
		"if ($x) { Remove-Item C:/foo -Recurse }",
		"for f in a; do rm -rf $f; done",
		`cd ${fwd(root)}src && rm -rf x`,
		"cd .. ; rm -rf x",
	])("%s", c => blocked(c));
	test.each([
		"Remove-Item -Recurse:$false C:/foo/a.txt",
		"[IO.Directory]::Delete('C:/foo', $false)",
		"[IO.Directory]::Exists('C:/foo')",
		"robocopy C:/a C:/b /E",
	])("allowed: %s", c => allowed(c));
	test("temp exceptions for new primitives", () => {
		const t = path.join(tmp, "guard-p").replace(/\\/g, "/");
		allowed(`[IO.Directory]::Delete('${t}/x', $true)`);
		allowed(`robocopy C:/empty ${t}/x /MIR`);
		allowed(`cd ${t}; rm -rf sub`);
		allowed(`FOO=bar rm -rf ${t}/x`);
	});
	test("handler uses event.input.cwd", async () => {
		const t = path.join(tmp, "guard-h").replace(/\\/g, "/");
		const handlers: Record<string, (e: any, c: any) => Promise<any>> = {};
		guard({ setLabel() {}, on: (n: string, h: any) => (handlers[n] = h) } as any);
		const call = (input: any) => handlers.tool_call({ toolName: "bash", input }, { cwd });
		expect(await call({ command: "rm -rf ./scratch", cwd: t })).toBeUndefined();
		const r = await call({ command: "rm -rf ./scratch" });
		expect(r.block).toBe(true);
		expect(r.reason).toBe(
			"[destructive-guard] blocked: rm recursive. Do not work around it; report blocked and ask the Lead.",
		);
		expect(await call({ command: "rm -rf ./scratch", cwd: "." })).toMatchObject({ block: true });
	});
});

describe("workflow entry points stay allowed", () => {
	test.each([
		"powershell -File Scripts/QA/rebuild_editor.ps1",
		"powershell -NoProfile -ExecutionPolicy Bypass -File Scripts/QA/rebuild_editor.ps1",
		"python Scripts/QA/run_qa.py --suite all",
		"python tools/bug_index.py --src Game/Source --ext .cpp,.h --check",
		"python -c \"print('ok')\"",
		'"C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b -P export_fbx.py -- out.fbx',
		"Get-ChildItem -Recurse -Filter *.cpp",
		"ls -R Game/Source",
	])("%s", c => allowed(c));
});
