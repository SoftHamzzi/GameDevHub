# Claude Code adapter

```sh
python setup.py --project /path/to/game --harness claude-code
```

Open the project in Claude Code, review permissions, and approve only servers you recognize. The adapter writes project `CLAUDE.md`, `.claude/agents`, `.claude/rules`, `.claude/skills`, and project hooks. `setup.py --verify` checks the same outputs without changing them.

- Agent frontmatter contains explicit `tools`. The two Unreal observers/executors permitted to use engine MCP are the Unreal explorer and QA roles; their named server grants do not replace method-level restrictions. Other agents, including the single `heavy-worker`, receive no MCP tools by default.
- Persistent subagent memory is disabled by not declaring a Claude Code `memory` scope. Do not enable memory or broader grants in hand edits without reviewing the changed role.
- `.mcp.json` contains project servers such as `unreal-mcp` and the setup-generated `game-asset-hub` registration. The installer preserves unrelated server entries. Check them with `claude mcp list` after approving them in the project.
- Optional user setup is separate (`harness/claude-code/install.py user --home <directory> --values <project>/.hub/values.json`). Review the files before writing global guidance.

See [BOOTSTRAP.md](../../BOOTSTRAP.md), [Unreal MCP](../../engines/unreal/mcp.md), and Claude Code's [subagents](https://code.claude.com/docs/en/sub-agents) and [MCP](https://code.claude.com/docs/en/mcp) documentation.
