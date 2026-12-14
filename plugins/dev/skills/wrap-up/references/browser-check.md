# Browser check of a screen

A whole page judged as one scaled-down screenshot hides exactly what a person sees in the first minute: a number sitting on a table rule, a toolbar a few pixels lower than its neighbour, a header that gained a line after a click. Full e2e runs and review fleets pass these routinely. The check therefore looks closer and measures.

1. **Cover every state, not the default.** Open every page the diff touches in each of its views (table, chart, map …), with a filter set, and with a selection open, at desktop width and at 390 px. A fault in a second view is missed by a pass that only opened the first.
2. **Look at sections, not pages.** In each state, take element screenshots at full resolution of each section: table head and first rows, first and last column, the page edges, panels, toolbars. Judge spacing and alignment there, not on the full-page picture.
3. **Measure what the eye skips.** Read bounding boxes and computed styles for:
   - text closer than 4 px to a border or rule, or overlapping it
   - text that is cut off (`scrollWidth > clientWidth` without an intended ellipsis)
   - cells that do not line up with their column head
   - siblings in one group whose shared edge or gap differs by 1 to 6 px
   - lines that attach to no element
4. **Measure every interaction the diff touches.** Read the boxes of the clicked control, its group and everything above and beside the changed content before and after the click, at both widths. A change over 1 px is a finding, except the moves `dev:ux-craft` allows (layout that holds still).

The `run` report line names the pages, views and widths that were checked and the ones that were not.
