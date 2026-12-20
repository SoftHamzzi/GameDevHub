# omp adapter

```sh
python setup.py --project /path/to/game --harness omp
```

See [BOOTSTRAP.md](../../BOOTSTRAP.md) for CLI and AI-led setup. The adapter renders `.omp/AGENTS.md`, shared rules, conditional rules, skills, named agents, LSP configuration, and the destructive-command extension. The project Git/MCP settings are separate from omp's user layer. `setup.py --verify` checks the combined installation.

- Role files carry explicit `tools`, `mcp`, `skills`, and `memory: false`. Only the Unreal explorer and QA roles receive `unreal-mcp`; explorer access is read-only by instruction and must also be read-only on the server when method restrictions are available.
- The four engine roles are explorer, worker, QA and reviewer. A single `heavy-worker.md` applies engine constraints for engine work and handles tooling outside it. Use the named roles rather than built-in agents with broader permissions.
- Setup registers `game-asset-hub` in `.omp/mcp.json` for the Lead, preserving other entries. Reload MCP after changing its config in a trusted project. Unreal MCP remains sourced from the engine's root `.mcp.json`; do not register it twice.
- `harness/omp/install.py user --home <directory> --values <project>/.hub/values.json` is optional and separate. Review the files before creating global settings. Setup never changes the user layer.

Additional references: [omp MCP and tools](https://github.com/can1357/oh-my-pi), [Tern settings](tern-setup.md), [rule syntax](facts.md) and [known issues](known-issues.md).
