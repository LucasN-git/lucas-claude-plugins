# Style guide for explainer-video scenes

This guide describes what a scene in this Remotion project looks like and how it is built. Someone
who knows only the storyboard of a scene (`explainers/<key>/video/storyboard.md` in the workspace)
and this file should be able to build a scene that matches every other scene of the video. The
storyboard rules the content (what is visible at which moment); where it names colours, backgrounds
or a drawing style ("flat vector", "light grey-blue", "navy", "cream"), this guide wins.

The style is the animation language of 3Blue1Brown's videos, carried over from its library manim
(`3b1b/manim`, `manimlib/`): a very dark ground, thin light lines, the manim palette, things that
draw themselves instead of fading in, shapes that visibly turn into each other, a camera that pans
and zooms, and a lot of calm in the picture. It is rendered with Remotion, not manim; the kit in
`src/kit/` recreates the manim animations.

Contents: Two worlds · Palette and meaning colours · Type · Time model · Animation: manim terms in
the kit · The building blocks · Bullets and information density · Rules against dead air ·
Forbidden · Bitrate and upload package · Render and check · Create and register a scene

## Two worlds

Every video has up to two picture worlds, and every scene knows which one it plays in.

**The real world of the source** (figures, processes, terms, numbers, quotes) is pure 3Blue1Brown
language: a near-black flat ground `C.bg`, thin light outlines, translucent fills with a bright edge,
terms in Latin Modern that write themselves, arrows and braces as in manim. No textures, no
background gradients, no atmosphere. This world should look like a blackboard on which someone
thinks with great care.

**The metaphor world** (only when the storyboard has a metaphor, for example a ship at night, a
city, a garden) is a night-time picture book: a sky gradient from `C.night` to `C.nightLow`, stars
and moon, layered bands that drift slowly sideways, warm light dimmed in windows and lamps, outlines
with a fixed, slight hand tremor (`handPath`). Here the picture may tell a story: the time of day
changes (`skyAt`), weather comes in (`Cloud`), the camera travels through the scene. Figures,
leitmotif and meaning colours are the same in both worlds; that keeps it one film.

The content of the source comes first, never the metaphor. The picture-book world appears only where
the narrator tells the metaphor (`metaphor-story`); in figure and fact turns the real world carries
the scene, the metaphor half stays small and short. The storyboard's `kind` decides the world:
`metaphor-story` plays in the metaphor world; `diagram`, `process`, `comparison`, `table-build`,
`quote`, `title` and the source parts of `recap` play in the real world; `mapping` shows both side by
side. A video without a metaphor stays in the real world throughout.

## Palette and meaning colours

All colours come from `src/kit/theme.ts`. `M` holds the manim palette verbatim from
`manimlib/default_config.yml` (BLUE, TEAL, GREEN, YELLOW, GOLD, RED, MAROON, PURPLE, each A to E,
GREY A to E). Scenes use the semantic names in `C`, never a hex value.

The kit has five meaning tokens. Each video assigns its own meanings to them in
`src/videos/<key>/colors.ts` (own names mapped onto `C`), and the storyboard's "Visual language"
table says which meaning gets which token. Scenes use only the names from `colors.ts`.

| Role | Token | manim colour | Typical use |
|---|---|---|---|
| the main flow or process | `C.work` | BLUE_C `#58C4DD` | timelines, routes, process arrows, milestones |
| the leitmotif, the one thing to watch | `C.thread` | YELLOW_D `#F4D345` | the `Thread` element, pins, the concept the video follows |
| the system, tool or actor under study | `C.agent` | TEAL_C `#5CD0B3` | a software agent, a machine, an algorithm and what it produces |
| the source's own words | `C.paper` | GOLD_A `#F7C797` | quotes, documents, transcripts, notes |
| limits, and where a metaphor limps | `C.limit` | RED_C `#FC6255` | caveat labels, a notch in a connector, crossed-out things |

The leitmotif colour is the most striking colour of the film: only the leitmotif glows yellow and
carries a soft glow. No other area may be as bright and saturated. Because yellow means the leitmotif
throughout, `Indicate` highlights in white by default, not in yellow as manim does.

