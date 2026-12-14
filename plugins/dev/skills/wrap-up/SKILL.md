---
name: wrap-up
description: Use when a code change is finished and about to be reported as done, committed, merged or handed over
---

# Wrap-up

Claude Code's checks only run when someone names them; this skill runs them after the code is written, before anyone hears "done".

The project's own closing rules come first: a review pipeline, gates or a required review level in its instructions. Where they exist, this skill adds only the steps they leave out and never runs a second pass of the same kind. A change too large for one pass goes to the project's heavier review if it defines one, else `starter:review` if available. A bug fix whose earlier fix did not hold goes through `dev:find-the-bug` before this sequence.

## When it does nothing

Skip the sequence and say so in one line when the change is only docs, copy, translations or configuration, or a handful of changed lines with no new condition, query or side effect.

## The sequence

In this order, because each step should see the result of the one before:

1. **`simplify`** cleans up reuse, duplication, efficiency and altitude and applies the fixes. It runs first so the review reads the code that will ship. It hunts no bugs.
2. **`code-review medium`** on the diff hunts correctness bugs. Use `high` when the diff touches the data model or a migration, permissions or roles, or money (prices, payments, invoices). Never `max` unless the user or the project asks for it by name: it starts many reviewer agents. Fix what holds up (`--fix` or by hand).
3. **`security-review`** only when the diff touches sign-in or sessions, permissions, SQL or other queries built from input, file paths, uploads or shell commands built from input, or secrets and keys.
4. **`run`** only when the change is visible to users (a screen, a command's output, a response someone reads) and the project's rules allow starting the app and a browser. For a screen, read `references/browser-check.md` and follow it: looking at whole pages misses the few-pixel faults a person sees in the first minute.

A diff that changes UI also gets `extern:web-design-guidelines` if available, after step 2: accessibility has no other owner. After a step that changed code, run the project's tests or typecheck before the next one. A step whose skill is not available here is skipped, not imitated.

## Report

Add one line per step and two more to the completion report (the `dev:app-blueprint` shape where it applies):

```
simplify:        <what changed> | skipped, <why>
code-review:     <level>, <findings, what was fixed, what stays open> | skipped, <why>
security-review: <findings> | skipped, <why>
run:             <pages, views, widths checked and not checked; offsets and findings> | not run, <why>
evidence:        <before and after: screenshot pair, else command or test output as text>
irreversible:    <migration that drops or renames, write to a foreign system, sent notification> | nothing
```

A step that failed or could not start says `failed: <reason>`; it is never reported as passed. A finding that was not fixed stays in the report as open.
