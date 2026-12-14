---
name: ux-craft
description: Use when building or reworking a screen, page, detail view, table, list, filter panel, form or flow, or when a page feels crowded, overloaded or jumps on a click
---

# UX craft

Decides what a screen shows at first glance, what waits one level down, and how its controls feel in the hand. A first draft usually gets the data right and the weight wrong: every group open, every column shown, every fact said three times.

Where things open belongs to the shell (`dev:data-app-ui` for a data app, `dev:desktop-shell` and `dev:mobile-shell` for a consumer app); states, forms, undo and consistency to `dev:good-ux`; the generated look to `starter:remove-ai-tells`.

## Progressive disclosure: the first view

The first view of a screen answers the question the user arrives with and offers the next step. Everything else stays reachable, usually one interaction away.

Sort every item on the screen into one of three levels before writing markup:

| Level | What goes here | Form |
|---|---|---|
| **First view** | Identity (who or what this is), what needs a decision now, the data of the daily job, the primary action | Visible on load, at the top |
| **One level down** | Reference facts looked up now and then (address, bank details, sizes, IDs), finished items, history beyond the latest few entries, secondary actions, rare filters | Collapsed group, tab, `⋯` menu, "show all" |
| **Own place** | A job of its own: editing the whole record, settings, a full log to search | The shell decides where it opens |

The test for each item: would the user miss it on most visits if it were closed? If not, it goes down a level. Frequency decides, not importance; a bank mandate is important and still looked at twice a year.

Then check the sort against the request: every field and function it names has a place on one of the three levels. A slimmer page that lost a field is a regression, not a cleanup.

Choose the container by the shape of what is hidden:

- **Collapsed group with a summary line.** For a block of reference facts. Closed, it still says its state in one line ("SEPA mandate · active · …3000"), so the user knows whether opening it is worth it.
- **Tabs with a count.** For parallel collections of the same thing (tasks, shifts, payments, notes). The busiest daily collection is the default tab.
- **A capped list.** The newest five to ten entries, then "show all 30". Finished items sit in their own collapsed group under the open ones.
- **`⋯` menu.** Rare and dangerous actions. Frequent actions stay visible as buttons.
- **Reveal on intent.** A capability the user calls up when needed (an insert menu behind `/`, a search that narrows as one types) instead of a toolbar that shows all of it.
- **A default with "adjust".** A sensible preset with a way to change it, instead of a settings panel presented up front. A long option list that must stay gets labelled groups.

Two rules keep disclosure honest:

- **An exception climbs.** A collapsed group whose content needs action now (a returned payment, an overdue task, a contract ending in 30 days) does not hide it: the exception shows in the first view, and the group stays closed around everything else.
- **The daily job is never deeper than one interaction.** If the user needs something on most visits, it stays visible even when the screen gets busier. Progressive disclosure is a hierarchy, not a hiding place.

## One fact, one place

On the first view each fact and each action appears once, in the place where the user acts on it. A status shown as a header badge, again in an attention box and again as a red tab count is the same sentence three times. A summary tile earns its place only when it says something the rows below do not.

## Filter and settings panels

A filter or settings panel (phone sheet, menu, side panel) is a list of rows on every shell:

- **One row per setting:** label left, current state right, one line at the app's list-row height, rows divided by a hairline only.
- **The choice opens in place.** A tap unfolds that row's options beneath it; opening another row closes the open one without moving the tapped row. Two to four short options stand as a segmented control in the row.
- **A row that differs from the default is marked,** so the closed panel says what narrows.
- **Reset sits in the head beside the title,** quiet and disabled while nothing differs, never hidden and never at the bottom.
- **No footer, no result count.** Changes apply live to the content behind; the number of narrowing rows sits on the button that opens the panel.

## Working surface first

On a page whose content is a surface to work on (map, board, canvas), the page's own head (title, headline figure; not the app's chrome) is full size only on arrival. The first action on the surface or opening a panel shrinks it to one slim line; a tap on that line brings it back. This is the one planned move; later clicks leave the layout still.

## Lists and tables

A table shows the columns someone scans, sorts or acts on daily, and fits 1280 px without sideways scrolling. Identity merges into one column; a column of mostly one value goes, and only the rows that differ get a flag; a problem status becomes the next step as a link. Figures compared down the rows stay columns; descriptive fields go to the record and stay sort and filter options.

Read `references/tables.md` before building a table or list with more than five fields per row.

