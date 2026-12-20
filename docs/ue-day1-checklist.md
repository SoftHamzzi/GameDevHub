# Unreal project: day-one checklist

Start after the owner creates and opens the project once. Keep this checklist with the first milestone evidence; a static pass does not prove the editor, cook, or player behavior works.

## Repository and authority

- [ ] Choose the engine association, editor target and build machine. Record the clean build and automation commands; only the Lead launches, builds or restarts the editor. Preserve user PIE settings and restore their original values after QA.
- [ ] Give workers clear file ownership. Keep gameplay authority and balance data in the correct place: server decisions on the server, user-approved values in data, visual and control feel judged by a person.
- [ ] Install [GameDevHub](../BOOTSTRAP.md). Inspect the generated role files, not just the top-level instructions. Have workers read only the rules they need; keep universally binding safeguards in the shared rules. Use `heavy-worker` for a difficult engine or tooling root cause, not a second engine-specific heavy role.
- [ ] In a fresh harness session, confirm tool lists, MCP grants and memory behavior. Only the explorer/QA role needs Unreal MCP on harnesses that can isolate it. Explorer calls must remain read-only, QA holds PIE permissions, and no subagent gets GameAssetHub by default. Keep Codex/Mixdog MCP in a non-delegating Lead session.

## Prioritize small headers

- [ ] Put widely included types in leaf headers, forward declare where legal, and keep private helpers in implementation files. Avoid comment-only changes to hubs and additional test friends; prefer one narrow, reviewed test access seam.
- [ ] Baseline active translation units before introducing large modules. Use `python tools/arch_gate.py --staged --warn-only` first; record threshold, compiler snapshot configuration, and why each exception exists. Then run `--staged` without `--warn-only` in the pre-merge check.
- [ ] Store policy in `.hub/arch-gate.json` or pass `--config`. `threshold` is an exclusive TU threshold; use `hub_headers` to name known hot headers when no compiler records are available. Optional `include_dirs`, `friend_allow` (`{stem}` / `{owner}`), `test_globs`, `settings_classes`, `settings_globs`, `milestone_pattern` and `modes` refine the scope. Rule modes are `warn`, `block`, or `off`.
- [ ] Prefer `--dependencies baseline.json` for PCH builds. Supply one coherent baseline with `translation_units` mapping repo-relative source files to their included repo-relative headers and `shared_pch` listing the compiler's effective shared PCH include set. Do not merge incompatible PCH contexts into one snapshot. Text-only fan-in is an estimate, not a benchmark.
- [ ] Run a comparable incremental build after risky include changes. Check for a real difference in affected TUs, compilation and link time; don't compare a cold full build to a warm incremental build.

## Make cooked assets discoverable

- [ ] Keep reusable runtime assets in domain folders such as `Content/Environment`, `Content/Characters`, and `Content/UI`. Do not create `Content/M1` or `Content/F12` directories just because a plan uses those IDs.
- [ ] If C++ needs a package, register a `TSoftObjectPtr<T>` in a `UDeveloperSettings` property or in a discoverable Primary Asset. For primary assets, configure Asset Manager types, directories and cook rules; consider a Primary Asset Label with appropriate cook rules for groups of secondary assets. A soft reference alone is not evidence of cook coverage.
- [ ] Runtime code must not add raw `/Game/...` lookup strings. Run the gate on staged C++ and Content. Validate in a clean package/cook and smoke launch after setup and after significant content moves. Inspect Cook/Asset Registry output and exercise representative soft-loaded assets in the packaged game, not just PIE.
- [ ] References: [Asset Management](https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-management-in-unreal-engine), [Asynchronous Asset Loading](https://dev.epicgames.com/documentation/en-us/unreal-engine/asynchronous-asset-loading-in-unreal-engine), and [Cooking Content](https://dev.epicgames.com/documentation/en-us/unreal-engine/cooking-content-in-unreal-engine).

## Isolate generators

- [ ] Enable the Unreal Python Editor Script Plugin and its developer mode. Regenerate the project stub and check the actual editor version supports `-AgentMode` and `-AgentModeTextStdOut`. See [Scripting the Unreal Editor Using Python](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python).
- [ ] `python tools/run_ue_generator.py check Scripts/generate.py --project Example.uproject` validates static `unreal` references. Manually check dynamic lookups, editor property strings and module-specific exports not present in the stub.
- [ ] The Lead runs `python tools/run_ue_generator.py run Scripts/generate.py --project Example.uproject --editor <commandlet-executable> --keep-copy`. The script logs a success marker (default `GENERATOR_OK`) only after its work is done. The wrapper uses a fresh copy, rejects suppressed dialogs and missing markers, and bounds the owned process on timeout. `--input` adds local helper files; `--workspace` supports a nested engine project. Use `--config` or `UE_PROJECT`/`UE_EDITOR`/`UE_ROOT` where useful.
- [ ] Inspect logs and staged assets before copying an allowlisted set into the live project. Verify serialized results in a fresh process. Do not run untrusted Python: an isolated project copy is not an OS security sandbox.

## Wire asset review and status

- [ ] Verify the GameAssetHub config points to `SourceArt`, `SourceAudio`, and Unreal `Content`. Confirm the `game-asset-hub` registration in the chosen harness, approve it locally, and test a read-only catalog/review request. Offlined setup is not a handshake test.
- [ ] Check `python tools/ProjectMap/snapshot.py --json`, then open `python tools/ProjectMap/server.py`. Ensure the agent map, `DOCS/design`, `DOCS/plan`, `DOCS/STATUS.md`, and source view reflect the project. Optionally install Tern plugin `gamedevhub-map`.
- [ ] Run `python tools/doc_rows.py check --changed` on checklist edits and `python tools/delete_audit.py --check` on scripts. Recursive directory cleanup uses `temp_delete.delete_tree` for temporary work only. Label one-shot scripts with purpose/owner, record their evidence, and remove them when that repair is closed.
