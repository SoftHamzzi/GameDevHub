# Verification

Run the standard-library suites from the repository root:

```sh
python -B core/guards/test_destructive.py
python -B -m unittest discover -s tools -p 'test_*.py'
python -B -m unittest discover -s tools/project_map -p 'test_project_map.py'
python -B harness/codex/test_pattern_rules.py
python -B -m unittest discover -s engines/unreal/tools -p 'test_*.py'
```

`tools/test_setup.py` creates twelve independent temporary projects, one for each engine/harness pairing. It runs offline setup and no-write verification, parses the installed asset config/registration, checks for leftover placeholders, and executes the installed ProjectMap snapshot. It does not start a real MCP process, editor, or Tern session.

Before release, review the tracked output for private names, local paths, credential-shaped strings, cached files and unintended examples. Run `python -B tools/make_release_zip.py --dry-run --strict-links` to check the packaged file set. Before shipping a game, verify live MCP permissions in the chosen harness, exercise real editor and packaged flows, and retain human approval for presentation and feel.
