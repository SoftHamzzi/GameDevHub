---
description: Judged rule. Warns when a reply sets or proposes a balance number (economy, price, probability, tuning) derived from the agent's own simulation or calculation. Balance numbers are tuned by the user through play.
kind: judged
applies-to: all
match-on: text
trigger: A reply from any agent sets, changes or proposes an economy, price, probability, reward or tuning number that the agent simulated, calculated or estimated itself.
match: '(?i)(\b(simulat\w*|balanc\w*|econom\w*|pric\w*|cost\w*|reward\w*|drop rate|probabilit\w*|odds|tun\w*|payout|income|expected value)\b|\d\s*(%|{{CURRENCY_UNITS}})|시뮬|밸런스|경제|가격|시세|확률|보상|수익|수치|조정|기댓값)'
question: "Does the text set, change or propose a game balance number (economy, price, probability, reward, tuning value) that comes from the agent's own simulation, calculation or estimate instead of a value the user gave or the user's play tuning?"
---

Balance numbers (economy, prices, probabilities, tuning) are never set by AI simulation or
calculation; the user tunes them by playing. Use the value the user gave. If the build needs
a number the user has not given, do not invent one: list it as a numbered question for the
user (the Lead asks), and do not present a computed value as a recommendation.
