# GameDevHub

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/downloads/)
**English** · [한국어](README.ko.md)

Set up a game project for AI-assisted development without handing the AI control of your design, editor, or release. GameDevHub installs scoped agent roles, a plan-to-QA workflow, and local tools in your existing game repository.

```mermaid
flowchart LR
    Hub[GameDevHub] --> Flow[Workflow and agent roles]
    Hub --> Guard[Architecture and hygiene guards]
    Hub --> Asset[GameAssetHub MCP]
    Hub --> Map[ProjectMap dashboard]
```

## Quick start

Install **Python 3.11+** and **Git**. Create the game in your engine first and run the following from the GameDevHub checkout:

```sh
python setup.py --project "/path/to/game" --harness omp
```

```powershell
.\bootstrap.ps1 --project 'C:/Projects/ExampleGame' --engine unreal --harness claude-code
```

Omit `--engine` to detect it or run `python setup.py` for the interactive wizard. The setup enables [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) and [ProjectMap](tools/project_map/README.md) by default. Use `--skip-asset-hub-clone` to render offline, and `--verify` with the same options to check without writing. For AI-led setup, direct your agent to [BOOTSTRAP.md](BOOTSTRAP.md). Start a new engine project with the [Unreal day-one checklist](docs/ue-day1-checklist.md).

## Engines and harnesses

| Engines | Supported harnesses |
| --- | --- |
| [Unreal Engine](engines/unreal/adapter.md) · C++ and editor Python | [omp](harness/omp/README.md) · [Claude Code](harness/claude-code/README.md) |
| [Unity](engines/unity/adapter.md) · C# | [Codex](harness/codex/README.md) · [Mixdog](harness/mixdog/README.md) |
| [Godot](engines/godot/adapter.md) · GDScript and C# guidance | All four work with all three engines |

omp and Claude Code get project MCP registration. Codex and Mixdog get explicit Lead-only setup snippets because their project/session-level MCP controls are not subagent isolation boundaries. See [permission details](BOOTSTRAP.md#4-connect-live-tools).

## Key safeguards

- **Humans own decisions.** Keep design approval, editor lifecycle, and release actions with the Lead. Plans define what QA can verify and what still needs a human.
- **Least privilege.** Use explicit role tool lists and server allowlists where enforceable. One `heavy-worker` handles complex engine and non-engine work. Don't delegate from a session whose MCP grants carry into child agents.
- **Check expensive mistakes early.** Gate broad include growth, friend sprawl, unregistered runtime asset paths, and numbered Content folders. Use `-AgentMode` only in an isolated Unreal generator copy.
- **Keep operations local.** The ProjectMap server binds to loopback. Bootstrap does not start an editor, change global harness settings, stage changes, or commit. Review generated files before sharing them, particularly machine-local configs.

## Directory map

| Path | What's inside |
| --- | --- |
| [`core/`](core/) | Workflows, skills, rules, roles, art/audio guidance, destructive-command guard |
| [`engines/`](engines/) | Engine adapters, code constraints, and tooling |
| [`harness/`](harness/) | Four installers and harness-specific configuration |
| [`templates/project/`](templates/project/) | Project rules, status, design, plan, and art templates |
| [`tools/`](tools/) | Renderer, architecture and hygiene checks, ProjectMap, and tests |
| [`docs/`](docs/) | Installation guidance and workflow safeguards |
| [`examples/`](examples/) | Editable values and a small fictional project example |

## License

[MIT](LICENSE) · © 2026 SoftHamzzi
