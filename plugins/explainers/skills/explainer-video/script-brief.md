# Brief: script and storyboard of an explainer video

The coordinating session hands this text to an Opus agent together with the key, the plugin root
`<plugin>`, the workspace path and the agreed defaults (length, narrator, audience, metaphor budget).
Run every command from the workspace.

## Goal

For the source `<key>` you write the script of an explainer video with one narrator and the
storyboard from which other agents build the scenes in Remotion. The sound carries the content; the
picture is a memory aid. Fidelity to the source beats catchiness.

## Read first

1. `<plugin>/skills/explainer-video/SKILL.md`, sections "Defaults" and "Typical fact-check findings".
   Both apply to your script, with the values the coordinating session passed to you.
2. The source: `explainers/<key>/source.pdf` and its text `explainers/<key>/text.txt` (page markers
   `=== PDF PAGE n ===`). Every statement in the script comes from the source itself, not from a
   podcast dossier or summary of it; those may serve for orientation only.
3. `remotion/STYLE.md` (what the picture can do: two worlds, meaning colours, bullet column).
4. The format examples `remotion/src/videos/example/script.json` and `storyboard.json`.
5. For the last chapter, if present: `explainers/<key>/context.md`, else `explainers/context.md` (the
   user's own project).

## script.json

```json
{"chapters": [{"id": "problem", "title": "The problem", "turns": [{"speaker": "A", "text": "..."}]}]}
```

- One narrator, every turn `speaker` `"A"`. At the default length: 1,800 to 2,000 words, at most
  12,900 characters of spoken text, 28 to 36 turns, 6 to 8 chapters (scale with the agreed length:
  about 150 words and 1,000 characters per minute). The first turn names authors, year, title and
  venue of the source.
- Verbatim quotes stand in «...», word for word from the source, at least five words long; an
  ellipsis "..." leaves at least four words on each side. Quotes sparing and load-bearing.
- Written as spoken: numbers and years spelled out ("twenty twenty-one", "fourteen interviews"), no
  brackets, no footnotes. Your report lists abbreviations and names with uncertain pronunciation;
  their spoken form goes into `explainers/pronunciation.json` (format of
  `<plugin>/scripts/podcast/pronunciation.json`; the coordinating session decides).
- At most one or two short images or metaphors in the whole video, each followed by the explicit
  mapping onto the source and the point where the image limps.
- Your own reading, additions and connections not in the source are audibly marked as such.
- The last chapter brings the source's takeaways. With a context file, add one or two sentences on
  what it means for the user's project, from a researcher's perspective and claiming no more than the
  source supports; without one, end with the takeaways.

## storyboard.json

A list with one entry per turn; `turn` counts from 0 within each chapter:

```json
{"chapter": "problem", "turn": 1, "scene_id": "s02-overload", "kind": "diagram",
 "visual": "what is visible, which world, motifs, colours as meaning",
 "animation": [{"at": "verbatim phrase from the turn", "do": "what happens at this moment"}],
 "bullets": [{"at": "verbatim phrase from the turn", "text": "2 to 6 words"}],
 "on_screen_text": ["every text that stands in the picture"], "source": ["p. 9"], "maps_to": {}}
```

- `scene_id` `s<nn>-<name>`; a scene covers one or more consecutive turns, about 16 to 18 scenes per
  video at the default length. A scene must not be interrupted and continued later.
- `kind`: `title`, `diagram`, `process`, `comparison`, `table-build`, `quote`, `mapping`,
  `metaphor-story`, `recap`. `mapping` carries the mapping image → source in `maps_to`, including the
  parts that do not fit.
- Every `at` (in `animation` and `bullets`) is a verbatim phrase that occurs exactly once in the text
  of exactly this turn; otherwise building `timing.json` fails.
- Bullets only from this turn's narration, verbatim or tightly condensed. Caveats ("our reading",
  "untested", "self-report") also stand in the picture.

## storyboard.md

The readable version for the user and the scene builders. First "Visual language": which world
applies, this video's meaning colours as a table (meaning, token from `STYLE.md`, manim colour, short
name for `colors.ts`, examples) and the recurring motifs (M1, M2, ...) with their look and the scenes
they appear in. Then per scene the turns with narration, picture, animation steps, bullets and source
pages.

## Check and report

`python3 "<plugin>/scripts/video/check.py" <key>` must pass (every quote found). After the fact check
you receive its findings: work each one in or justify why not, update the storyboard and
`storyboard.md` with it, and run `check.py` again. `python3 "<plugin>/scripts/video/build_timing.py"
<key>` (estimate, no voice-over needed) shows whether every `at` phrase is found. Report: words,
characters, turns, chapters, scenes, quotes, uncertain pronunciations, and for each fact-check finding
what you changed. Commit nothing, voice nothing.