Everything without meaning is neutral: `C.ink` (white) for main lines and text, `C.ink2`/`C.ink3` for
secondary lines and labels, `C.mute` for guides and source notes, `C.faint` for grids and inactive
things. The scenery colours (`C.lamp`, `C.moon`, `C.hull`, `C.wave`, `C.dawn`, `C.morning`) belong to
the metaphor world only and stay below the meaning colours in brightness and saturation; lamp light
is always dimmed. `C.client` (PURPLE_B) is a one-off accent for a single label; give it a meaning in
`colors.ts` or leave it unused.

Areas in the real world are translucent (`FILL.body` 0.22) in the colour of their edge; the edge is 3
to 6 px (`STROKE`). manim's default stroke 4 equals 5.4 px at 1080p.

## Type

Terms, labels, quotes and legends are set in **Latin Modern Roman** (the LaTeX look of manim's
`Tex`), loaded locally from `public/fonts/lm/`; quotes in its italic. Only the small chapter line in
the footer is sans-serif (Plus Jakarta Sans). Sizes at 1080p come from `TYPE`:

| Purpose | Token | px |
|---|---|---|
| large term (one central technical term) | `TYPE.term` | 58 |
| quote from the source | `TYPE.quote` | 46 (down to 38 when space is short) |
| label, connector word, speech bubble | `TYPE.label` | 40 |
| source note, small addition | `TYPE.small` | 30 |
| a single large sign (?, ≈) | free | 90 to 130 |

30 px is the floor for everything meant to be read, measured on screen. Text inside a zoomed world
counts after the zoom (size 15 at camera zoom 2.5 is 37 px). Text almost always appears written
(`Write`, `Term`, `Quote`), never simply faded in. Which words stand in the picture is set by the
section "Bullets and information density": in real-world turns the key statements as short bullets,
plus the labels from the storyboard.

## Time model

Scenes know no fixed frames. They ask the narration for time, which `timing.json` supplies:

```tsx
const frame = useCurrentFrame();
const T = useSceneTiming();
const s = (sec: number) => T.s(sec);              // seconds -> frames, only for durations
const t1 = T.turn(1);                               // {from, end, duration} of the scene's second turn
const at = T.cue(0, 'what changed when the data came in');   // frame where the phrase starts
const until = T.cueEnd(0, 'the second group');      // frame where the turn's next cue starts
```

A cue is a verbatim phrase from the turn text. The storyboard's phrases (`animation[].at`) exist
already; every further one goes into `src/videos/<key>/extra_cues.json`
(`{"<scene_id>": {"<turn index within the scene>": ["phrase", ...]}}`), and then `timing.json` is
rebuilt. With voice-over and word times (the normal case once `episode.json` and `words.json` exist),
from the workspace:

```bash
remotion/with-render-lock.sh python3 "<plugin>/scripts/video/build_timing.py" <key> --voiced
```

(`<plugin>` is the root of the explainers plugin.) Every cue then starts exactly at the first word of
its phrase (to about 0.1 s). Without a voice-over the same script estimates (`build_timing.py <key>`).

Every movement is placed relative to a cue or turn, never as an absolute time. The real voice is
usually faster than the estimate; key frames are therefore built robustly: `keys`, `poseAt` and
`cameraAt` keep their keys in order themselves (each at least one frame after the previous one), and
where two events must not overtake each other, the later one is set with `Math.max(...)` (for
example: an object jumps only once it has arrived). A scene starts `LEAD_IN` (0.6 s) before its first
word and runs until the next scene begins.

## Animation: manim terms in the kit

An animation is a number from 0 to 1 computed from the current frame. `play(frame, start, duration,
rate)` is manim's `self.play(..., run_time=duration, rate_func=rate)`; default duration 1 s (`RUN`),
default curve `smooth`. There are no springs; manim has none.

