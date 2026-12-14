# Tables and lists

A generated table lists every field the data has, one column each, and leaves the reader to find the row, read across, and work out what is wrong. The table component itself (virtual scroll, sticky header, number format, row click) belongs to `dev:data-app-ui` `references/data.md` in a data app and to `dev:desktop-shell` `references/layout.md` in a consumer app; filters and search in a data app to `dev:data-app-ui` `references/toolbar.md`.

## Choosing the columns

Start from the job, not the schema. Ask what the reader does with this list on a normal day: find one row, spot the rows that need action, compare one figure down the column. Every visible column serves one of those. A list fits a 1280 px window without sideways scrolling, which in practice means about five to eight columns.

| Field kind | Where it goes |
|---|---|
| Identity (name, company) and its contact (person, email) | One column: avatar or logo, the name in weight, the contact as a muted second line |
| A figure people compare down the rows or sort by (revenue, size, health score, due date) | Own column, right-aligned, compact format. A panel shows one record at a time, so a figure moved there can no longer be compared |
| What needs action (overdue, blocked, at risk) | One attention column, or a mark on the identity cell, carrying the next step |
| A value that is the same for most rows (open blockers = 0, country = home country, status = active) | No column. Only the rows that differ get a flag where the eye already is |
| Descriptive facts looked up now and then (industry, country, IDs) | The record (panel or page), and still offered as filter and sort options (`dev:data-app-ui` `references/toolbar.md` puts both in their own menus) |

A request that names thirteen fields "for the table" names the data, not the columns: each requested field ends up a column, a filter or sort option, or a panel field; none is simply gone.

## Labels that say what to do

A status label that only names the problem ("At risk", "3 blockers") leaves the reader to work out the next step. Say the step: "Resolve 3 blockers", "Call: no contact for 62 days", "Renew: ends in 28 days". The label becomes a link or button that starts that step. A healthy row says nothing in that column; silence is the signal that all is well.

## Row actions

Frequent actions stay visible on the row (open, the one action most rows get). Rare and dangerous ones (delete, archive, duplicate, export) go into a `⋯` menu at the row's end. The delete itself follows `dev:good-ux` `references/actions.md`.

## Narrow screens

- **Consumer app:** each row becomes a card or a list row (`dev:mobile-shell` `references/layout.md`) showing identity, the one figure that matters and the attention mark. Everything else is in the record.
- **Data app:** the grid stays and scrolls sideways, as `dev:data-app-ui` decides; the column budget above keeps that scroll short.

## Example

An accounts list with company, contact, contact email, status, industry, country, sites, annual revenue, last contact, owner, contract end, open blockers and health score becomes:

| Column | Holds |
|---|---|
| Account | Company in weight; contact name and email below in muted text |
| Status | Customer, pilot, prospect, churned |
| Health | Score with a short bar |
| Revenue | Compact figure, right-aligned |
| Sites | Count, right-aligned |
| Next step | "Resolve 2 blockers", "Renew by 31.12.", "No contact for 62 days", "Check health: score 38"; empty when nothing is due. Every trigger that makes a row need attention produces a step, not only the most common one |
| Owner | The responsible person |
| Contract end | Date, highlighted only within 90 days |
| `⋯` | Edit, delete |

Industry, country, last contact and the raw blocker count live in the account's panel; industry, country and health band are filters, and "Longest untouched" and "Highest revenue" are sort options.
