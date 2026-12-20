# Bootstrap a game project

Use `setup.py` directly, call it through `bootstrap.ps1` on Windows, or hand this page to your Lead agent. **All three paths run the same installer**. No game project, application login, global harness settings, editor launch, or Git commit is created by setup.

## 0. Prerequisites

- GameDevHub checkout (for example, `C:/Tools/GameDevHub`) and a separate game project directory.
- Python 3.11+, Git on `PATH`, the chosen engine/harness, and optionally Blender. Set `BLENDER_EXE` when Blender is not discoverable.
- Create the project using the engine before running setup. The CLI detects `.uproject`, `ProjectSettings/ProjectVersion.txt`, or `project.godot` at the target root or one folder below. For multiple projects, set `ENGINE_PROJECT_FILE` explicitly.

## 1. Choose what to install

`unreal`, `unity`, `godot` × `omp`, `claude-code`, `codex`, `mixdog` are supported. Omit `--engine` to detect it. Both GameAssetHub and ProjectMap are enabled by default. Use `--no-install-asset-hub` or `--no-install-project-map` to opt out. Opting out does not remove a previous installation.

## 2. Set project values

Use engine defaults for a first pass or supply `--values project-values.json`. See [PLACEHOLDERS.md](PLACEHOLDERS.md). Set the game title, language, actual executable paths and document planning assumptions; let the game owner confirm design, balance, and performance targets.

```json
{
  "GAME_TITLE": "Observatory",
  "TOOLS_DIR": "Tools",
  "DOC_LANGUAGE": "English"
}
```

## 3. Render and verify

```sh
python setup.py --project "/path/to/game" --engine unreal --harness omp --values project-values.json
```

```powershell
.\bootstrap.ps1 --project 'C:/Projects/Observatory' --engine unreal --harness omp --values project-values.json
```

`python setup.py` without arguments starts the wizard. The installer detects Git and Blender, calls the selected `harness/<name>/install.py` renderer and `tools/render.py`, renders the project/engine layer, then checks generated files. Add `--verify` to the original invocation for a no-write comparison. Existing files that differ cause a refusal before writing; merge intentionally or review the list before using `--force`. The installer preserves unrelated MCP entries and merges ignore/LFS patterns. An unchanged install may be repeated safely.

Default omitted template sections are `audio,lfs,multi-account`; choose an explicit list with `--off`. This controls optional template sections, not GameAssetHub's source audio library. Configure optional engine or media tools using the [installer references](docs/install/README.md). The CLI does not download those tools or bind accounts.

## 4. Connect live tools

| Harness | GameAssetHub wiring | Subagent isolation |
| --- | --- | --- |
| omp | `.omp/mcp.json` | Agent frontmatter has explicit `tools`, `mcp`, `skills` and `memory: false`. Only the Unreal explorer and QA roles have Unreal MCP; no subagent gets GameAssetHub. |
| Claude Code | `.mcp.json` | Agent `tools` is explicit; only Unreal explorer/QA allow the named Unreal server. No `memory` scope is declared, so persistent agent memory is off. |
| Codex | `.hub/codex/lead-mcp.toml` | Agent features restrict memory and supported capabilities. Parent MCP grants cannot be overridden per role. Load the snippet only in a separate, non-delegating Lead session. |
| Mixdog | `.hub/mixdog/game-asset-hub.json` | The project package declares boundaries, not per-agent MCP enforcement. Register the snippet with `add_mcp_server` only in a separate Lead-only project/session and keep memory disabled. |

The MCP command is `python <asset-hub-dir>/mcp_server.py --config <project>/<TOOLS_DIR>/GameAssetHub/hub_config.json`. The installer clones the public [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) checkout or updates it with a fast-forward-only pull. Supply `--asset-hub-dir` to place/use the checkout elsewhere, or `--skip-asset-hub-clone` to generate registration while offline. Offline verification checks the registration and config, not the presence or handshake of an MCP process. Review absolute executable/config paths locally and approve connections in the harness only after inspecting the checkout. Allowlisting a server does not grant method-level isolation; limit write-capable methods server-side or do not expose that server to observers.

## 5. Open ProjectMap

From the project root, use `python Tools/ProjectMap/server.py` (substitute `TOOLS_DIR`). Run `python Tools/ProjectMap/snapshot.py --json` for verification without a browser. ProjectMap reads documentation, agent roles, source and optional QA records; it does not activate editor sessions. Its optional [Tern plugin](tools/project_map/README.md) uses project-relative discovery.

## AI-driven setup

1. Identify the engine project and confirm the harness and desired optional integrations. If no engine project exists, return the exact creation step to the game owner. Do not invent design answers.
2. Run the same command as in section 3. Use offline mode only when requested or when there is no network; explain that MCP startup is then unverified. Do not use `--force` on a populated project without approval.
3. Inspect the rendered diff, run `--verify`, and run the installed ProjectMap snapshot when enabled. Do not change global harness policy or send local paths or asset data to external services.
4. Report detected engine, files installed, guard/role limitations, any MCP approval still pending, and what was not verified in the live engine. For Unreal, follow the [day-one checklist](docs/ue-day1-checklist.md).