| manim | kit | When |
|---|---|---|
| `smooth` (default) | `smooth` | almost always |
| `linear` | `linear` | Write, steady travel |
| `double_smooth` | `doubleSmooth` | DrawBorderThenFill |
| `there_and_back` | `thereAndBack`, `swell()` | pulse, Indicate |
| `rush_into` / `rush_from` / `slow_into` | `rushInto` / `rushFrom` / `slowInto` | arriving with momentum, braking |
| `running_start`, `overshoot`, `wiggle`, `lingering`, `squish_rate_func`, `there_and_back_with_pause`, `exponential_decay` | same names in `rate.ts` | rarely |
| `lag_ratio` | `lagged(frame, start, duration, i, n, lag)` | staggered groups (LaggedStart 0.05; clearly staggered 0.25 to 0.45) |
| key frames | `keys(frame, [[f, v], ...])`, `keysPt` | values over several stations |
| `path_arc` | `arcPt(p, q, t, angle)` | things travel on an arc instead of straight |

`progress(frame, start, duration)` is the linear progress; the highlights (`Indicate`,
`PassingFlash`, `Flash`, `FocusOn`) want it because they apply their manim curve themselves.

## The building blocks, each with a small example

Everything is imported from `../../../kit` (from `src/videos/<key>/scenes/`). Coordinates are
1920x1080, y downwards.

**Entrance.** Lines draw themselves (ShowCreation), shapes appear as an outline and fill
(DrawBorderThenFill), objects grow from the centre or arrive with an offset:

```tsx
<DrawPath d={polyPath(pts)} progress={play(frame, at, s(1.5))} stroke={C.work} width={4} dash="16 12" />
<BorderFill d={circlePath(960, 540, 60)} t={play(frame, at, s(2), doubleSmooth)} stroke={C.agent} />
<AgentHex x={960} y={540} draw={play(frame, at, s(1.6), doubleSmooth)} />   {/* every object has `draw` */}
<Figure x={800} y={900} draw={play(frame, at, s(1), doubleSmooth)} />
<Grow t={play(frame, at)} at={{x: 960, y: 540}}><Pin x={960} y={540} /></Grow>
<FadeIn t={play(frame, at)} shift={{x: 0, y: 30}}>...</FadeIn>
```

**Writing.** `Write` for one line, `WriteBlock` for several, `Term` for a technical term (optionally
underlined), `Quote` for a quote from the source (italic, paper colour, quotation marks, optional
source). Writing time after manim: 1 s up to 15 characters, else 2 s (`writeTime(text)`), quotes 2 to
3 s.

```tsx
<Term x={1450} y={196} text="feedback loop" t={play(frame, at, s(1.4), linear)} color={C.work} />
<Quote x={1450} y={650} text="the exact words of the source, five or more" t={play(frame, at, s(2.6), linear)} width={880} size={38} />
<Write x={1100} y={700} text="?" t={play(frame, at, s(1), linear)} size={130} />
```

**Transformation.** One shape visibly becomes another (`MorphPath`, point interpolation through
`@remotion/paths`); composite things go by `FadeTransform`; objects travel on an arc. A mapping
metaphor → real world is almost always a TransformFromCopy: a copy detaches from the original, which
stays, and turns into its counterpart on the way.

```tsx
// an outline turns into a folder while the group flies on an arc
const p = arcPt(fromOnScreen, toOnScreen, t, -0.8);
<g transform={`translate(${p.x} ${p.y}) scale(${mix(z0, z1, t)})`}>
  <MorphPath a={SHAPE_OUTLINE} b={folderBig} t={t} strokeA={C.ink3} strokeB={C.ink2} />
</g>
// a curved route becomes a straight timeline: interpolate each point to its point on the line
polyPath(route.map((p, i) => mixPt(p, {x: mix(x0, x1, i / (route.length - 1)), y}, t)))
```

**Highlight.** Short, once, where the narrator says it.

```tsx
<Indicate t={progress(frame, at, s(1))} about={pinPos}><Pin x={pinPos.x} y={pinPos.y} /></Indicate>
<PassingFlash d={threadPath} t={progress(frame, at, s(1.4))} timeWidth={0.6} color={C.thread} />  // a streak of light runs along the line
<FlashAround t={progress(frame, at, s(1.5))} cx={960} cy={540} w={420} h={90} />                  // light runs once around the frame
<Flash t={progress(frame, at, s(0.8))} at={hexPos} color={C.agent} radius={110} />                  // ring of rays
<FocusOn t={progress(frame, at, s(2))} at={{x: 960, y: 640}} />                                     // a focus circle closes
<CircleIndicate t={...} at={...} r={80} />  <SurroundRect t={play(...)} cx cy w h />  <Brace a b t label="..." />
```

