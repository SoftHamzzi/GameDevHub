# Setup values and placeholders

`setup.py` and `bootstrap.ps1` use the same renderer and value format. An AI following [BOOTSTRAP.md](BOOTSTRAP.md) should pass the same `--values` JSON, not perform manual replacements. All keys are uppercase identifiers and all values are strings. A values file can override only the entries it needs; the remaining values come from the selected engine example and detection. Examples: [Unreal](examples/kit-values/unreal.json), [Unity](examples/kit-values/unity.json), [Godot](examples/kit-values/godot.json).

| Value | Meaning |
| --- | --- |
| `ENGINE_ID`, `ENGINE_PROJECT_FILE` | Optional selection; must match a detected project. Set the file relative to the repository root to disambiguate. |
| `PROJECT_ROOT`, `UE_PROJECT_DIR`, `UNITY_PROJECT_DIR`, `GODOT_PROJECT_DIR` | Derived from the selected project. Generated commands use the engine subdirectory if nested. |
| `GAME_TITLE`, `GAME_CONCEPT`, `DOC_LANGUAGE` | Title (default: engine project name), concept, and working document language. Defaults are starter text, not design approval. |
| `PLAYER_COUNT`, `NETWORK_MODEL`, `AUTHORITY_RULE`, `FIRST_SLICE` | The owner chooses game rules and the first playable slice. |
| `RELEASE_TARGET`, `PERF_TARGET`, `CAMERA_VIEW`, `STYLE_IMPRESSION`, `REFERENCE_GAMES` | Planning inputs. Use a clear undecided value if unknown. |
| `TOOLS_DIR`, `SOURCE_ART_DIR`, `SOURCE_AUDIO_DIR` | Project-relative directories; no links or `..`. `TOOLS_DIR` receives helpers, `GameAssetHub/hub_config.json` and `ProjectMap/`. GameAssetHub libraries must not overlap. |
| `UE_ROOT`, `EDITOR_TARGET`, `GODOT_EXE`, `BLENDER_EXE`, `LSP_EXE` | Local executable settings. `UE_ROOT`, `GODOT_EXE`, and `BLENDER_EXE` can be discovered or supplied via environment before setup; verify location and version before building. |
| `STYLE_TOKENS_PATH`, `BLENDER_TOOLS_DIR`, `BLENDER_SKILLS_DIR` | Art template destination and local Blender tool/skill roots. |
| `LEAD_BUILD_CMD`, `BUG_INDEX_CMD`, `STATUS_CHECK_CMD` | Commands printed in generated guidance; adapters provide engine-specific defaults. |
| `MODEL_WORKER`, `MODEL_HEAVY_HIGH`, `MODEL_REVIEW`, other `MODEL_*` | Role routes. Use versions available in your harness and account. Review should be independent of the author. |
| `AGENT_AUDIO_ENABLED`, `AGENT_AUDIO_*`, `ANTHROPIC_ACCOUNT_ID_*`, `ANTHROPIC_ORG_ID_*` | Optional existing integrations; off by default. Never put credentials in the values file. |

Values can use `{{NAME}}` references to other values. The renderer resolves them, expands `{{skill:...}}` and `{{rule:...}}` using the selected adapter, and rejects unresolved output. Optional blocks are controlled by `--off`, which defaults to `audio,lfs,multi-account`. Do not release an example value that refers to a real home directory, a private project, or a credential.

The resolved local values are written to `.hub/values.json` for direct adapter commands (`harness/<name>/install.py project --project <DIR>`) and later verification. Machine-specific state is ignored by the generated `.gitignore`. ProjectMap uses `.hub/project-map.json` to find its title and optional GameAssetHub connection. The `game-asset-hub` registration points to the installed project config, not the checkout's example configuration.
