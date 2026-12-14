# Interactions

How a control feels decides whether a screen reads as designed or as generated. "Don't just stop when it works": the generated version of each control below works and still feels like a form. Durations and easing come from the shell (`dev:desktop-shell` `references/motion.md`, or `dev:data-app-ui` for a data app), reduced motion from `dev:desktop-shell` `references/motion.md`; this file says what moves and why.

## Number dial

For a number in a known range that the user picks by feel: number of guests, a duration, a quantity. Not for a value a check hangs on (an age limit, a price, a contract): a dial resting on a preset value invites scrolling past the check, so that value is entered exactly, starts empty, and shows its consequence (`SKILL.md`, controls).

Build it in this order, each step for its reason:

1. **The number is the biggest thing on the card.** Visual hierarchy: the user came to set it, so it is what the eye lands on. Unit as a small word beside it ("29 years").
2. **The whole width drags.** Fitts's law: a target as wide as the card is hit without aiming. A ruler with tick marks shows the scale; one needle marks the value.
3. **One accent colour, only on the needle.** Von Restorff effect: the single coloured thing is the one that is remembered and found.
4. **Snap to whole steps.** Nobody is 29.4 years old. The ruler settles on the nearest step when the finger lets go.
5. **Numbers slide, they do not swap.** Object constancy: the old value moves out as the new one moves in, with a short motion blur between them; only the digit that changed moves (animate only the delta), so 29 → 30 moves both digits and 30 → 31 moves one.
6. **Tabular figures.** Every digit has the same width, so the number does not jitter while it changes.
7. **Natural mapping and inertia.** Up or right means more; a flick glides, decelerates, then snaps.
8. **Feedback per step.** Each step that passes the needle gives a visible tick; sound or vibration only where the shell allows it.
9. **A cue on hover and focus.** A soft glow on the draggable area says it can be dragged; arrow keys move one step, so the dial works without a pointer.

A stepper (large − and + around a big number) is the compact alternative for small ranges such as zero to five guests.

## One-time code

The generated version is a card with a gradient, six boxed inputs and a Verify button. Cleaned up:

1. **No Verify button.** The code submits itself when the sixth digit lands.
2. **Fewer words, fewer borders.** A heading, the number the code went to with a way to change it, plain tiles, no help paragraph.
3. **Contrast on the tiles,** not on decoration around them: the active tile clearly marked, filled tiles clearly different from empty ones.
4. **Each state has its own visual:** the active tile with a caret, a short check while verifying, a success mark, and on error the tiles shake once and clear while the focus stays.
5. **Autofill.** One real input behind the tiles with `autocomplete="one-time-code"` and a numeric keyboard, so the code from the SMS banner fills in with one tap, and paste works.
6. **Resend** appears after a countdown (about 30 s), not as a link that sends a second code at once.

## Carousel indicator

The page dots of a swipeable carousel switch to whichever page is **more than 50 % visible**, during the drag, not when the swipe completes or the snap settles. A dot that waits for the snap feels a beat late (Jakob's law).

Compute it on every scroll event: active index = `Math.round(scrollLeft / pageWidth)`. An `IntersectionObserver` with a threshold above 0.5, or a `scrollend` listener, both switch late.

## Tuning while building

Feel is tuned, not specified: a small debug panel in the running app (sliders for spring, damping, thresholds, durations) dials the values live; they then go into the tokens, and the panel never ships.

## Premium micro-interactions

For consumer pages and landing pages, never for a data app. Each one has a job; one alone is not decoration, all of them stacked are noise.

| Interaction | Its job | Fits |
|---|---|---|
| Magnetic button | The interface seems to respond to this user | A single primary call to action on a landing page |
| Staggered entrance | Paces how fast information arrives | Lists and grids appearing; the shell sets step and count |
| Page transition | Keeps the user inside one continuous experience | Every navigation; the shell sets the form |
| Controlled parallax | Depth that is felt more than noticed | One hero at most; overdone, it is what people complain about |
| Cursor with context | Says what is possible before the click (drag, open, play) | Canvases, galleries, draggable surfaces with a fine pointer |