**Camera.** Instead of hard cuts inside a scene, the camera pans and zooms. A scene draws in world
coordinates; `cameraAt` says which world point sits in the centre of the picture and how far it is
zoomed, with `smooth` between keys. `withDrift` adds slow breathing so a resting picture never
freezes. `Parallax` puts layers in depth (sky 0.15, far bands 0.55, foreground 1). When the camera
follows something moving, write its current position straight into the keys (`{at, ...objectPos,
zoom: 2.4}`), never placeholders that are computed out later; otherwise the picture swings at the
transition.

```tsx
const cam = withDrift(cameraAt(frame, [
  {at: 0, x: 1010, y: 500, zoom: 0.94},
  {at: T.cue(0, 'look at the second step'), x: 1240, y: 440, zoom: 1.55},
  {at: T.cue(0, 'Taken together') + s(0.8), x: 900, y: 500, zoom: 1.05},
]), frame, 0.8);
<CameraView cam={cam}>
  <Parallax depth={0.25}><Sky top={...} bottom={...} /><Stars /></Parallax>
  ...world...
</CameraView>
```

`toScreen(cam, p)` gives the screen position of a world point, for instance for a copy that flies out
of a zoomed world into the other half of the picture. Important small things stay small in their
world; the camera moves in when they matter.

**Figure.** People are jointed figures with a translucent body (coat shape) and head, line arms and
legs, round hands and short feet, no face. What someone does or feels shows in the pose: `POSES` has
`stand`, `attention`, `give`, `receive`, `point`, `pointDown`, `write`, `hold`, `think`, `speak`,
`wave`, `sit`, `sleep`, `slump`. Poses blend into each other (`poseAt`, `blendPose`); walking is
`walkPath` plus `walkPose`. An accessory shows the role (`cap`, `compass`, `wrench`, `pencil`,
`list`, `laptop`, `headset`); `morphTo`/`morphT` switches it. `figureJoints` gives hands, shoulders
and head in world coordinates: tie threads to the shoulder, hand things over from hand to hand.

```tsx
const pose = poseAt(frame, [[at, POSES.stand], [at + s(0.5), POSES.give], [at + s(1.4), POSES.stand]]);
const her = figureJoints({x: 1290, y: FLOOR, pose, face: 1});
const him = figureJoints({x: 1430, y: FLOOR, pose: offPose, face: -1});
const card = arcPt(her.handF, him.handF, play(frame, at + s(0.6), s(0.8)), -0.7);   // hand to hand
<Figure x={1290} y={FLOOR} pose={pose} face={1} accessory="wrench" tone={2} />
<Figure x={516} y={FLOOR} pose={POSES.sleep} rotate={-90} />   // lying: rotate around the hip (head towards -x at face 1)
```

An accessory can come off the figure: `lift={{x, y, rotate, opacity}}` moves it in figure coordinates
(x in the facing direction, up is -y), turns it around its hold and fades it.

Someone the viewer has met is recognisable: the same person has the same `tone` and the same
accessory in every scene (define the cast once in `src/videos/<key>/motifs/`). A figure never stands
stiff for seconds while something important happens; at least it changes pose or turns.

**Thread.** `Thread` is a leitmotif element: yellow, with a soft glow, slightly sagging and swinging
slowly. It can draw itself (`draw`), pulse (`thick`), fade (`opacity`), come loose and hang free
(`loose`, `hang`), and move: its end travels on an arc from one shoulder to a pin. A loose end leaves
`a` towards the side of its hanging point `hang`, even when `b` was on the other side, so a thread
that comes loose can point taut in the direction it is about to move to. In a small zoomed world it
gets `scale` (for example 0.46) so stroke widths follow the figure. Use it only when the video's
leitmotif is a connection between things; otherwise leave it out.

