# Choosing verification rigor

Choose rigor for each change, not once per project. A narrowly scoped text or tooling repair can use the smallest check that proves the root cause is fixed. A feature that touches multiplayer authority, save compatibility, economy, or destructive migrations requires explicit cross-system checks and independent review even if the patch is short.

| Tier | When to use it | Evidence |
| --- | --- | --- |
| `fix` | Known cause, tight change, no contract change | Focused regression and relevant checklist row |
| `lite` | One feature with a known contract | Plan, scoped tests, and relevant engine checks |
| `full` | Cross-module, authority, saves, significant risk, or uncertain design | Approved plan, independent review, focused automation, and human/engine QA as needed |
| `spike` | Bounded research with no commitment to ship | Question, timebox, and recorded observations; do not promote experimental code without review |

Choose automated rule checks, normal-path presentation checks, or human-only feel rows independently from the overall rigor tier. See [workflow phases](../core/workflow/six-phases.md).
