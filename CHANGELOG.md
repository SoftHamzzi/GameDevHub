# Changelog

## [1.3.0] - 2026-12-28

- **Questions in words on Today.** An AI can now ask you something in words, and **Choose now** shows it beside the picture reviews: its subject, its title and how many options it has. Questions asked together are one card that says how many are left. Press a card to answer it in GameAssetHub. Needs GameAssetHub 1.5 or later; an older one shows its picture reviews as before.
- A card says **Draft saved** while an answer you began waits there, and **Withdrawn by the AI** when the AI took a question back that you had begun to answer.
- **An answer that was not sent no longer disappears.** One line under the cards says how many there are, and its link opens the place where you choose where to send them. An answer that waits for the rest of its group is not counted.
- The number on **Today** and in the browser's title is now the number of cards under **Choose now**. Questions written in your documents keep their own tile and are no longer added to it.
- **The dashboard updates itself.** While **Automatic updates** is on, it asks GitHub once a day whether there is a newer GameDevHub, takes it as the **Update** button does, and starts again at the same address. It never changes project files. It is on unless you switch it off on the **Setup** page.
- The running version stands at the foot of the side bar, on a phone under **More**, with a mark while a newer one is out.

**When you update:** to be asked in words, update GameAssetHub too and then start your AI sessions again. A session that was open before runs the old tools.

## [1.2.0] - 2026-12-27

Not released on its own: it comes with 1.3.0.

The pages show less at once: a picture or shape first, a number second, a sentence last. Everything else opens with one press.

- **Today** replaces the overview. It shows the reviews that wait in [GameAssetHub](https://github.com/SoftHamzzi/GameAssetHub) as picture and sound cards that open there, three counts (questions for you, things to play or look at, work under way) and the way to release with the current stretch marked.
- Plans and design documents are cards with their first picture, or a coloured tile for their subject, and a ring for the checklist. What is under way comes first; finished and shelved plans are folded. The table is the second view. The board view is gone.
- An open document starts with its picture and a summary. Long sections and big tables are folded, and pictures a document shows or links appear in place.
- **Work** (before: Work units) shows the four steps with counts and the work in the chosen step, named by what its plan says.
- **Agents** shows each step and role with an icon. A role opens with what it may do; the permission table is behind a button.
- **Taste** is a wall of pictures and short quotes, 24 at a time, with its filters behind one button.
- The code map, the agents and Setup are under **More**. The source documents moved to the plans page.
- The details panel stays closed until you press something. The **?** button explains the page you are on.
- A page with many pictures no longer loses some of them while the PC is busy.
- New **Setup** page: set up a project for AI agents and keep it up to date. It installs the roles, rules, workflow, document templates and tools of [GameDevKit](https://github.com/SoftHamzzi/GameDevKit) 1.1, shows what would change before it writes, leaves the files you changed alone, asks when both sides changed one, and can take the last change back. Projects set up with GameDevKit 1.0.0 are recognised.
- The same page shows whether a newer GameDevHub or GameAssetHub is out and updates them with one button. It asks GitHub when you open it on this computer or press a button on it. This needs Git.
- Setup can also add [ArtHarness](https://github.com/SoftHamzzi/ArtHarness), an optional skill that helps your AI learn your taste in art. It is a trial, whether it helps has not been measured, and it has its own licence, AGPL-3.0-only.
- **Trust:** a project is only shown until you say on the Setup page of this computer, or with `--trust`, that you trust it. Before that nothing its settings name is started, opened or asked, and nothing is written. The question also lists the names, paths and commands the project brings for your AI tool. A program or value that changed asks again, also after **Undo**, and a program's folder that has a link in it, or that is reached through one, is refused.
- Only the GameAssetHub in your own folder is connected to your AI tool. If the project's settings name another one, GameDevHub still opens it, and Setup says that it is not connected and how to use your own copy. A connection to another one that is already there is left alone and named. **Undo** does not bring one back, and says so.
- A picture or sound that has become a link since it was found, or whose folder has, is not opened. A `root` that leads through a link is refused before anything else in the settings is read.
- **After this update:** open the Setup page once for each project that names a taste tool, an asset hub or another tool, and answer that question. Until then those pages are missing.
- A release is downloaded into a folder of its own, at exactly the commit its tag names, and checked there before it takes the old one's place.
- GameAssetHub is kept in your own folder, one copy for all your projects, and no longer inside the project.
- A phone or tablet sees what the PC saw last. Opening a page there no longer starts a program or makes the PC ask anything of the tools or of Tailscale: the PC asks by itself while phone access is on, and without an answer for five minutes the phone is shut out.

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
