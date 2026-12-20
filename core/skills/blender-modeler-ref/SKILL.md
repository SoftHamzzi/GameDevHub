---
name: blender-modeler-ref
description: Reference for the blender-modeler agent only: Blender helper recipe (start, run, shot, stop, headless), detail inventory check, project lessons from failed builds, hard-surface cleanup notes, two-pass order, presentation lighting, localized-UI shader lookup. Read the section named in the agent body at the named moment.
---

Reference material kept out of `{{HARNESS_AGENTS_DIR}}/blender-modeler.md` so the agent body stays short.
The agent body says when to read each section. Hard rules stay in the agent body.

## Tools

No Blender MCP for this agent. Use the helper with the venv python (it carries the Blender Lab
`blmcp` client package): `{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py [--name NAME] <cmd>`.
The helper needs env `BLENDER_EXE` (the Blender executable) and optionally `BLENDER_AGENT_PORT`
(first port tried, default 9877; each instance takes the first free port from there; never the port
a user Blender uses). Use a unique `--name` (your agent id) on every call before the command; state
lives in `<OS temp>/blender_agent_<NAME>.json`. Without a name `run`/`shot`/`stop` work only when
exactly one instance runs.

- `[--name NAME] start [file.blend]`: launches `blender -b ... --command blender_mcp --port N` in the
  background (no window, below-normal priority) and saves name, PID and port; waits up to 30 s for the
  socket, else fails with a message.
- `run script.py`: runs the script inside that Blender (full `bpy`, no UI). Print to stdout, or
  set `result = {...}` (must be a dict) to get a value back. Write the script to a file first.
- `shot out.png [front|back|left|right|top|3/4]`: Workbench render, 1280x960, of the scene camera, or
  of a temporary camera framing all meshes. Look at it with `read`.
- `stop`: saves the open file (if it has a path), quits, waits for the PID to exit.
  If Blender does not exit it kills the saved PID only and prints `FALLBACK`.
- `view file.blend`: plain GUI open, no server, untracked; the only command that shows a window. Use it
  only when the brief wants the user to see the model.
- Order: `start`, `run`/`shot` as needed, `save` inside a `run` script when a file must persist,
  `stop` before reporting. Never kill Blender by name.
- Builds, exports, renders and checks without a viewport:
  `blender_agent.py headless file.blend -P script.py [-- args]` runs `blender -b ...` in the
  foreground and returns its output and exit code. Never call `blender -b` directly: `start` and
  `headless` run Blender at below-normal priority (the user's apps keep the CPU) and every child
  except `view` is created without a window.
- Detail inventory check (props), on the inventory JSON and, after export, on the exported file:
  `{{BLENDER_VENV_PYTHON}} {{BLENDER_TOOLS_DIR}}/blender_agent.py headless --factory-startup --python-exit-code 1 -P {{BLENDER_TOOLS_DIR}}/check_inventory.py -- <asset>.inventory.json --engine {{ENGINE_ID}} --tokens {{STYLE_TOKENS_PATH}}`.
  Fix failed items, rerun the failed and affected items; the same item failing three times goes
  to the Lead as a question for the user.
- There is no API docs tool; probe with `run` (`help()`, `dir()`) when unsure.

## Lessons: retopology and fitting

- Region labels come from topology, never from distance; project each region
  only onto its own reference part. (A past build snapped inner-arm vertices onto the torso.)
- A reference model's own defects (segmentation seams, creases, a groove where
  its pieces meet) are not shape to copy; bridge them and let the bake carry them.
- Silhouette scores miss thin gaps and creases; measure gaps with horizontal
  slices and look at zebra close-ups.

## Lessons: review renders

- Review renders use soft shadows (light jitter); approximate shadows paint false
  streaks on low-poly surfaces.

## Lessons: hard-surface props

- AI meshes on hard-surface props give soft edges and uneven flats; Planar Decimate
  (dissolve) is for cleanup only.

## Two-pass order for props

- Pass 1 matches the reference; pass 2 snaps params values to the style tokens (bevel
  presets, spacing steps, material slots) and is checked against pass 1, not the reference.
  Full steps and the deviation-table format: the project's style-token document
  (`DOCS/art/3D/`, set up from the kit's `core/art/style-tokens.md`).
- Pass 2 starts only after the user has decided the token values. Gameplay sizes and design
  numbers are never snapped; a value that cannot snap becomes a named exception.
- Shape values (bevel profiles, chamfers too) live in the params file, not inline in the
  build script, so pass 2 can be automatic.

## Lighting

- Presentation renders: soft key from front-left above, fill and rim lights, AgX with
  normal contrast, light neutral background.

## Localized UI

- The Blender UI may not be English: find shader nodes by type (`node.type`,
  `bl_idname`), never by display name, or the material silently keeps its default colour.
