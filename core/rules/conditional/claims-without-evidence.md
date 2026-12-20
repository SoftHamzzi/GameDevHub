---
description: Judged rule. Warns when a reply says something passed or is done without naming evidence.
kind: judged
applies-to: all
match-on: text
trigger: A reply from any agent says a build, test, check, QA row or fix passed or is done, and names no evidence in the same message.
match: '(?i)(\b(done|pass(ed|es|ing)?|verified?|fix(ed|es)?|works?|working|complete[d]?|finished|succe(ss|eded|ssful)|confirmed|green|resolved|ok)\b|통과|완료|확인|성공|해결|수정|정상|끝났|됐|되었)'
question: "Does the text claim that a build, test, check, QA row or fix passed or is done (통과, passed, done, 완료) without naming concrete evidence in the same text, such as a log path, a test name, a record file or an observed value?"
---

You claimed something passed or is done without evidence in the same message.
Name the evidence (log path, test name, record csv, observed value), or say it is
미확인. Feel, sync perception and fun are never judged by AI: write 사람 확인 필요.
