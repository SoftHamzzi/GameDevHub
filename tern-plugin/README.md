# Hubs: GameAssetHub and GameDevHub from Tern

A small Tern plugin. It opens the two local hubs' pages; it does not rebuild them.

## Install

```sh
tern plugin install <this folder>
```

Set **Settings › General › Links › Open web links in** to **Default browser**, so the pages open
outside Tern. The plugin opens them the way Tern opens any web link.

## What you get

- **Sidebar row** (vertical tabs only): one button per hub and one for the hubs pane. A hub button
  opens its page. The asset hub button shows the number of waiting reviews. A hub that does not
  answer is dimmed, and its tooltip says so.
- **Hubs pane** (`Ctrl+Alt+H`): both hubs, whether they run, the waiting reviews, and a button that
  opens each page. Clicking a review opens the asset hub at that review. The same key brings the
  pane up, or parks it when it is focused.
- **Palette commands**: show or hide the pane, open each hub (`Ctrl+Alt+A` asset hub, `Ctrl+Alt+P`
  game hub), set each hub's address.

## Addresses

Defaults are `http://127.0.0.1:8765/` (asset hub) and `http://127.0.0.1:4174/` (game hub). Change one
with its "Set … address…" command; an empty answer restores the default.

The hubs are asked every 15 seconds while a Tern window is open. The pane reads what that window
found, so it is for sessions on this machine.

## Test

```sh
tern plugin test .
```

Needs `python` on the path for `tests/fake_hub.py`. The test windows are headless and open web
links inside Tern, so an opened page shows there as a browser pane.
