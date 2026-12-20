---
description: Pattern rule. Game screen text must not contain an em dash. Fires when screen-text literals are written with one.
kind: pattern
applies-to: all
match-on: tool-call
trigger: Any agent writes a screen-text literal containing an em dash into a game text file.
match: '{{TEXT_LITERAL_REGEX}}'
files: [{{GAME_TEXT_GLOBS}}]
---

In-game text must not use an em dash (—). Split the content into separate lines with a
line break instead (for example "Team wiped out", then "All items were lost." on the next line).
