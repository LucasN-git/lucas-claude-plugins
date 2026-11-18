# Brief: build the scenes of an explainer video

Shared part of the brief for the two scene builders of a video. The coordinating session adds per
agent: the key, the plugin root `<plugin>`, the workspace path, which scenes (`scene_id` from to) the
agent builds, and whether it does the setup first.

## Project

`remotion/` in the workspace (Remotion 4.0.529, TypeScript). Each video: one narrator, 1920x1080,
30 fps, the agreed length. Sound, turn times and word times lie in `explainers/<key>/video/`
(`episode.mp3`, `episode.json`, `words.json`; `timing.json` is built from them), script and storyboard
next to them (`script.json`, `storyboard.json`, `storyboard.md`).

Style: the animation language of 3Blue1Brown (dark board, lines that draw themselves,
transformations, written terms, a moving camera). **Content first, high information density: graphics
explain the concepts, beside them the key statements run as short written bullets.** Metaphors only
where the storyboard explicitly has one.

## Required reading, in this order

1. `remotion/STYLE.md` in full. Binding: palette, type and minimum sizes, building blocks, bullets,
   time queries, rules against dead air, forbidden things, render commands, registration.
2. `explainers/<key>/video/storyboard.md`: "Visual language" (this video's meaning colours and motifs)
   and your scenes. Per turn it gives narration, picture, animation steps (`at` = verbatim cue in the
   narration) and the bullets.
3. Models: `remotion/src/videos/example/` (folder layout, `video.ts`, two small scenes) and the
   `kit-gallery` composition (palette, poses, every building block). Render stills of the gallery
   (command below) and actually look at them.

## Setup (first agent only, before both build scenes)

1. Missing `remotion/node_modules/`: `npm install` in `remotion/`.
2. Sound link (per machine): from `remotion/`,
   `ln -s ../../../explainers/<key>/video public/audio/<key>`. Without it the video renders silent,
   with no error.
3. `src/videos/<key>/video.ts` after the pattern of `src/videos/example/video.ts` (import of
   `../../../../explainers/<key>/video/timing.json`, `audio: 'audio/<key>/episode.mp3'`, `scenes`), an
   empty `extra_cues.json` (`{}`), and the registration in `src/videos/index.ts` (one import, one
   entry in `VIDEOS`).
4. `colors.ts`: the meaning colours from "Visual language" as own names on the tokens of `C`; scenes
   use only these names.
5. Shared motifs under `motifs/`: everything that recurs in several scenes as one component with a
   clear interface. Report the interfaces to the second agent through the coordinating session.
6. Build `timing.json` with word times, from the workspace:
   `remotion/with-render-lock.sh python3 "<plugin>/scripts/video/build_timing.py" <key> --voiced`

## Layout that works

- Graphic on the left (up to about x 1290), on the right the fixed column `COLUMN` for
  `Bullets`/`Definition`/`Facts` from the kit, the page of the evidence small at the bullet. The same
  in every scene.
- A bullet appears on its cue (Write), older ones step back; at most 4 to 5 at once; short lines.
  Put the bullets' `at` phrases into `extra_cues.json`.
- Figures and signs large enough (figures from about 160 px high, labels from 30 px, also in a wide
  shot).
- First second of a scene not empty; nothing important appears only in the last 1.5 seconds; no
  second without a step or a calm intended movement; the camera works along.
- Recurring things look the same in every scene: they come from `motifs/`, not from rebuilds per scene.
- Text in the picture only what the storyboard has (bullets, labels, numbers, verbatim quotes in
  italic paper colour). No invented numbers, quotes or examples.
- Where a storyboard step does not look good as written, solve it better and name the deviation.
  Where the storyboard shows a caveat ("our reading", "untested", "from the text, not in Table 1",
  "may"), it stays in the picture.

## Working in pairs

- Create only **your** scene files and enter only **your** scenes in `video.ts` and
  `extra_cues.json`; read these files again right before every change.
- The kit (`src/kit/`) may only be **extended** (a new file, a new optional property), never changed
  in existing behaviour; other videos depend on it. Report real faults in the kit.
- **Every render, every stills run and every rebuild of `timing.json` goes through
  `remotion/with-render-lock.sh <command>`.** Stills instead of clips, never two runs in parallel, no
  Remotion Studio. The lock can be taken for up to 35 minutes (a full render of another video): keep
  building meanwhile and check in batches instead of waiting or bypassing the lock.
- Times only through the queries in `STYLE.md` (`T.turn`, `T.cue`), never fixed frames. If a cue is
  missing and `timing.json` should not be rebuilt, place relative to an existing one
  (`T.cue(i, '...') + s(1.2)`, the offset from `words.json`).
- Commit nothing, voice nothing, spend no money.

## Check

Stills of a scene, every 2 s at half size, and contact sheets from them:

```bash
cd remotion
./with-render-lock.sh node stills.mjs <key>-<scene_id> --every 2 --scale 0.5 --out <your scratch folder>
python3 "<plugin>/scripts/video/sheets.py" <your scratch folder> <your scratch folder>/sheets 3 3
```

Actually look at the image files: Is it clear at a glance what is shown? Does anything overlap,
stick or jump? Does a bullet run out of the picture? Does the step fit the spoken sentence? Fix until
you would show it to a critical viewer. Delete your stills folders when done and remove old bundles
as `STYLE.md` says. At the end `npx tsc --noEmit` clean (only name errors in other agents' files).

## Report

Per scene: done / with limitation, deviations from the storyboard, what you still do not like. Plus:
motifs created with their interface, additions to the kit, faults found, result of the type check.
Honest, without gloss.
