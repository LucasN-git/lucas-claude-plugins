# Budget levels

This file is the only place that holds all three levels. Each row is a moment of work and,
where one exists today, names the skill that runs it. When a new fixed-size skill arrives,
change only this table and run `/dev:setup` again; no other skill branches on budget.

| Moment | `minimal` | `standard` | `viel` |
|---|---|---|---|
| Main session model | Opus | Opus | the strongest model available (today Fable) |
| Subagents | Sonnet | Opus for building and judgment, Sonnet for finding and reading | Opus for every subtask |
| Planning a feature | one batched question in chat, then build | interview as an artifact page with answer fields, more rounds when needed; the last few questions in chat; options brief | as `standard`, options argued in full; for a new module two or three interface drafts |
| Proposal for a new page or a new feature with UI | none | current state plus one proposal actually built, kept lean | current state plus two or three proposals actually built |
| Building | the main session builds | one build agent | one build agent per vertical slice |
| Tests | existing tests run; new ones only for a bug fix | interface tests for every new behavior | as `standard`, plus a coverage check for features spanning several modules |
| Closing review | one `code-review` pass at `low` for features, none for small changes | small review (`dev:wrap-up`) on every code change; deep review on a large rebuild | small review for fixes and small features; deep review as soon as the data model or several modules are touched |
| Code size | count growth only | count; shrink when the project's limit is exceeded | count, shrink, and for features check that every addition earns its place |
| UX review | none | quick look at the changed pages in the browser, phone and desktop width | quick look in four formats (phone, tablet, small desktop, large desktop); for a new feature the whole area |
| Architecture check | guard tests only (tests that enforce the project's rules by machine) | scan when a module is added | as `standard`, plus an assessment after large rebuilds |
| Report | short, in chat | artifact for the plan and the hand-over of a feature | artifact with images for features |

Deep review means the project's own heavier review, else `starter:review` when installed, else a second `code-review` pass at `high`.

## Same at every level

- Mechanical checks (guard tests, type check, existing tests, the size count) always run; they cost almost no tokens.
- Evidence before done: the done report carries command and output, or an image.
- Claude fixes a red check itself and reports only what stays open.
- Proposal pages for mere changes, a deep UX review across all pages, and everything marked "none" above run on explicit request.
- Check depth follows the risk of the change. `viel` does not check everything to the maximum either, so tasks take no longer than they need.
- "Diesmal gründlich" or "diesmal schnell" holds for one task.
- A project may override budget and roles in its own CLAUDE.md.

## What the person sees when choosing

Show each level with its sentence below, plus the three or four rows above that differ most
noticeably for this person.

- `minimal`: „Ich stoße regelmäßig ans Limit." Gebaut wird direkt, geprüft wird fast nur, was eine Maschine umsonst prüft. **Deutlich schlechtere Code-Qualität**: Fehler in Logik und Oberfläche fallen oft erst dir auf.
- `standard`: Ein gesunder Mix aus Sparen und Prüfen. Tiefe Reviews bei großen neuen Features, die Oberfläche wird im Browser angesehen.
- `viel`: „Ich habe viele Tokens." Gründlicher bei jedem Feature, mehrere Vorschläge, stärkere Modelle; trotzdem mit Augenmaß bei der Dauer.
