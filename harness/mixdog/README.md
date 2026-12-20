# Mixdog adapter

```sh
python setup.py --project /path/to/game --harness mixdog
```

Files are rendered under `.hub/mixdog/`: role sources, project workflow, code rules, local plugin and `SETUP_PROMPT.md`. The CLI does not operate the desktop app. Review the prompt in a trusted project conversation and apply the requested groups. `setup.py --verify` checks the on-disk package, not desktop state.

- Use the four scoped engine role definitions. Mixdog already has a `heavy-worker`, so the project workflow gives that single role the engine/tooling instructions instead of creating a duplicate. The folder package records a tool boundary and disabled-memory policy; only the read role has a native strict read permission. Keep global persistent memory off for delegated work. Do not turn on every built-in or grant blanket desktop access.
- `.hub/mixdog/game-asset-hub.json` is an **unapplied** `add_mcp_server` payload containing the expected stdio command and config path. Add and scope it only in a separate Lead-only project/session. Mixdog scoping is project-level; never treat it as a per-subagent MCP allowlist. Do not enable MCP in a delegating project. Use the Engine MCP prompt group only under the same Lead-only condition.
- Model provider sign-in and global permissions remain user decisions. The project installer does not store credentials or change machine settings.

See [BOOTSTRAP.md](../../BOOTSTRAP.md), the [adapter blocks](blocks.md), and Mixdog's [public releases](https://github.com/tribgames/mixdog/releases).
