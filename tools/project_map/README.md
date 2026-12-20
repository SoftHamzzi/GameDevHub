# ProjectMap

ProjectMap is a read-only local dashboard for agent roles, design and plan documents, status, the source tree, and optional Unreal work-unit evidence. It works with standalone or nested engine projects and has no Python package dependencies. The dashboard UI is currently Korean.

```sh
python tools/ProjectMap/snapshot.py --json
python tools/ProjectMap/server.py
```

Use your configured `TOOLS_DIR` in the installed path. Use `--project <directory>` to inspect a project directly from this checkout. The installed copy discovers `.hub/project-map.json` above its directory. Browser server defaults to `127.0.0.1:4174`; use `--no-open` or choose another `--port`. It is not a shared network service. Markdown, role files, and source previews are scoped to validated paths. The API also rejects non-local origins.

The code map uses available Unreal compiler dependencies for fan-in, otherwise it estimates from project `#include` directives. Unity and Godot display C#/GDScript files and counts without claiming C++ fan-in. Work-unit evidence is optional; an empty board does not imply tests passed.

## Optional Tern plugin

Inside a project installed by GameDevHub:

```sh
tern plugin install tools/ProjectMap/tern-plugin --force
tern plugin reload gamedevhub-map
```

Open **GameDevHub: Open ProjectMap** from the command palette in the project pane. Use `1`–`4` for the views, `r` to refresh, `b` for the Tern browser, `o` for the system browser, and `a` for the configured GameAssetHub. The plugin follows the current project's `.hub/project-map-dir`; run it only for projects whose scripts you trust.

Run `python -B -m unittest discover -s tools/project_map -p 'test_project_map.py'` from the GameDevHub checkout for Python snapshot and loopback API coverage.
