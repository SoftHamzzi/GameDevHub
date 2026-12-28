<div align="center">

<img src="docs/icon.png" width="140" alt="GameDevHub icon">

# GameDevHub

**See what your game project is waiting on, in one page.**

A local dashboard for a game made with AI agents: what you can choose now, the questions for you, what to play and what is being built.<br>
It runs on your own computer. No account, no upload, no telemetry. Free under AGPL-3.0.

[![Latest release](https://img.shields.io/github/v/release/SoftHamzzi/GameDevHub)](https://github.com/SoftHamzzi/GameDevHub/releases/latest)
[![License AGPL-3.0](docs/badges/license.svg)](LICENSE)
[![Python 3.11+](docs/badges/python.svg)](https://www.python.org/downloads/)
[![Tested on Windows and Ubuntu](docs/badges/platforms.svg)](.github/workflows/tests.yml)

**English** · [한국어](README.ko.md)

[Start](#start) · [Pages](#pages) · [Phone and tablet](#use-it-as-an-app) · [Setup](#set-up-and-update) · [Folders](#tell-it-where-things-are) · [Taste log](#taste-log) · [Changelog](CHANGELOG.md)

![Today: two questions, two pictures to choose from and three counts](docs/screenshots/overview.png)

</div>

- Works with Unreal, Unity and Godot projects. Your documents are never changed. Files go into the project only when you press **Set up** or **Apply** on the [Setup page](#set-up-and-update).
- Needs Python 3.11 or later and a browser. No packages to install.
- Shows other hubs as [plugins](#plugins-and-other-tools) inside the same page. [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub), for pictures, models and sounds, is the first.
- Installs as an app on this computer, a phone or a tablet, [see below](#use-it-as-an-app).
- In English, Korean, Japanese and Chinese. It follows your browser's language, and the settings can choose another. Your documents stay in the language they are written in.

> New to working with AI agents? Open your project here, then its [Setup page](#set-up-and-update): it adds the roles, rules and document templates from [GameDevKit](https://github.com/SoftHamzzi/GameDevKit).

## Start

```sh
git clone https://github.com/SoftHamzzi/GameDevHub.git
cd GameDevHub
python server.py --project "C:/Games/MyGame"
```

The dashboard opens in your browser at `http://127.0.0.1:4174`. On Windows you can double-click `GameDevHub.cmd` and paste the project folder into the page instead. A project you opened once stays in the list; switch between projects with the name at the top left.

The server keeps running in the background, so the next start is immediate. Stop it with `python server.py --stop`.

## Pages

Everything is read from the documents and code already in your project. Each page answers one question with pictures; press anything to see the rest. The **?** at the top right explains the page you are on.

### Today

The picture at the top of this file shows its upper part. The page has what you can answer or choose now, the questions waiting for you in your documents, what to play or look at, what is being made, and the way to release.

**Choose now** has a section for the [questions an AI asks in words](#questions-in-words) and one for each [plugin](#plugins-and-other-tools), such as the pictures and sounds that wait in GameAssetHub. Questions asked together are one card that says how many are left. The number on **Today** and in the browser's title counts these cards. One line appears when an answer you gave was not sent.

### Design and plans

Each document is a card with its first picture and how much of its checklist has passed. What is under way comes first; finished and shelved plans are folded. A dense table is one button away.

![Plan cards with pictures and progress rings](docs/screenshots/documents.png)

A document opens with its picture and a summary. Long sections and big tables stay folded until you open them.

![One plan open: its picture, its progress and its text](docs/screenshots/reading.png)

### Work

Where each piece of work stands: being made, being fixed, passed, or waiting for the next build. Press a step to see its work, and a card for its files and checks.

![The four steps with counts and the work in the chosen step](docs/screenshots/units.png)

### Code map

Under **More**. Modules and what includes what, drawn from the source.

![The module graph with one module selected, in the dark theme](docs/screenshots/code-map.png)

### Agents

Under **More**. Who does which step. Press a role to see what it may do; the whole permission table is behind its own button.

![The steps of the work and every role with its icon](docs/screenshots/agents.png)

## Set up and update

![The Setup page: tiles, each with its state and one button](docs/screenshots/setup.png)

The **Setup** page keeps these up to date, each with its state and one button:

- **Project setup:** the roles, rules, workflow, document templates and tools your AI agents follow, from [GameDevKit](https://github.com/SoftHamzzi/GameDevKit). It finds your engine and AI tool by itself.
- **GameDevHub:** this program.
- **Plugins:** the hubs shown inside the dashboard, such as GameAssetHub for models, pictures and sounds. Each has its version, updates and a button that connects it.
- **ArtHarness** (optional): a skill that helps your AI learn your taste in art and keep to it, from [ArtHarness](https://github.com/SoftHamzzi/ArtHarness). It is a trial: whether it helps has not been measured yet. It has its own licence, AGPL-3.0-only; what you make with it is yours. It goes into the skill folders your AI tools use (`.omp/skills`, `.claude/skills`, `.agents/skills`), and deleting its `art-direction` folder there removes it.

You see what would change before anything is written. Files you changed stay as they are, and when you and the new version both changed a file, you choose with the difference in front of you. The last change can be taken back, for the project setup and for ArtHarness each.

- The page asks GitHub for new versions when you open it on this computer or press a button on it. While **Automatic updates** is on, the dashboard also asks once a day whether there is a newer GameDevHub. It sends nothing about your project.
- It downloads only released versions from these four repositories. GameDevKit's scripts then compare and write the files on this computer. The record of what it wrote and the files as they were are kept in your own folder, `~/.gamedevhub`.
- Changes are made on this computer only. Another device sees the states.
- GameDevHub updates itself when it was cloned with Git and nothing in its folder was changed. The new version is downloaded into a folder of its own and must start there before it takes the old one's place. Otherwise the page says why and links the new version.
- **Automatic updates** is on unless you switch it off on the Setup page. It does what the **Update** button does, to the dashboard only, never to project files: the dashboard starts again at the same address, and an open page shows the new version when you come back to it. The foot of the side bar shows the running version (on a phone, under **More**).
- Git must be installed for this page.

### Trust

A project you add is only shown. Its settings can name programs, addresses on this computer and other folders; none of them is used, and nothing is written, until you press **Trust this project** on the Setup page of this computer or run `python server.py --trust <project folder>`. Both list what you allow, with the names, paths and commands the project brings for your AI tool (`.hub/values.json`). The answer is kept in your own folder, never in the project, and a program or value that changed, or a new name in the settings, asks again. A program's folder must hold the files themselves: one with a link in it, or reached through a link, is refused.

## Use it as an app

**On this computer:** open the page in Chrome or Edge and press **Install as an app** in its settings. It then opens in its own window. Without the button, use the browser's menu.

**On a phone or tablet:**

![The phone screens](docs/screenshots/phone.png)

![Today on a tablet](docs/screenshots/tablet.png)

1. Install [Tailscale](https://tailscale.com/download) on this computer and on the phone, and sign in to both with the same account. It connects your own devices privately and is free for personal use.
2. Open settings on the computer's page and press **Use on a phone**, then **Turn on phone access**. The page shows what it will add before you press.
3. Point the phone's camera at the code and open the address.
4. Add it to the home screen. Android: the browser's menu, then "Install app" or "Add to Home screen". iPhone and iPad: Safari's share button, then "Add to Home Screen".

![Setting up the phone](docs/screenshots/phone-setup.png)

- The computer must be on with GameDevHub running. Otherwise the app says that it cannot reach the computer.
- Only devices in your Tailscale network can open the address, and it is never opened to the internet. Everyone in that network can read the project's documents, code and taste log. Changes, settings and starting tools stay on the computer; a phone sees what the computer saw last. Only the computer asks Tailscale whether an address is still yours, about twice a minute; without an answer for five minutes the phone is shut out.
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
  "plugins": {"asset-hub": {"server": "C:/Tools/GameAssetHub/server.py"}}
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
| `plugins` | Hubs shown inside the dashboard, such as GameAssetHub, [see below](#plugins-and-other-tools) | GameAssetHub is shown when the project has a `hub_config.json` |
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

## Plugins and other tools

A plugin is another hub that opens inside this page. It has its own place in the menu, its own section on **Today** and its own tile on the Setup page with its version, updates and a button that connects it. [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub), where you look at and review models, pictures and sounds, is the first one. [How to make a hub a plugin](docs/plugins.md).

![GameAssetHub shown inside the dashboard](docs/screenshots/asset-hub.png)

Name a plugin in one of these ways, or write `false` to turn it off:

```json
"plugins": {"asset-hub": {"server": "C:/Tools/GameAssetHub/server.py"}}
"plugins": {"asset-hub": {"url": "http://127.0.0.1:8765"}}
```

With `server`, the page has a button that starts the hub and shows it in place. With `url`, it shows a hub you start yourself; that hub must allow the dashboard with `--embed-origin http://127.0.0.1:4174` or `embed_origins` in its `hub_config.json`. If you start it by hand with a config file kept outside the project, also pass `--repo-root <project folder>`. The hub opens in the dashboard's language and colors with its side columns closed, and its own saved settings stay as they are.

The page shows only the hub of the open project. GameAssetHub 1.6 or later is needed; an older one is named on the page with the way to update it.

> **Before 2.0** this was written `"asset_hub": {...}`. Change it to `"plugins": {"asset-hub": {...}}`. The page shows the exact line, and updating the project files on the Setup page changes it for you.

### Questions in words

An AI can ask you to decide something that is not a picture, such as a rule or a price. You find it in the **Questions** section of **Today** and in the **Questions** page of the menu, apart from the reviews of the plugins. Press a card to read it and pick an option or answer in your own words.

![One question open, with its options and the two buttons](docs/screenshots/questions.png)

- **Send now or later.** **Save answer** keeps it; you can change it, save more of them and send them all at once. **Save and send now** sends it straight away. What you sent stays there to look up.
- The answer goes back to the AI session that asked.
- **On a phone** the page opens inside the dashboard when the dashboard and GameAssetHub both let the phone in through Tailscale. There is no notification for a question: GameAssetHub notifies about its reviews only, and the dashboard sends none.
- **It needs GameAssetHub 1.6 or later**, which keeps the questions, connected to your AI tool.
- **After updating GameAssetHub, start your AI sessions again.** A session that was open before runs the old tools and cannot ask.
- **If you use a language you added to GameAssetHub yourself**, fill in its new texts there. Until then it shows your system language.
- **For the AI:** the MCP tool `ask_questions` asks 1–8 questions at once and `withdraw_question` takes one back. [What they take](https://github.com/SoftHamzzi/GameAssetHub#connect-over-mcp). Tell your AI in its instructions to use them, or it will go on asking in the chat.

### Notifications and other tools

A plugin can notify a phone, tablet or computer; GameAssetHub does for new review requests. The settings here, the toolbar above the hub and the plugin's page on a phone show whether that is on, and pressing it opens the switch in the hub. The dashboard itself sends no notifications.

`server` names a program that runs on your computer when you press the button, once you [trust the project](#trust). The Setup page connects only the copy in your own folder to your AI tool, never the one `server` names: an AI tool would run a changed program without asking. To use your own copy, leave `server` out.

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

`tool` is your own Python program. It alone reads and writes the log; the dashboard keeps no copy. It runs in the project folder when you open the page, once you [trust the project](#trust). Give it a folder of its own and keep the log outside that folder: a file that changes beside a program asks for your trust again. It must understand these arguments, print UTF-8, and exit with a message on the error output when it refuses:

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
python -B -m unittest test_dashboard test_phone test_reviews test_kit test_trust
```

The touch layout is tested in a real browser when `GAMEDEVHUB_BROWSER_TESTS=1` is set and Playwright with Chromium is installed.

Your project list, what you trust and what the Setup page needs for updates and undo are kept in `~/.gamedevhub`; set `GAMEDEVHUB_HOME` to use another folder.

[AGPL-3.0](LICENSE)