**Split mapping metaphor ↔ real world.** For `mapping` turns the metaphor world slides into the left
half and the real world opens on the right on dark ground; a soft gradient edge, not a hard line,
separates them. `SplitLayout` supplies the clipped halves; the metaphor world may keep its own camera
on the left (moving in on whatever the sentence names). Each correspondence appears as a
TransformFromCopy across, with at most one fine dashed helper arrow (`Arrow` with `dash`) in the
meaning colour while the sentence runs. The term is written once on the right side; `Connector`
(dashed arrow with one word on dark ground, italic; `italic={false}` sets the word upright, which a
paper-coloured label needs so it does not look like a quote) is the shorter alternative when no copy
flies across. At the end of the mapping one side takes over the whole picture as the dividing edge
leaves the frame.

**Quote and term** stand at the top; the quote in paper colour italic, the term in the meaning colour
of its concept (neutral concepts in white).

**Transition between scenes.** A scene runs a little past its window while the next comes in over
it. Without an entry, a soft cross-fade of 0.8 s (`fade`) applies. In `video.ts` the incoming scene
can choose `pan` (camera pans right), `rise` (down), `dive` (zoom into the centre) or `none`; `none`
only when the first picture of the new scene repeats the last of the old one and a shared element
then transforms (the scene builds that itself). Hence every scene shows its set from frame 0, never
an empty picture.

```ts
transitions: {'s06-detail': {kind: 'dive', seconds: 1}},
```

**More blocks.** `Bullets`, `Definition`, `Facts` (bullets, see below), `Arrow` (manim arrow, grows,
straight or curved, dashed), `Brace` (curly brace with a written word), `TimeAxis` (number line as
time axis with cursor), `Dot`, `SpeechBubble` (short written text, italic as a spoken word;
`textItalic={false}` for conversation snippets that are not quotes; several tails for a split
bubble), `NoteCard`, `OpenBook`, `ClosedBook`, `TranscriptStrip`, `SummaryCard`, `ChatWindow`
(generic, no brand; the channel column is at least as wide as the longest channel name, wider in
small windows), `Inset` (round picture detail), `AgentHex` and `Magnifier`, icons (`PersonIcon`,
`DatabaseIcon`, `ChecklistIcon`, `FolderIcon`, `ClockIcon`, `DocIcon`), atmosphere (`Sky`, `skyAt`,
`Stars`, `Moon`, `SoftLight`, `Cloud`, `Vignette`), line tools (`handPath`, `smoothPath`, `polyPath`,
`bowPath`, `polygonPath`, `roundRectPath`, `circlePath`, `bracePath`). The composition `kit-gallery`
shows the palette, all poses and the blocks on one sheet (`node stills.mjs kit-gallery --at 1,3,6`).

