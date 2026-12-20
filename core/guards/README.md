# guards: destructive-command guard spec

The project shares one working tree between the user and every agent. A model that "cleans up" can wipe
other people's uncommitted work, so every harness installs a guard that blocks destructive shell commands
before they run. The rule text agents read is in `core/rules/shared.md` ("Shared working tree",
"Destructive-guard"); this folder is the machine-readable side.

`destructive.spec.json` is the single source. Each harness adapter implements it in its own hook form
(`harness/README.md` §7) and must pass every case in it.

## Format (`destructive.spec.json`)

| Key | Meaning |
|---|---|
| `message` | Exact block message. `{pattern}` is the matched pattern `name` (for `<cmd> recursive` / `<cmd> /s` the lowercased command, e.g. `rm recursive`, `rmdir /s`). |
| `temp_exception` | When a destructive command is still allowed (every target strictly inside the canonical OS temp dir) and the env var that turns this off. |
| `parsing` | How a command line is split: statements, quotes, env assignments, wrappers, shell payloads (`-c`, `-Command`, `/c`), command name by basename (`git.exe` by full path is `git`), `cd` tracking. |
| `patterns` | What is blocked. `name` is what the message shows; `rule` says when it matches. |
| `not_covered` | Known gaps. A guard prevents accidents; it is not a sandbox. |
| `case_tokens` | Tokens used in `cases`: `{TMP}`, `{PROJ}`, `{ROOT}`. An implementation's test replaces them before running. |
| `case_defaults` | `cwd` and `temp_exception` for a case that does not set them. |
| `cases` | `{command, expect: "block" or "allow", cwd?, temp_exception?, reason?}`. `reason`, when present, is the exact pattern name the block must report. |

Not in `cases` because it needs file system setup: a junction (or symlink) inside temp that points outside
temp must not count as temp. Implementations test it themselves (for example a test that creates such a
junction and expects a block).

## What an implementation must do

1. Look at every shell tool call before it runs (whatever the harness calls its shell tool). The command is
   the tool input's command string; the working directory is the tool input's `cwd` when given (resolved
   against the session directory), else the session directory.
2. Block with the exact `message` when a pattern matches and the temp exception does not apply. Never ask
   the user to approve instead: the rule is "report blocked and ask the Lead".
3. Pass every case in `cases` with the tokens filled.
4. Keep the guard on in every session of the project (project scope, not only one user's settings).

Implementations and how each harness registers its guard: `harness/README.md` §8.

## Known limitations

- The temp exception needs a literal path. A target written with a shell variable is not expanded, so it does
  not count as temp and the command is blocked: PowerShell `Remove-Item -Recurse $env:TEMP\x` is blocked, while
  the same command with the literal temp path (`<home>\AppData\Local\Temp\x`) is allowed. This fails
  safe (a block, never a wrong allow). Write the literal path when a recursive delete in temp is intended.
