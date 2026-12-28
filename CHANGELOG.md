# Changelog

## [2.0.1] - 2026-12-28

- While a phone was still reading a project, the bar at the bottom showed seven entries of uneven width, two of them icons without a name. The bar now shows its final entries or none: a device remembers them from its last visit, and on a first visit they appear together once the project is read. The same holds for the list at the side of a tablet or a PC.
- The page is no longer shown half built before its first screen is ready, with empty bars and an empty panel over the content.

## [2.0.0] - 2026-12-28

**When you update:**

- **Change one line** in the project's `gamedevhub.json`: `"asset_hub": {...}` is now `"plugins": {"asset-hub": {...}}`. Until then the asset hub stays off and **Today** shows the exact line to write. Updating the project files on the **Setup** page changes it for you.
- Update GameAssetHub to 1.6 or later, then start your AI sessions again. A session that was open before runs the old tools and cannot ask questions. The dashboard names an older GameAssetHub and leads to its update.
- Open the **Setup** page once for each project that names a taste tool, an asset hub or another tool, and say that you trust it. Until then those pages are missing.

### Plugins and questions

- **Other hubs are plugins now.** GameAssetHub is the first one. Plugins have their own group in the menu, their own section on **Today**, and a tile on the **Setup** page with version, updates and a button that connects them. Without a plugin there is no group. The link that opened the asset hub from **Today** is gone. [How to make a hub a plugin](docs/plugins.md).
- **An AI can ask you a question in words**, and you answer it here. Questions have their own section on **Today** and their own page in the menu, apart from the pictures, models and sounds that wait in GameAssetHub.
- **Save, change, send.** Save an answer and send it later, save several and send them all at once, or save and send one right away. A saved answer can be changed until you send it, and what you sent can be looked up.
- Questions asked together are one card that says how many are left. A card says **Draft saved** while an answer you began waits, and **Withdrawn by the AI** when the AI took a question back that you had begun to answer.
- A line under the cards says how many answers were saved and not sent, and opens them.
- The number on **Today** and in the browser's title is the number of cards under **Choose now**. Questions written in your documents keep their own tile.
- On a phone the questions open inside the dashboard. There is no notification for a question.

### The dashboard

The pages show less at once: a picture or shape first, a number second, a sentence last. Everything else opens with one press.

