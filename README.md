<div align="center">

<img src="docs/icon.png" width="140" alt="GameDevHub icon">

# GameDevHub

**See what your game project is waiting on, in one page.**

A local dashboard for a game made with AI agents: the questions for you, what failed, what to check by hand and what is being built.<br>
It runs on your own computer. No account, no upload, no telemetry. Free under AGPL-3.0.

[![Latest release](https://img.shields.io/github/v/release/SoftHamzzi/GameDevHub)](https://github.com/SoftHamzzi/GameDevHub/releases/latest)
[![License AGPL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.11+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![Tested on Windows and Ubuntu](docs/badges/platforms.svg)](.github/workflows/tests.yml)

**English** · [한국어](README.ko.md)

[Start](#start) · [Pages](#pages) · [Phone and tablet](#use-it-as-an-app) · [Setup](#tell-it-where-things-are) · [Taste log](#taste-log) · [Changelog](CHANGELOG.md)

![The overview: questions for you, failed work, failed checklist rows, checks to make by hand and release goals](docs/screenshots/overview.png)

</div>

- Works with Unreal, Unity and Godot projects. Nothing is installed into the project and your documents are never changed.
- Needs Python 3.11 or later and a browser. No packages to install.
- Shows [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) and other local tools inside the same page.
- Installs as an app on this computer, a phone or a tablet, [see below](#use-it-as-an-app).
- In English, Korean, Japanese and Chinese. It follows your browser's language, and the settings can choose another. Your documents stay in the language they are written in.

> Looking for the installer that sets up agents, skills and rules (`setup.py`, `BOOTSTRAP.md`)? It moved to [GameDevKit](https://github.com/SoftHamzzi/GameDevKit).

## Start

```sh
git clone https://github.com/SoftHamzzi/GameDevHub.git
cd GameDevHub
python server.py --project "C:/Games/MyGame"
```

The dashboard opens in your browser at `http://127.0.0.1:4174`. On Windows you can double-click `GameDevHub.cmd` and paste the project folder into the page instead. A project you opened once stays in the list; switch between projects with the name at the top left.

The server keeps running in the background, so the next start is immediate. Stop it with `python server.py --stop`.

## Pages

Everything is read from the documents and code already in your project. The first page is at the top of this file.

### Design and plans

Every plan with its status and check results. Open one to read it beside the list.

![The plan list with result bars and one plan open in the details panel](docs/screenshots/documents.png)

### Work units

What is being written, under review, passed or landed, and the files each unit holds.

![Work units in columns with one unit open](docs/screenshots/units.png)

### Code map

Modules and what includes what, drawn from the source.

![The module graph with one module selected, in the dark theme](docs/screenshots/code-map.png)

### Agents

Who does which step, with each role's model, tools and instructions.

![Agent roles and the pipeline they work in](docs/screenshots/agents.png)

## Use it as an app

**On this computer:** open the page in Chrome or Edge and press **Install as an app** in its settings. It then opens in its own window. Without the button, use the browser's menu.

**On a phone or tablet:**

![The phone screens](docs/screenshots/phone.png)

![The overview on a tablet](docs/screenshots/tablet.png)

1. Install [Tailscale](https://tailscale.com/download) on this computer and on the phone, and sign in to both with the same account. It connects your own devices privately and is free for personal use.
2. Open settings on the computer's page and press **Use on a phone**, then **Turn on phone access**. The page shows what it will add before you press.
3. Point the phone's camera at the code and open the address.
4. Add it to the home screen. Android: the browser's menu, then "Install app" or "Add to Home screen". iPhone and iPad: Safari's share button, then "Add to Home Screen".

![Setting up the phone](docs/screenshots/phone-setup.png)

- The computer must be on with GameDevHub running. Otherwise the app says that it cannot reach the computer.
- Only devices in your Tailscale network can open the address, and it is never opened to the internet. Everyone in that network can read the project's documents, code and taste log. Changes, settings and starting tools stay on the computer.
- An HTTPS address needs a certificate, and certificates are listed publicly, so your computer's Tailscale name becomes visible there. Its contents do not.
- If Tailscale asks you to allow HTTPS once for your network, the page shows the link.
- **Turn off phone access** removes only the address this page added.
- With [Pillow](https://pypi.org/project/pillow/) installed (`python -m pip install Pillow`), the phone gets smaller copies of the taste log's pictures and loads the original when you zoom in. Without it everything works, only slower on a weak connection.

## Tell it where things are

Most projects need no setup: the engine, the source folder, `DOCS/` or `docs/`, and the agent folder are found by themselves. When yours are somewhere else, put a `gamedevhub.json` in the project folder and name only what differs. [gamedevhub.example.json](gamedevhub.example.json) is a full example.

```json
{
  "name": "My Game",
  "docs": "Documents",
  "code": ["Source", "Plugins/Weather/Source"],
  "asset_hub": {"server": "C:/Tools/GameAssetHub/server.py"}
}
```

| Key | What it names | When left out |
| --- | --- | --- |
| `name` | Name shown on the page | The engine project's name |
| `engine` | `unreal`, `unity` or `godot` | Detected |
| `engine_dir` | Folder holding the engine project | The project folder, or the one folder below it that has an engine project |
| `docs` | Documents folder | `DOCS` or `docs` |
| `design`, `plans` | Design notes and plans | `design` or `gdd`, `plan` or `plans` inside `docs` |
| `status`, `roadmap` | Status board and roadmap | `STATUS.md`, `ROADMAP.md` inside `docs` |
| `agents`, `lead` | Agent role files and the main agent's instructions | `.omp`, `.claude`, `.codex` or Mixdog folders; `CLAUDE.md` or `AGENTS.md` |
| `code` | List of source folders | `Source`, `Assets`, `src` or `scripts` |
| `units`, `reviews`, `build_lock` | Work-unit records, review results, build lock file | `Saved/Units`, `Saved/QA/reviews`, `Saved/QA/build.lock` in the engine project |
| `asset_hub` | GameAssetHub, see below. `false` hides it | Shown when the project has a `hub_config.json` |
| `taste` | The program that keeps a taste log, see below | None |
| `tools` | Other local tools, see below | None |
| `root` | Project folder, when the file is kept somewhere else | The folder holding the file |

Paths are written from the project folder. A misspelled key is reported on the page instead of being ignored.

### What it reads in the documents

Headings and words can be in English or Korean, in any mix.

| Document | What is read | English | Korean |
| --- | --- | --- | --- |
| Status board | Checklist lines (`- [ ]`) under three headings | `Questions`, `Human check`, `In progress` | `답을 기다리는 질문`, `사람 확인`, `진행 중` |
| Plans | The status line near the top | `Status: In progress`, `Approved`, `Draft`, `Done`, `On hold` | `상태: 진행 중`, `승인`, `초안`, `완료`, `보류` |
| Plans | Tables with an item column and a result column | `Item`, `Result`: `Passed`, `Failed`, `Not verified`, `Human check` | `항목`, `결과`: `통과`, `실패`, `미확인`, `사람 확인` |
| Design notes | The status line, and the list under the questions heading | `Status: Confirmed`, `Draft`, `Undecided`; `Open questions` | `상태: 확정`, `초안`, `미정`; `열린 질문` |
| Roadmap | The milestone table and the schedule table | `Milestones`, `Schedule` | `마일스톤`, `출시까지 일정` |

A finished or shelved plan's old failures are kept as history and never counted as today's failures. A project without these documents simply shows empty cards.

## GameAssetHub and other tools

![GameAssetHub shown inside the dashboard](docs/screenshots/asset-hub.png)

Name the asset hub in one of these ways:

```json
"asset_hub": {"server": "C:/Tools/GameAssetHub/server.py"}
"asset_hub": {"url": "http://127.0.0.1:8765"}
```

With `server`, the page has a button that starts the hub and shows it in place. With `url`, it shows a hub you start yourself; that hub must allow the dashboard with `--embed-origin http://127.0.0.1:4174` or `embed_origins` in its `hub_config.json`. If you start it by hand with a config file kept outside the project, also pass `--repo-root <project folder>`. The hub opens in the dashboard's language and colors with its side columns closed, and its own saved settings stay as they are.

The page shows only the hub of the open project. GameAssetHub 1.2 and older do not say which project they show, so update them or write their address in `url`.

The asset hub can notify a phone, tablet or computer of new review requests. The settings here, the toolbar above the hub and the hub's card on a phone show whether that is on, and pressing it opens the switch in the hub. The dashboard itself sends no notifications. This needs GameAssetHub 1.4 or later.

`server` names a program that runs on your computer when you press the button. Open only projects you trust.

Other tools that run on this computer can have a tab too, as long as they allow being shown in a frame:

```json
"tools": [{"name": "Wiki", "url": "http://127.0.0.1:3000/"}]
```

## Taste log

If you keep a log of what you liked and why (answers to your agents' questions, asset reviews, remarks in a chat), the **Taste** page shows it: your words, the pictures you judged, which option was recommended, and the rules drafted from them. You can correct how an answer was understood, set a record aside, confirm or refuse a drafted rule, and pause recording. Its address is `http://127.0.0.1:4174/#taste`.

![The taste log with one answer open](docs/screenshots/taste.png)

```json
"taste": {"tool": "C:/Notes/taste.py"}
```

`tool` is your own Python program. It alone reads and writes the log; the dashboard keeps no copy. It runs in the project folder when you open the page, so add only projects you trust. It must understand these arguments, print UTF-8, and exit with a message on the error output when it refuses:

| Arguments | What it does |
| --- | --- |
| `view` | Print everything as one JSON object, see below |
| `edit <id> --state=active\|withdrawn\|wrong` | Set a record aside or bring it back |
| `edit <id> --reading=<text> [--domains <area>...]` | Correct what was understood. `--domains` without a value returns to the first classification |
| `rule <key> confirmed\|rejected\|draft` | Decide on a drafted rule |
| `pause`, `resume` | Stop and start recording |

`view` prints `paused`, `paused_at`, `domains` (the names of the areas), `records` newest first, and `rules` (`key`, `area`, `text`, `state` or `null`, `evidence` as record ids). A record has `id`, `at`, `source` (`hub`, `ask`, `chat`, `playtest`), `project`, `subject`, `asset`, `question`, `options` (`key`, `label`), `picked`, `recommended`, `words` (what you said, word for word), `notes` (what the agent wrote about it), `status` (`approved`, `changes`, `hold`, `null`), `evidence`, `weak`, `domains`, `domains_by` (`ai`, `user`), `reading`, `state`, and `media` (`kind` `image` or `sound`, `option`, absolute `path`). `option_notes`, `measures` and `used_precheck` are optional.

## Develop

```sh
python -B -m unittest test_dashboard test_phone
```

The touch layout is tested in a real browser when `GAMEDEVHUB_BROWSER_TESTS=1` is set and Playwright with Chromium is installed.

Your project list is kept in `~/.gamedevhub/settings.json`; set `GAMEDEVHUB_HOME` to use another folder.

[AGPL-3.0](LICENSE)
