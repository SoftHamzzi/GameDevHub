# Plugins: hubs inside GameDevHub

A plugin is a hub, a program of its own with a page of its own, that GameDevHub finds, starts, shows and counts. [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) is the first one. A new hub needs one folder in `plugins/` and one entry in the project's settings, and no other change.

## The folder

`plugins/<name>/__init__.py` holds one `PLUGIN`. [`plugins/asset_hub`](../plugins/asset_hub/__init__.py) is a complete example, and the comments on [`Plugin`](../plugins/__init__.py) explain every field.

```python
from plugins import Plugin

PLUGIN = Plugin(
    id='sound-hub',                       # in the settings and in addresses; small letters, digits and hyphens
    name={'ko': '...', 'en': 'Sound hub', 'ja': '...', 'zh': '...'},
    about={'ko': '...', 'en': 'Listen to and choose sounds', 'ja': '...', 'zh': '...'},
    icon='M4 12h16',                      # an SVG path, 24 by 24, drawn as a line
    repository='https://github.com/me/SoundHub.git',  # its releases, as tags like v1.2.0
    oldest='1.0.0',                       # the first version that works with this dashboard
    ports=range(8780, 8788),              # no port of another plugin
    inbox=True,                           # things wait in it for the person
)
```

A hub that works in another way can put a class based on `Plugin` in its folder and change single methods there.

## The settings

```json
"plugins": {"sound-hub": {"server": "C:/Tools/SoundHub/server.py"}}
```

`server` is the program, `config` its settings file, `url` the address of one you start yourself. One of them is enough. `false` turns a plugin off that would be found by its `settings_file`. The program starts only after the owner has trusted the project, and a changed program asks again, as [the README](../README.md#trust) says.

## What the hub has to offer

It listens on `127.0.0.1` only and answers these addresses with JSON.

| Address | Answer | Used for |
| --- | --- | --- |
| `GET /api/config` | `project`: a name made from its settings file and folder, see below | Finding the hub of the open project |
| `GET /api/update` | `version`, such as `"1.2.0"` | The Setup page, and refusing a version older than `oldest` |
| `GET /api/review-queue?of=all` | `items`, see below | Only with `inbox=True`: its section on the first page and its count |
| `GET /api/thumb?path=...` | A picture | A card whose item names a model |
| `GET /api/phone` | `state` (`"on"` when open) and `address`, which has to be HTTPS at this PC's own private name | Its place on the owner's other devices. Without it a phone says how to turn access on |
| `GET /api/notifications` | `available`, `key`, `devices` (each with `paused`) | Showing whether it notifies. Without it nothing is shown |

**The program** is started as `python server.py --repo-root <project> [--config <file>] --embed-origin <dashboard> [--port <number>] --no-browser`. It must open no window. Without `--port` it listens on the first of `ports`. The dashboard gives it another one of them when that is taken. A port that is taken is an error, not a reason to take the next.

**`project`** is the SHA-256, in hexadecimal, of the full path of the settings file. When that file lies outside the project, the project folder follows after a zero byte; without a settings file it is the project folder alone. Every path goes through `os.path.normcase` first.

**The page** at `page` lets the dashboard show it: its `Content-Security-Policy` names the address given with `--embed-origin` in `frame-ancestors`. It is opened with `lang` and `theme`. After the `#` it understands `inbox` (what waits), `inbox=<id>` (one of them) and `notifications` (the switch).

**An item** of the list has `asset_id`, `name` and `inbox_state` (`waiting`, `reviewed`, `withdrawn`). Optional: `request_summary`, `choice.question`, `request_files` (each with a `path` in the project), `preview_file`, `preview_kind`, `thumbnail`, `has_draft`, and `round_state.deliverable` for an answer that was saved and not sent.

GameDevHub never saves an answer itself. The person answers on the hub's own page.

## Good to know

- `kit_folder` is for hubs that [GameDevKit](https://github.com/SoftHamzzi/GameDevKit) installs. It turns on **Connect** and **Update** on the Setup page. Others get a link to their releases.
- `questions` is for the one hub that keeps the questions AI agents ask in words. The dashboard shows them as its own.
- A folder you add to your own copy counts as a change to it, so that copy is no longer updated by itself. A plugin that others can use too is better added to GameDevHub.