- **Today** replaces the overview. It shows what waits for you as cards, three counts (questions in your documents, things to play or look at, work under way) and the way to release with the current stretch marked.
- Plans and design documents are cards with their first picture, or a coloured tile for their subject, and a ring for the checklist. What is under way comes first; finished and shelved plans are folded. The table is the second view. The board view is gone.
- An open document starts with its picture and a summary. Long sections and big tables are folded, and pictures a document shows or links appear in place.
- **Work** (before: Work units) shows the four steps with counts and the work in the chosen step, named by what its plan says.
- **Agents** shows each step and role with an icon. A role opens with what it may do; the permission table is behind a button.
- **Taste** is a wall of pictures and short quotes, 24 at a time, with its filters behind one button.
- The code map, the agents and Setup are under **More**. The source documents moved to the plans page.
- The details panel stays closed until you press something. The **?** button explains the page you are on.
- A page with many pictures no longer loses some of them while the PC is busy.
- New **Setup** page: set up a project for AI agents and keep it up to date. It installs the roles, rules, workflow, document templates and tools of [GameDevKit](https://github.com/SoftHamzzi/GameDevKit) 1.1, shows what would change before it writes, leaves the files you changed alone, asks when both sides changed one, and can take the last change back. Projects set up with GameDevKit 1.0.0 are recognised.
- The same page shows whether a newer GameDevHub or plugin is out and updates it with one button. It asks GitHub when you open it on this computer or press a button on it. This needs Git.
- Setup can also add [ArtHarness](https://github.com/SoftHamzzi/ArtHarness), an optional skill that helps your AI learn your taste in art. It is a trial, whether it helps has not been measured, and it has its own licence, AGPL-3.0-only.
- **Trust:** a project is only shown until you say on the Setup page of this computer, or with `--trust`, that you trust it. Before that nothing its settings name is started, opened or asked, and nothing is written. The question also lists the names, paths and commands the project brings for your AI tool. A program or value that changed asks again, also after **Undo**, and a program's folder that has a link in it, or that is reached through one, is refused.
- Only the GameAssetHub in your own folder is connected to your AI tool. If the project's settings name another one, GameDevHub still opens it, and Setup says that it is not connected and how to use your own copy. A connection to another one that is already there is left alone and named. **Undo** does not bring one back, and says so.
- A picture or sound that has become a link since it was found, or whose folder has, is not opened. A `root` that leads through a link is refused before anything else in the settings is read.
- A release is downloaded into a folder of its own, at exactly the commit its tag names, and checked there before it takes the old one's place.
- GameAssetHub is kept in your own folder, one copy for all your projects, and no longer inside the project.
- A phone or tablet sees what the PC saw last. Opening a page there no longer starts a program or makes the PC ask anything of the tools or of Tailscale: the PC asks by itself while phone access is on, and without an answer for five minutes the phone is shut out.
- **The dashboard updates itself.** While **Automatic updates** is on, it asks GitHub once a day whether there is a newer GameDevHub, takes it as the **Update** button does, and starts again at the same address. It never changes project files. It is on unless you switch it off on the **Setup** page.
- The running version stands at the foot of the side bar, on a phone under **More**, with a mark while a newer one is out.

## [1.1.0] - 2026-12-24

- The settings, the asset hub's page and its card on a phone show whether [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) notifies your devices of new review requests, and on how many. Press it to open the switch in the asset hub. Needs GameAssetHub 1.4 or later.

## [1.0.2] - 2026-12-24

- Opening the dashboard through a second private address no longer makes the first one wait.

## [1.0.1] - 2026-12-24

- A phone no longer loses its connection for a moment, or waits, when the PC is so busy that Tailscale answers slowly. The page keeps working while the address is checked again beside it.

## [1.0.0] - 2026-12-24

GameDevHub is now the dashboard alone. The installer (`setup.py`, `BOOTSTRAP.md`, skills, guards and templates) moved to [GameDevKit](https://github.com/SoftHamzzi/GameDevKit).

**If you installed ProjectMap with the old kit:** the copy in your project's tools folder keeps working but gets no more updates. Clone this repository, open your project with it, then delete that copy and its Tern plugin.

- The page, the installed app and the command line speak English, Korean, Japanese and Chinese. The page follows the browser's language, a choice in the settings is remembered on each device, and project documents can use English or Korean headings.
- One dashboard opens any number of projects. Add a folder once and switch from the top left.
- Folders are detected. A small `gamedevhub.json` in the project names the ones that are somewhere else.
- Every card on the first page says what it is and what opens when you press it.
- Failures in finished or shelved plans are shown as history and no longer count as today's failures.
- GameAssetHub starts and opens inside the page. Other local tools can have their own tab.
- A taste log can have its own page: see, correct, set aside and pause what was recorded about your taste, and confirm the rules drafted from it.
- Phones and tablets have their own layout: one screen at a time with buttons at the bottom, sheets instead of menus, swipe and pinch on pictures and the code map, and the back button closes what is open before it leaves a view.
- The page installs as an app on a computer, phone or tablet. When the computer is off, the app says so instead of showing old contents.
- **Use on a phone** in the settings sets up a private address through Tailscale after showing what it will do, draws a code for the phone's camera, and can remove that address again. The taste log can be read on the phone; changes stay on the computer. An address that Tailscale Funnel has opened to the internet is never offered and gets no answer.
- On a phone, text is sent compressed, unchanged data is not sent again, and pictures arrive in a smaller size until you zoom in.
- New look with light, dark and Christmas themes (with a switch for the falling snow), a details panel, search on every page and a layout for narrow windows.
- The old ProjectMap plugin for the Tern terminal was replaced by a small one in [`tern-plugin/`](tern-plugin/README.md): buttons and a panel that open GameAssetHub and GameDevHub in your browser. It is optional; `GameDevHub.cmd` or `python server.py` opens the dashboard without it.
