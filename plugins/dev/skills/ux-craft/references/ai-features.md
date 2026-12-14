# AI features

An assistant that works for the user over days is a teammate, not a text field; a chat window with a spinner hides everything that makes such a teammate trustworthy. Five traits turn it into one, each with what the screen shows:

| Trait | What the screen shows |
|---|---|
| **Identity** | A named, persistent assistant per context (per customer, per project), with its own place in the app, instead of an anonymous answer in a chat bubble. The user knows whom they are dealing with and that it remembers. |
| **Tools** | Which data, sources and calculations it used for a result, visible next to the result. A finding nobody can trace is a finding nobody can check. |
| **Progress** | What it is working through right now and what is still open (which records checked, which ranges, which steps left), instead of a spinner. Progress is also the loading state for long runs. |
| **Routines** | Work it runs on its own schedule (a weekly re-check, a nightly scan), listed where the user can see, pause and change them, with what changed since the last run. |
| **Action** | Results become concrete next steps the user can confirm or reject (a task, a draft, a proposed change), never only text to read. Confirming writes; rejecting teaches. |

When the feature calls the Claude API or the Anthropic SDK, read the built-in `claude-api` skill before writing that code (model ids, streaming, tool use, caching); this file only decides what the screen shows.

Apply them by disclosure, like any other screen: the first view shows the current result and its next step; progress, sources and routines sit one level down until the user asks or something needs attention.

A write the assistant proposes follows the same guards as a write by hand (`dev:good-ux` `references/actions.md`): reversible ones get undo, irreversible ones the confirmation that reference sets.
