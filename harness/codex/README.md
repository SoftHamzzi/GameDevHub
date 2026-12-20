# Codex adapter

```sh
python setup.py --project /path/to/game --harness codex
```

The adapter writes root `AGENTS.md`, `.codex/agents/*.toml`, project hooks/rules, and `.agents/skills`. It doesn't change `~/.codex/config.toml` or require a cloud agent. Use `setup.py --verify` to compare output. Test hooks with `python -B harness/codex/test_pattern_rules.py` from the hub checkout.

- The four engine roles use one shared role for complex work: `heavy-worker`. Supported Codex per-agent feature switches disable memories, apps, plugins and, for read-only/documentation roles, shell access. Sandbox/approval behavior still follows the parent. Keep role instructions and the least-privilege parent sandbox in place.
- `.hub/codex/lead-mcp.toml` is an **unapplied** snippet containing the engine MCP definitions and the GameAssetHub server produced by setup. It has real `command` and `args` values ready to inspect. Apply it only to a separate Lead-only configuration/session that will not delegate. Do not add the servers to the project config used by subagents, because they inherit parent MCP grants.
- If an existing Codex config already advertises global MCP servers, disable those for the delegation session yourself. This installer does not modify or audit your global account settings.

See [BOOTSTRAP.md](../../BOOTSTRAP.md) and Codex's [agent capability controls](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agent-file-schema) and [MCP reference](https://learn.chatgpt.com/docs/extend/mcp).