**Motifs of a video** live in `src/videos/<key>/motifs/`, not in the kit: everything that recurs in
several scenes of one video (a machine, a document, a cast of figures, a metaphor's set) as one
component with a clear interface, so it looks the same in every scene.

## Bullets and information density

The picture is not only mood but a running summary. Information density should be high; the graphic
stays the main thing and animates the thought, the bullets summarise it beside it.

- In every real-world turn (`diagram`, `process`, `comparison`, `table-build`, `title`, the source
  side of a `mapping`, `recap`) the **key statements of the turn stand as short written bullets**
  beside or below the graphic: 2 to 6 words each, each appearing on its cue in the narration
  (`T.cue`), at most 4 to 5 visible at once (dim older ones with `dimAt` or remove them with
  `hideAt`).
- A term of the source gets a one-line definition (`Definition`), the term in its meaning colour.
  Numbers and facts stand visibly (`Facts`: "14 interviews · 9 follow-ups", "≈200 employees").
- Where the storyboard names a page, it stands small beside the bullet (`source: 'p. 24'`).
- Bullets come from the narration of the turn, verbatim or tightly condensed. Invent nothing,
  anticipate nothing from other turns.
- Form: left-aligned list with a short dash, Write entrance, no full sentences, no text block, type
  34 px (`COLUMN.size`, never under 30). Long items wrap to the column width; the page note always
  fits after the last line; an item without a marker sets `marker: false`.
- **The column is the same in every scene: `COLUMN`** (from `kit/Bullets.tsx`). Text starts at
  `COLUMN.x` (1330 px), the first bullet sits on the baseline `COLUMN.y` (300), wrapping at
  `COLUMN.width` (to `SAFE.right`). A column heading sits on `COLUMN.headY`, indented by
  `COLUMN.indent` to the left, in `TYPE.label`; a second list below is offset with
  `bulletsHeight(items)`. The graphic stays left of `COLUMN.left` (1270 px) while bullets stand,
  also on the source side of a `mapping`. The column is drawn outside `CameraView` and never moves.
  When a new turn starts in the same scene, the old list fades out (`hideAt`) and the new one starts
  at the top again.
- Metaphor-world turns (`metaphor-story`) carry no bullets; there the picture tells. A recap may
  write its terms onto the motifs instead of into the column.

```tsx
<Bullets items={[                                   // without x, y, size: the column COLUMN
  {at: T.cue(0, 'about two hundred employees'), term: '≈200', text: 'employees, mostly remote', color: C.ink},
  {at: T.cue(0, 'one shared channel'), text: 'one channel per client'},
  {at: T.cue(0, 'their own assistant'), term: 'assistant', text: 'built in-house', color: C.agent, source: 'p. 11'},
]} />
<Write x={COLUMN.x - COLUMN.indent} y={COLUMN.headY} text="qualitative" t={head} size={TYPE.label} anchor="start" />
<Definition x={COLUMN.x - COLUMN.indent} y={620} at={T.cue(1, 'is called a feedback loop')} term="feedback loop" color={C.thread} text="output feeds back as input" />
<Facts x={COLUMN.x - COLUMN.indent} y={COLUMN.headY} items={[{at: a, value: '14', label: 'interviews'}, {at: b, value: '9', label: 'follow-ups'}]} />
```

`Definition` with an empty term (`term=""`) sets only the definition, without the dash.

## Rules against dead air

- From frame 0 the set stands. No empty picture at the start, no building from nothing while the
  narrator is already speaking.
- Every second shows either a new step or a calm, intended movement: the camera drifts
  (`withDrift`), a figure turns, a thread swings, bands drift. A fully still picture longer than one
  second is a fault.
- No step comes early: what the narrator has not said yet is not there yet. A step starts at its cue
  or just before (up to 0.3 s), so the eye is already there at the word.
- The end of a scene is not a still: in the last seconds the camera slowly moves in or out, or the
  last element gets a quiet highlight. Nothing important appears only in the last 1.5 s.
- Waits within a sentence (the narrator says something with no picture) are bridged by the camera,
  not by an empty frame; a speech bubble appears only just before its content is spoken.

## Forbidden

- Animated noise, film grain, flickering or "boiling" textures, trembling lines that change from
  frame to frame. `handPath` trembles fixed, never animated.
- 3Blue1Brown's trademarks: no pi creatures, no logo, no blue eye characters, no signature motifs;
  the figures of these videos are their own.
- Walls of text: running prose, full sentences except the quote, more than four to five bullets at
  once, slides without a graphic. Bullets as in "Bullets and information density" are allowed and
  wanted.
- Meaning colours for anything but their meaning (yellow lamps, teal waves, red decoration).
- Grey placeholder strokes as the content of speech bubbles; a bubble carries two to five real words
  or a symbol.
- Light backgrounds; the film never turns light, even a morning stays dark blue with a warm horizon.
- Springs, overshoot and bouncing as the default; movement is `smooth`.
- Numbers, quotes or examples that are not in the storyboard.

## Bitrate and upload package: the whole video stays under 47 MB

The package aims at 47 MB by default (`package.py --max-mb`), below the 50 MiB upload limit of a
larvis-oss instance. At 13 minutes that is about 400 kbit/s picture plus 64 kbit/s sound. It works
because most pictures are calm: dark areas, thin lines and soft gradients cost almost nothing.
Expensive is whatever moves everywhere at once: a whole screen that rolls or pans, many bands across
the full width, a quickly changing sky. In the metaphor world keep the constant motion small
(`withDrift` 0.7 to 0.8, slow bands) and let the camera travel only when the story asks for it.

The final cut is built by one script, the same for every video, from the workspace:

```bash
python3 "<plugin>/scripts/video/package.py" <key>          # render (through the lock), encode, poster, video.json, checks
python3 "<plugin>/scripts/video/package.py" <key> --skip-render --preset veryslow --height 900   # re-encode only
```

It renders the whole video (`--concurrency=2`) to `remotion/out/<key>.mp4`, encodes it in two x264
passes at the bitrate computed from the length (sound AAC, `-movflags +faststart`; if the file still
ends up too large, the second pass runs again with less), writes `poster.jpg` (1280 px wide, from the
master) and `video.json` (title and subtitle from `source.json` or the podcast dossier, chapters and
narrator from `episode.json`) to `explainers/<key>/video/package/`, and checks size, duration against
the voice-over, the sound track and the MP4 header. What differs per video (poster moment, encoder
settings, own description) goes into `explainers/<key>/video/package.json`; the head of `package.py`
describes the format. Stills from the encoded file (`--check-stills 30,150,...`) show whether dark
gradients band or thin lines smear.

## Render and check

On a 16 GB machine: one render at a time, `--concurrency=2` (set in `remotion.config.ts`), no Remotion
Studio in the background. Every render and stills run goes through `./with-render-lock.sh <command>`;
the lock refreshes while the command runs and counts as abandoned only after 20 minutes without a
refresh. While building, check with stills, not clips; for the whole video, contact sheets from stills
every 3 s (`node stills.mjs <key> --every 3 --scale 0.5`, about a minute) are the fastest overview.

```bash
cd remotion
./with-render-lock.sh node stills.mjs <key>-<scene_id> --every 2 --scale 0.5     # a still every 2 s, one bundle for all
./with-render-lock.sh node stills.mjs <key>-<scene_id> --at 3.5,12 --scale 1     # given seconds at full size
./with-render-lock.sh node stills.mjs <key>-<scene_id> --frames 0,450            # given frames
./with-render-lock.sh npx remotion render <key>-<scene_id> out/<scene_id>.mp4    # clip with its stretch of narration
npx tsc --noEmit                                                                 # type check
```

Stills land in `out/stills/<composition>/` unless `--out` names a folder. One second of video takes
about 1.9 s to render in a clip including bundling (about 2 minutes per minute of video at
concurrency 2). Order of checks: stills every 2 s, then dense (every 1 s) where things move, then the
clip with sound. Questions: Does every step land on its word? Is everything still for longer than a
second anywhere? Does something jump or jerk (a camera swinging through placeholder values; a figure
changing pose without blending)? Is every text on screen at least 30 px? Does every colour carry its
meaning?

Each stills or render run leaves a bundle `remotion-webpack-bundle-*` of about 34 MB in the temp
folder and does not remove it. Batch several scenes in one stills run, delete your own stills folders
afterwards, and remove bundles older than 90 minutes (no render takes longer, so no process still uses
them):

```bash
find "${TMPDIR:-/tmp}" -maxdepth 1 -name 'remotion-webpack-bundle-*' -mmin +90 -exec rm -rf {} +
```

Before a full render at least 10 GB should be free on the disk.

## Create and register a scene

1. File `src/videos/<key>/scenes/S<nn><Name>.tsx` with `export const S<nn><Name>: React.FC = () => {
   ... }`; outermost `<Stage>` (real world) or `<Stage bg={C.night}>` with `CameraView` (metaphor
   world).
2. At the top, a file comment of two to four lines on what the scene shows per turn.
3. Cues through `T.cue`; missing phrases into `extra_cues.json`, then rebuild `timing.json` (command
   above).
4. Import it in `src/videos/<key>/video.ts` and enter it under `scenes` with the `scene_id` from the
   storyboard; optionally a transition under `transitions`. Scenes not built yet appear as
   placeholders, so the whole video always renders.
5. The compositions appear by themselves: `<key>` (the whole video with sound) and `<key>-<scene_id>`
   (one scene with its stretch of narration).

The sound lies at `public/audio/<key>`, a link to `explainers/<key>/video/` in the workspace
(`public/audio/README.md`); `video.ts` names `audio: 'audio/<key>/episode.mp3'`. Without the file the
video renders silent, with no error.

A new video is set up once: folder `src/videos/<key>/` with `video.ts` after the pattern of
`src/videos/example/video.ts` (timing imported from
`../../../../explainers/<key>/video/timing.json`, `audio`, `scenes`, optional `legends` and
`transitions`), an empty `extra_cues.json` (`{}`), `colors.ts` and `motifs/`, then one import line and
one entry in `src/videos/index.ts`.
