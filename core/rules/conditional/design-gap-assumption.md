---
description: Judged rule. Warns when a reply states a game design rule or number as settled that the user has not stated.
kind: judged
applies-to: all
match-on: text
trigger: A reply from any agent states a design rule, number or edge case as decided when it comes from neither the user nor a 확정 item in DOCS/design.
match: '(?i)(\b(assum\w*|presum\w*|probabl\w*|likely|guess\w*|default\w*|design\w*|pric\w*|probabilit\w*|percent\w*|rate|decid\w*|settled|confirmed|확정)\b|\d\s*(%|{{CURRENCY_UNITS}}|초|개|배|명|ms|sec)|가정|추정|아마|기본값|디폴트|설계|가격|시세|확률|수치|비율|결정|정했|정함)'
question: "Does the text state a game design rule, number or edge case as decided or settled when it is not marked as coming from the user or from a 확정 item in DOCS/design (for example the agent's own assumption or a guess filling a 미정 gap)?"
---

You may have filled a design gap with your own assumption. Design belongs to the user.
Leave the item 미정, list it as a numbered question for the user, and continue with
what is 확정. Only the user's explicit statement makes an item 확정.
