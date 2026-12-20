/**
 * destructive-guard: blocks bash tool calls that recursively delete or wipe files or
 * discard git work (git stash/reset --hard/checkout/switch/restore/clean, rm -r,
 * Remove-Item -Recurse or wildcard, rmdir|rd|del /s, robocopy /MIR|/PURGE,
 * Directory.Delete(..., true), rmtree), including chained (; && || |), nested
 * (powershell -Command "...", cmd /c, bash -c) and path-invoked (git.exe) forms.
 * Git is guarded here because bash.gitGuard never sees a git invoked by path.
 *
 * Allowed only when the target (for git: the effective worktree) is proven to be
 * strictly inside the canonical OS temp dir (realpath, so junction escapes fail).
 * Env PI_DESTRUCTIVE_GUARD_NO_TEMP=1 disables that exception (smoke tests).
 *
 * NOT covered: the eval tool (Python/JS can delete anything), file edit/write tools,
 * script bodies, and command substitutions inside double quotes. This is a guard
 * against accidents, not a sandbox.
 */
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";

const SHELLS = new Set(["cmd", "powershell", "pwsh", "bash", "sh", "zsh"]);
const WRAPPERS = new Set([
	...SHELLS,
	"sudo", "env", "xargs", "time", "nohup", "command", "exec", "call",
	"if", "then", "else", "elif", "do", "while", "until",
]);
const PS_DELETERS = new Set(["remove-item", "ri", "rm", "del", "erase", "rd", "rmdir"]);
const CD = new Set(["cd", "chdir", "pushd", "set-location", "sl"]);
const PS_RECURSE = /^-r(e(c(u(r(se?)?)?)?)?)?$/i;
const UNIX_RECURSE = /^-[fivdIrRPx]*[rR][fivdIrRPx]*$/;
const CMD_SWITCH = /^\/[a-z]$/i;
const PAYLOAD_FLAG = /^(-[a-z]*c|-command|\/[ck])$/i;
const ENV_ASSIGN = /^[A-Za-z_][A-Za-z0-9_]*=/;
const GIT_VALUE_OPTS = new Set(["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env", "--attr-source"]);
const DOTNET_WIPES: [string, RegExp][] = [
	["Directory.Delete recursive", /Directory\]?(?:::|\.)Delete\s*\(\s*(["']?)([^"',)]*)\1\s*,\s*\$?true\b/gi],
	["rmtree", /\brmtree\s*\(\s*(["']?)([^"',)]*)\1/gi],
];

interface Env {
	/** Effective working directory, or null once a `cd` we cannot follow happened. */
	cwd: string | null;
	/** Canonical temp root, or null when the exception is disabled. */
	root: string | null;
}

const isFlag = (t: string) => t.startsWith("-") || CMD_SWITCH.test(t);
const lc = (p: string) => (process.platform === "win32" ? p.toLowerCase() : p);
const cmdName = (t: string | undefined) => path.win32.basename(t ?? "").toLowerCase().replace(/\.(exe|cmd|bat)$/, "");

/** Quote-aware split into statements of tokens. Quotes are removed; quoted text stays one token. */
function split(command: string): string[][] {
	const stmts: string[][] = [];
	let toks: string[] = [];
	let cur = "";
	let has = false;
	let quote = "";
	const endTok = () => {
		if (has) toks.push(cur);
		cur = "";
		has = false;
	};
	const endStmt = () => {
		endTok();
		if (toks.length) stmts.push(toks);
		toks = [];
	};
	for (let i = 0; i < command.length; i++) {
		const c = command[i];
		if (quote) {
			if (c === quote) quote = "";
			else cur += c;
		} else if (c === '"' || c === "'") {
			quote = c;
			has = true;
		} else if (c === "$" && command[i + 1] === "{") {
			const end = command.indexOf("}", i);
			const stop = end < 0 ? command.length : end + 1;
			cur += command.slice(i, stop);
			has = true;
			i = stop - 1;
		} else if (c === "$" && command[i + 1] === "(") {
			endStmt();
			i++;
		} else if (";|&\n\r`(){}".includes(c)) {
			endStmt();
		} else if (/\s/.test(c)) {
			endTok();
		} else {
			cur += c;
			has = true;
		}
	}
	endStmt();
	return stmts;
}

function expandTemp(target: string): string {
	return target.replace(
		/^(\$env:TEMP|\$env:TMP|%TEMP%|%TMP%|\$TEMP|\$TMPDIR|\$\{TMPDIR\})(?=[\\/]|$)/i,
		os.tmpdir().replace(/\\/g, "/"),
	);
}

/** realpath of the nearest existing ancestor plus the not-yet-existing tail. */
function canonical(p: string): string {
	const tail: string[] = [];
	for (let cur = p; ; ) {
		try {
			return path.join(fs.realpathSync.native(cur), ...tail.reverse());
		} catch {
			const parent = path.dirname(cur);
			if (parent === cur) return p;
			tail.push(path.basename(cur));
			cur = parent;
		}
	}
}

/** True only if `target` canonically resolves strictly inside the temp root. */
function inTemp(target: string, env: Env): boolean {
	if (!env.root) return false;
	const t = expandTemp(target);
	if (/^~|[$%]/.test(t)) return false;
	if (!path.isAbsolute(t) && env.cwd === null) return false;
	let abs = path.resolve(env.cwd ?? "", t);
	const wild = abs.search(/[*?]/);
	if (wild >= 0) abs = abs.slice(0, Math.max(abs.lastIndexOf("/", wild), abs.lastIndexOf("\\", wild)));
	const rel = path.relative(env.root, lc(canonical(abs)));
	return rel !== "" && !rel.startsWith("..") && !path.isAbsolute(rel);
}

const allInTemp = (targets: string[], env: Env) => (targets.length ? targets : ["."]).every(t => inTemp(t, env));

function psSwitchOn(flags: string[]): boolean {
	return flags.some(f => {
		const m = /^-([A-Za-z]+)(?::(.*))?$/.exec(f);
		if (!m) return f === "--recursive";
		if (m[2] !== undefined && /^\$?(false|0)$/i.test(m[2])) return false;
		return PS_RECURSE.test(`-${m[1]}`) || (m[2] === undefined && UNIX_RECURSE.test(f));
	});
}

function gitViolation(args: string[], env: Env, tainted: boolean): string | undefined {
	let dir = env.cwd;
	const extra: string[] = [];
	let j = 0;
	for (; j < args.length && args[j].startsWith("-"); j++) {
		const [name, eq] = args[j].split(/=(.*)/s);
		if (!GIT_VALUE_OPTS.has(name)) continue;
		const value = eq ?? args[++j] ?? "";
		if (name === "-C") {
			dir = /[$%]|^~/.test(value) || (dir === null && !path.isAbsolute(value)) ? null : path.resolve(dir ?? "", expandTemp(value));
		} else if (name === "--git-dir" || name === "--work-tree") {
			extra.push(value);
		}
	}
	const sub = args[j];
	const rest = args.slice(j + 1);
	let pattern: string | undefined;
	switch (sub) {
		case "stash":
			if (!["list", "show"].includes(rest[0])) pattern = "git stash";
			break;
		case "reset":
			if (rest.some(a => ["--keep", "--merge"].includes(a) || /^--ha(r(d)?)?$/.test(a))) pattern = "git reset --hard";
			break;
		case "checkout":
		case "switch":
			if (!rest.some(a => a === "--help" || a === "-h")) pattern = `git ${sub}`;
			break;
		case "restore":
			if (!rest.some(a => a === "--staged" || a === "-S") || rest.some(a => a === "--worktree" || a === "-W")) pattern = "git restore";
			break;
		case "clean":
			if (!rest.some(a => a === "--dry-run" || /^-[a-zA-Z]*n[a-zA-Z]*$/.test(a))) pattern = "git clean";
			break;
	}
	if (!pattern) return undefined;
	const proven = !tainted && dir !== null && [dir, ...extra].every(d => inTemp(d, env));
	return proven ? undefined : pattern;
}

/** Classifies one statement; returns the matched pattern name when it must be blocked. */
function statementViolation(tokens: string[], env: Env): string | undefined {
	let i = 0;
	let tainted = false;
	for (;;) {
		while (i < tokens.length && ENV_ASSIGN.test(tokens[i])) {
			if (/^GIT_/i.test(tokens[i])) tainted = true;
			i++;
		}
		const w = cmdName(tokens[i]);
		if (!WRAPPERS.has(w)) break;
		const rest = tokens.slice(i + 1);
		const k = SHELLS.has(w) ? rest.findIndex(t => PAYLOAD_FLAG.test(t)) : -1;
		if (k >= 0) {
			const payload = rest.slice(k + 1);
			return payload.length === 1 ? commandViolation(payload[0], env) : statementViolation(payload, env);
		}
		i++;
		while (i < tokens.length && (isFlag(tokens[i]) || (w === "env" && ENV_ASSIGN.test(tokens[i])))) i++;
	}
	if (i >= tokens.length) return undefined;
	const cmd = cmdName(tokens[i]);
	const args = tokens.slice(i + 1);
	const flags = args.filter(isFlag);
	const targets = args
		.filter(t => !isFlag(t))
		.concat(args.flatMap(t => /^-(?:literal)?path:(.+)$/i.exec(t)?.[1] ?? []));

	if (CD.has(cmd)) {
		const to = targets[0];
		env.cwd = to !== undefined && env.cwd !== null && !/[$%]|^~/.test(to) ? path.resolve(env.cwd, expandTemp(to)) : null;
		return undefined;
	}
	if (cmd === "git") return gitViolation(args, env, tainted);
	if (cmd === "robocopy") {
		if (!flags.concat(args.filter(t => t.startsWith("/"))).some(f => /^\/(mir|purge)$/i.test(f))) return undefined;
		const dest = args.filter(t => !t.startsWith("/") && !t.startsWith("-"))[1];
		return dest !== undefined && inTemp(dest, env) ? undefined : "robocopy /MIR";
	}
	if (!PS_DELETERS.has(cmd)) return undefined;
	let pattern: string | undefined;
	if (psSwitchOn(flags)) pattern = `${cmd} recursive`;
	else if (["del", "erase", "rd", "rmdir"].includes(cmd) && flags.some(f => f.toLowerCase() === "/s")) pattern = `${cmd} /s`;
	else if ((cmd === "remove-item" || cmd === "ri") && targets.some(t => /[*?]/.test(t))) pattern = "Remove-Item wildcard";
	return pattern && !allInTemp(targets, env) ? pattern : undefined;
}

function commandViolation(command: string, env: Env): string | undefined {
	for (const [pattern, re] of DOTNET_WIPES) {
		for (const m of command.matchAll(re)) if (!inTemp(m[2], env)) return pattern;
	}
	for (const tokens of split(command)) {
		const hit = statementViolation(tokens, env);
		if (hit) return hit;
	}
	return undefined;
}

/** Returns the matched pattern name when the command must be blocked, else undefined. */
export function findViolation(command: string, cwd: string, allowTemp = true): string | undefined {
	const root = allowTemp ? lc(canonical(path.resolve(os.tmpdir()))) : null;
	return commandViolation(command, { cwd: path.resolve(cwd), root });
}

export default function destructiveGuard(pi: ExtensionAPI) {
	pi.setLabel("Destructive Guard");
	pi.on("tool_call", async (event, ctx) => {
		const command = event.input.command;
		if (event.toolName !== "bash" || typeof command !== "string") return;
		const input = event.input.cwd;
		const cwd = typeof input === "string" && input ? path.resolve(ctx.cwd, input) : ctx.cwd;
		const pattern = findViolation(command, cwd, process.env.PI_DESTRUCTIVE_GUARD_NO_TEMP !== "1");
		if (pattern) {
			return {
				block: true,
				reason: `[destructive-guard] blocked: ${pattern}. Do not work around it; report blocked and ask the Lead.`,
			};
		}
	});
}
