---
description: Pattern rule for the main session only. The Lead does not edit gameplay code itself; it delegates to {{AGENT_PREFIX}}-worker or  heavy-worker.
kind: pattern
applies-to: lead
match-on: file-path
trigger: The Lead (main session) is about to edit a gameplay source file.
match: "{{SOURCE_GLOB}}"
---

You are the Lead. Do not edit gameplay code yourself, however small. Write a brief and
delegate to `{{AGENT_PREFIX}}-worker` (or `heavy-worker` for root causes such as
replication and physics sync). If the user explicitly told you to make this edit yourself,
say so and continue.
