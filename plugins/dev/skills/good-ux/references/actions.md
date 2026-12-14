# Actions: hover, undo, risky actions

## Decision rule

Every action shows before the click what it does. Afterwards it can be undone; where it cannot, it is confirmed first.

| Action | Way back | Guard before |
|---|---|---|
| Reversible: edit, move, archive, soft delete | Undo | None, the undo is the safety net |
| Permanent delete of what the reader sees | None, and the confirmation says so | A confirmation that states the consequence |
| Permanent delete or change that takes unseen rows along, or reaches other people | None | The same confirmation, armed by typing the exact name |

## Patterns

**Hover as information.** It confirms an element is clickable, previews what lies behind it, or adds a deliberate touch of personality. Choose per element, not one effect on everything. Touch and keyboard never hover, so what it reveals also shows on focus and is never the only way to a function.

**Always a way back.** A reversible action offers undo instead of a confirmation. Where the undo and the confirmation appear, and how long an undo stays, is the shell's: `dev:desktop-shell` `references/sheets.md` in a consumer app, `dev:data-app-ui` `references/writes.md` in a data app. With no shell skill in play, the undo sits inline where the action happened ("Moved to archive · Undo") and stays until the next action. The browser back button returns to the previous view; which view state rides in the URL is the shell's decision (`dev:data-app-ui` `references/toolbar.md` in a data app). Every dialog and every step of a flow can be left with Cancel or Escape, and closing it never discards what the user typed on the page underneath.

**Confirming what cannot be undone.** A plain "Are you sure?" is clicked away by reflex. The confirmation names the thing and what will be lost ("Deletes project Acme Website and its 142 files"), and its button carries the verb and the object ("Delete Acme Website"), never "OK". The typed name guards only what takes unseen rows along or reaches other people, where a reflex click destroys what nobody looked at; on every delete it gets typed by reflex too.

## Anti-patterns

- A reversible action behind a confirmation dialog instead of an undo. It trains a blind "Yes" that then fails where it matters.

## What to check in code

```
group-hover:|onMouseEnter|confirm\(|AlertDialog|\.delete\(|undo|Undo|history\.|useSearchParams
```

For every write in scope, classify it against the table. `window.confirm` on a delete is a finding either way: too much for a reversible action, too little for a permanent one.