## Controls that feel right

The control follows the value, not the data type:

| Value | Control |
|---|---|
| A number in a known range picked by feel, where nothing checks it (guests, duration, a rating) | A draggable dial or a stepper, the chosen number the biggest thing on screen, snapping to whole steps |
| A value that a check or consequence hangs on (an age limit, a price tier, a contract term) | Exactness before feel: the exact input the check needs (a birth date for an age limit), no preset value that already passes, and the consequence of the entered value shown at once ("Under 18: beer and wine only") |
| A one-time code | Separate tiles over one real input, filled by the SMS autofill and by paste, checked the moment the last digit lands, no Verify button |
| A swipeable set of pages (carousel, onboarding) | Page dots that switch as soon as the next page is more than half visible, while the finger is still moving |
| Free text, names, exact data | A field, per `dev:good-ux` forms |

Read `references/interactions.md` when building a dial, stepper, code entry, carousel or any micro-interaction, or when a consumer screen is meant to feel premium.

## A control says what it opens

People click by guessing where it leads; a chevron that opens a menu here and a side panel there turns every click into a gamble. Each kind of trigger is told apart by its look: changes something in place · opens a choice at the control · expands in place · explains a word · runs an action · opens a layer over the page (side panel, sheet, dialog) · goes to another page · leaves the app.

- **A sign means one thing across the app and never lies, at any width.** A dropdown chevron never opens a sheet; where the target changes on the phone, the sign changes with it.
- **At most one destination sign per element, always in one spot.**
- **The notation lives in the app's design rules.** Look it up before building a trigger; where there is none, set one before the second trigger exists. A gesture the whole app uses one way (every table row opens the panel) needs no extra sign.

## Layout that holds still

A click that changes content in place (a view, unit, period, filter, a selection on a map or in a list) moves nothing around it. People aim by position: a button that slid because a label got shorter or a filter line appeared turns the next click into a search.

- **Changing text holds the space of its longest version** (open-ended text truncates in a fixed slot, numbers in tabular figures); **a fixed surface (chart, map, card) holds its height across views.** A list whose length changes moves only what stands below it.
- **The options of a segmented control or tab set keep their width whichever is chosen, and carry icons on all options or on none.**
- **What appears only after an action (the line of active filters, the panel for a selection, feedback, a field error, a count) has its place from the start, or a place that displaces nothing.** Content moves only when the user explicitly expands something, and then only downward.
- **Siblings align.** Elements side by side or in one group (panels over a map, the tools of one row, tiles) share one distance to their common edge and one between each other, one value per relationship. A switch a few pixels lower than its neighbour reads as a mistake.
- **One building block per pattern.** Every place that does the same thing (pick one of a few, toggle, open a menu) uses the same shared component. A hand-built one gives itself away by lacking what the shared one does, such as the selection that slides; before handing over, run the duplicate search in `dev:good-ux` `references/consistency.md`.

Measured, not looked at: `dev:wrap-up`, step `run`.

## Further references

- `references/ai-features.md` when a screen shows an AI assistant, agent or bot that works for the user.
- `references/screens.md` at the kickoff of a consumer app, or to find standard screens it lacks.
- `references/glossary.md` when a UX term (information architecture, dark pattern, contrast level) comes up in a request or a review.
- `references/inspiration.md` before designing a component that has no precedent in the app.

## Before calling a screen done

Open it at laptop width and at 390 px; read the first view only, top to bottom.

- [ ] Every item in the first view would be missed on most visits if it were closed
- [ ] Every collapsed group says its state in its summary line; nothing needing action today is inside a closed one
- [ ] No fact or action appears twice in the first view
- [ ] Every field and function the request names is still on the page, on some level
- [ ] Tables fit 1280 px without sideways scrolling; figures compared across rows are columns; rare row actions sit in `⋯`
- [ ] Numbers picked by feel are dialled; values a check hangs on are exact, not preset, and show their consequence; codes submit themselves; carousel dots switch at half
- [ ] Every trigger's sign matches the app's notation, at both widths
- [ ] Every in-place switch measured, or reported as not measured with why: neighbours keep their boxes, siblings share their edges, each pattern has one shared component
- [ ] A filter or settings panel at 390 px: head and every row fit without scrolling, the first row starts right under the head, nothing stands below the last row
- [ ] A working-surface page with a panel open still shows the surface over at least half the window height
