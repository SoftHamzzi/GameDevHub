# Unreal asset import and generation

Keep `SourceArt/` and `SourceAudio/` outside Unreal's `Content/`. Store source files and import settings together; imported Unreal assets live in domain folders such as `Content/Environment` or `Content/UI`. Never put a new milestone number at the top of `Content/`.

1. Define input names, paths and tuning in a manifest, DataTable or DataAsset. Import into stable domain paths; rerunning the generator should update the same assets rather than create duplicates.
2. Enable the Python Editor Script Plugin and developer mode in the engine once. Generate the editor's Python stub, then use `python <Tools>/run_ue_generator.py check --project <Game.uproject> --script <generator.py>`. Where the stub cannot resolve a dynamic API or property string, verify that name against the engine or editor documentation.
3. The Lead runs `python <Tools>/run_ue_generator.py run --project <Game.uproject> --editor <UnrealEditor.exe> --script <generator.py> --success <exact-marker>`. The wrapper sets `-AgentMode`, copies the working project to temp, and retains a log. Use `--keep-copy` to inspect or retrieve approved outputs. A success marker does not replace inspecting the resulting assets.
4. Route runtime references through `TSoftObjectPtr` in configuration or Primary Assets with explicit cook rules; the Asset Registry by itself is not a cook guarantee. Stage, run `arch_gate.py --staged` and test a clean package.

See [Day-one setup](../../docs/ue-day1-checklist.md), [data-driven rules](data-driven.md), and Epic's [Python scripting in the editor](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python).
