---
description: Godot GDScript and C# conventions for this project (static typing, server authority with @rpc, Resource data, scene files, recorded pitfalls). Read before editing or reviewing anything under the Godot project.
globs: ["{{SOURCE_GLOB}}"]
---

# Godot code conventions (Godot {{ENGINE_VERSION}})

Sources: GDScript style guide, static typing and warning pages at https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/ ;
high-level multiplayer at https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html .
Facts marked (unverified) were not checked on a real install.

## GDScript

- Static types everywhere: `var gold: int`, `func fee_for(price: int) -> int`, typed arrays `Array[ItemDef]`,
  `:=` only when the type is obvious from the right side. Reason: the parser then reports wrong types before
  the game runs (`godot_check.py`), and typed code is faster.
- Style (editor defaults): tabs, LF, UTF-8 without BOM; `snake_case` for files, functions and variables,
  `PascalCase` for `class_name` and nodes, `CONSTANT_CASE` for constants, `_private` prefix for internals.
  File order: `class_name`, `extends`, doc comment, signals, enums, constants, `@export` vars, vars,
  `@onready` vars, built-in callbacks (`_init`, `_ready`, `_process`...), public methods, private methods.
- `class_name` only for types other scripts use as a type or create with `.new()`. Every new or renamed
  `class_name` needs the Lead's refresh: report "needs refresh".
- `@onready var x := $Path` runs just before `_ready()`; do not read `@onready` vars in `_init()` or setters
  that run earlier. Prefer `%UniqueName` (scene unique names) over long `$A/B/C` paths.
- Signals: connect in code once (`_ready`) or in the scene, never both. Use `signal.connect(callable)`
  (Godot 4), not the Godot 3 string form.
- `await` on a node that can be freed: check `is_instance_valid(self)` after the await before touching state.
- Godot 3 names do not exist in 4.x (`KinematicBody` -> `CharacterBody3D`, `yield` -> `await`,
  `export` -> `@export`, `onready` -> `@onready`, `connect("sig", obj, "method")` -> `sig.connect(obj.method)`).
  Check the class reference for the project version before using an API from an example.
- Do not change project-wide warning settings to silence a warning; fix the code or use a single
  `@warning_ignore("<name>")` with a comment saying why.

## Server authority (when {{NETWORK_MODEL}} is networked)

- Gameplay state changes only on the server: guard with `if not multiplayer.is_server(): return` (or
  `is_multiplayer_authority()` on nodes the server owns).
- Client requests: `@rpc("any_peer", "call_remote", "reliable")`. The server validates the sender
  (`multiplayer.get_remote_sender_id()`) and every value, then changes state. Never `call_local` on a
  request: the caller would change its own state without the server.
- Server to clients: `MultiplayerSynchronizer` for continuous state, `@rpc("authority", "call_local", ...)`
  for events. `"unreliable"` / `"unreliable_ordered"` only for presentation (effects, positions overwritten
  next tick); state changes are `"reliable"`.
- RPC functions must have the same name, arguments and annotations on every peer and live at the same node
  path; add and change them on both sides in one change.
- Spawn networked nodes with `MultiplayerSpawner` (server adds the child, clients get it), not with
  `instantiate()` on each peer.

## Data

- Items, prices, probabilities and tuning are `@export` fields of `class_name X extends Resource` scripts,
  stored as `.tres` in `res://data/`. Code reads them; it never contains the numbers.
- Loaded resources are shared by every user of the same path. Treat them as read-only; call `duplicate()`
  for per-instance state.
- Over the network send ids (`StringName`, `int`), never Resource objects.

## Scenes and resources (`.tscn`, `.tres`)

- Text files: edit only what the brief needs. Keep `[ext_resource ... id="..."]` ids unique and every
  `ExtResource("id")` pointing to an existing id. Do not renumber ids or reorder sections.
- Do not hand-edit `uid="uid://..."` values; leave them as they are (unverified: Godot regenerates missing
  ones on import).
- Never edit `.godot/` or files under `addons/`.

## C# (only when {{ENGINE_LANGUAGE}} is C#)

- Classes that Godot instantiates are `public partial class X : Node3D` (partial is required by the source
  generators); file name = class name.
- `[Export]` for inspector fields, `[Rpc(MultiplayerApi.RpcMode.AnyPeer)]` for requests, `[Signal] public
  delegate void ...EventHandler(...)` for signals (unverified: exact attribute arguments per version).
- Engine API names are PascalCase (`GetNode<T>()`, `Multiplayer.IsServer()`).
- Do not build; report "needs refresh" (the Lead builds with the editor's `--build-solutions`).

## Recorded pitfalls (each one broke a check in this project)

(None recorded yet.) Rule for adding one: when `godot_check.py`, a test run or the editor fails because
of a coding mistake that could repeat, the Lead (or the agent that fixed it, in its report) adds one line
here: the mistake, the exact error text, the fix. Only mistakes that actually happened; keep each line short
because every agent editing Godot code reads this file. (Kit lesson L23.)
