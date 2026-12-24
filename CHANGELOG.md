# Changelog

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
