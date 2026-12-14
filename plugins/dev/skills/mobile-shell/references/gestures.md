# Gestures

The three shell gestures that are not a plain scroll. All maths lives in one script module without DOM: axis, rubber band, velocity, ownership over an ancestor chain, and one decision per gesture with its named thresholds. Components only build the chain and write styles; a threshold never appears as a bare number in a component. Thresholds become code through the token mirror (`dev:desktop-shell`, `tokens.md`).

Every gesture declares its axis to the browser first: `touch-action` on the element, and a non-passive `touchmove` only where `preventDefault` must stop scrolling (swipe frame, sheet content, pull to refresh). Only the first move event is cancelable, so the decision falls there.

Common maths: an axis is decided once one direction passes 8 px and outweighs the other by 1.3; velocity comes from the samples of the last 100 ms only (the thumb brakes or flicks at the end); the rubber band is `max · tanh(distance / max)`.

## Swipe

Touch only, below the breakpoint. The frame carries `touch-action: pan-y`. Once the axis is horizontal the content follows the finger: 1:1 toward a neighbour, rubber-banded where there is none; short of the threshold it glides back, on commit it holds until the new page lands, and the switch is a real navigation. The transform lives only that long: left behind, it makes the frame the containing block of every `position: fixed` descendant, so sheets would move with the page. Reduced motion moves nothing.

**Level before area.** Below an area's root a swipe in either direction climbs one level; only at the root does it switch to the neighbouring area in bar order. The target of "up" is the page's parent node in the page tree (`dev:desktop-shell` `references/layout.md`); where the page has none, or it lies outside the area, the area root.

A page outside the areas (account, inbox, a page opened from the menu) climbs only within its own root and never switches areas. The target is a pure function with a test.

Ownership: the content keeps the gesture when an ancestor up to the frame scrolls sideways and has something to scroll, carries a no-swipe attribute (carousels, drawing surfaces, onboarding slides), or is a field, a select or anything editable. Starts within 24 px of the left edge are ignored: the OS back gesture lives there.

Commit at ≥ 50 px, or at a flick faster than 0.35 px/ms with at least 24 px moved. No neighbour, no commit: at the ends the content only gives the rubber band.

On release, in this order: store the origin direction (the arriving page enters from that side), set the optimistic target (the marker starts moving), store the leaving area's scroll position, then navigate. A level-up stores only the origin: no target, no scroll position. Once the new page has landed no inline style remains on the frame; a test asserts that.

Neighbours are prefetched, never pre-rendered.

## Sheet drag

Handle and head: `touch-action: none` and pointer capture. Content: `touch-action: pan-y`; the first move beyond a 10 px tap slack asks the ownership rule, and until then a tap stays a tap (taking the drag earlier makes iOS drop the click). The rule, first match wins:

- mostly horizontal (|dx| > 1.3 |dy|): the content;
- a scroller in the chain that is not at its top: the content;
- within 250 ms after the content last scrolled: the content (a fling still running into the top edge);
- downward with everything at the top: the sheet;
- upward: the sheet when the content cannot scroll, and always at half, where the first swipe up expands to full before the list scrolls.

During the drag the sheet gets its own compositing layer and one style write per frame. Release: down ≥ 88 px or a flick > 0.5 px/ms with ≥ 24 px closes from content or half; from full only ≥ 160 px closes, a flick alone only drops it to half (a downward swipe there is usually a scroll). Up ≥ 48 px or a flick expands to full; beyond full it gives at most 16 px of rubber band. The snap continues at the finger's last speed: duration from remaining distance and speed, clamped to the slow duration.

## Pull to refresh

The root's `overscroll-behavior-y: none` on `html` removes the browser's own (`contain` only stops the chain; the document itself still bounces and drags the header along), so the app's pull-to-refresh owns the gesture. Only the 36 px spinner moves, starting below the header; its inline styles clear after every gesture. Triggers at 64 px of rubber-banded pull (max 112), or on a flick > 0.5 px/ms with ≥ 32 px. Off when the scroll surface is not at its top, inside a no-swipe region, while a dialog or any overlay is open, and without a coarse pointer, so trackpads never trigger it.
