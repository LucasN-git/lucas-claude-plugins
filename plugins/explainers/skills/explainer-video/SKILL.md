---
name: explainer-video
description: Use when the user wants an animated explainer video of a paper or a lecture topic, or types /explainers:explainer-video
disable-model-invocation: true
---

# Explainer video

A paper (or a lecture topic: several slide PDFs) becomes an animated explainer video with one
narrator, voiced with ElevenLabs, built in Remotion, checked by a sound gate, a picture gate and an
independent final acceptance, and packaged as `video.mp4` + `poster.jpg` + `video.json`. The
coordinating session builds nothing itself: it sends agents, checks their results, gets the user's
approvals and reports. A run takes several hours with agents; say so at the start.

## Paths

- `<plugin>` is the root of this plugin: `${CLAUDE_PLUGIN_ROOT}` when the shell has it, else the
  base directory of this skill without its last two parts (`…/skills/explainer-video`). Shell
  variables do not survive between Bash calls: write the absolute path into every command.
- The workspace is `$EXPLAINERS_HOME`, else the current directory. Run every command from there.
  Everything for one source lives in `explainers/<key>/`, the Remotion project in `remotion/`.
- Missing workspace, `remotion/node_modules`, Python venv, Whisper models or ElevenLabs key: run
  `/explainers:explainers-setup` first. `python3 "<plugin>/scripts/doctor.py"` shows what is missing.
- `<plugin>/TOOLING.md` says what every script reads and writes. Read it only when a script fails
  or a file format is unclear.

## Defaults (ask once at the start)

State these defaults and ask the user (AskUserQuestion) whether to change any of them for this video:

- English, one narrator, 12 to 15 minutes, landscape 1920x1080 (fixed by the kit).
- Narrator: `video.voice` in `voices.json` (Alice, an ElevenLabs default voice). Any voice of the
  pairs in `voices.json` works by name (`--voice Max`); Voice Library voices must be added to the
  user's ElevenLabs account first. Tempo 1.1.
- The sound carries the content, the picture is a memory aid. 3Blue1Brown style as described in
  `remotion/STYLE.md` (binding for every scene).
- Content first, high information density; concepts may stand as bullets that run beside the graphic.
- Metaphors sparingly: only where a concept becomes easier to keep, at most one or two short images
  per video, each followed by the explicit mapping onto the source and where the image limps.
- Fidelity to the source beats catchiness.
- The last chapter: the source's takeaways, plus one or two sentences relating it to the user's own
  project if `explainers/<key>/context.md` or `explainers/context.md` exists.

A different length changes the budget: about 150 spoken words and 1,000 characters per minute;
12 to 15 minutes are 1,800 to 2,000 words and at most 12,900 characters. Pass the agreed values to
every brief.

## Who does what

- Every agent that writes, judges, builds or checks runs on **Opus**; search and inventory (which
  files are missing, what a log says) on **Sonnet**. Never Haiku. At most three agents at once.
- **Never two renders at once** (a full render uses most of 16 GB). Every render, stills and timing
  run goes through `remotion/with-render-lock.sh <command>`. `package.py` takes the lock itself and
  is never wrapped in it (it would wait for itself).
- No agent commits. No subagent voices with `--confirm` or uploads; both happen only in this
  session after the user's approval.
- Briefs live next to this file. Hand each agent the brief's text with the key, the agreed defaults
  and, for a course video, `course-variant.md`. To continue an agent with its context, use
  SendMessage; if that is not available, start a fresh agent with the brief, the earlier findings and
  the reply.

## Steps

Copy this list into your answer and tick it off:

```
- [ ] 0 Source and defaults   - [ ] 1 Script and storyboard   - [ ] 2 Fact check worked in and re-checked
- [ ] 3 check.py green        - [ ] 4 Voice-over (approval), sound gate without hard error
- [ ] 5 Scenes built          - [ ] 6 Acceptance, package, both gates without hard error
- [ ] 7 Final acceptance "free"   - [ ] 8 Upload (approval, optional)
```

**0. Source.** Pick a key (slug, `[a-z0-9][a-z0-9-]*`, e.g. `lee2019sleep`; the same key as a
podcast of the same paper). Then:

```bash
python3 "<plugin>/scripts/source.py" <key> <paper.pdf>                       # a paper
python3 "<plugin>/scripts/source.py" <key> <slides-folder or pdf pdf ...> --kind course --title "<topic>" --venue "<course>"
```

It joins the PDFs into `explainers/<key>/source.pdf` and extracts `text.txt` with page markers. A
scanned PDF without a text layer stops with a hint to run OCR. A paywalled paper: ask the user for the
PDF. For a course topic read `course-variant.md` now; it changes steps 1, 2, 5 and 7.

**1. Script and storyboard.** One Opus agent with `script-brief.md`. Result in
`explainers/<key>/video/`: `script.json`, `storyboard.json`, `storyboard.md`.

**2. Adversarial fact check.** A second Opus agent with `fact-check.md`; it changes nothing. Its
findings go to the script agent, which works them in and justifies every deviation. Its reply goes back
to the fact checker, which judges each finding "fixed", "not fixed" or "newly introduced" (section
"Re-check" there); open items go back to the script agent. Voicing starts only when no finding of the
levels "wrong" or "overstated" is open.

**3. Quote gate.** `python3 "<plugin>/scripts/video/check.py" <key>` checks every «quote» against the
source text and writes `check.json`. Run it after every script change; the voice-over refuses a script
without a fresh `check.json`. Known limit: the check compares letters and digits only, so square
brackets drop out; a "[the]" in the source counts as "the". Look at such spots in the PDF by hand.

**4. Voice-over.** Costs ElevenLabs characters, so only this way:

1. `python3 "<plugin>/scripts/podcast/voice.py" video <key> [--voice NAME] --dry-run` (free; shows
   turns, new characters, model multiplier, worst case and the remaining quota).
2. Ask the user (AskUserQuestion) to approve exactly that number, unless they already named a cap for
   this key that the number stays under.
3. In this session, never in a subagent: the same command with `--confirm <number>` instead of
   `--dry-run`.
4. `python3 "<plugin>/scripts/video/words.py" <key>` (local word times with faster-whisper, free).
5. Sound gate `python3 "<plugin>/scripts/video/audiocheck.py" <key>` (local, free, about 3 minutes):
   matches every turn against the script with two Whisper models, measures silence, dropouts,
   loudness and tempo, writes `audiocheck.json` and prints the listening list. A hard error (exit 1)
   blocks the next steps:
   - turn missing, script changed, `timing.json` or length mismatch → voice again or rebuild
     `build_timing.py`; delete nothing.
   - wording, number, negation, silence → first read both models' raw text (`turns[].heard`) and the
     spot itself. A real fault: delete that turn's WAV `explainers/_cache/<hash>.wav` (hash =
     `turns[].key` in `video/episode.json`) and voice again from 4.1, at most once per turn; if it
     fails again, the user decides.
   - package sound missing, old or out of sync → package again.

   If scenes exist already, a new voice-over is followed by `words.py`, `build_timing.py <key>
   --voiced` (through the lock), `package.py` and both gates.

At the defaults a video is 12,000 to 13,000 characters list value, usually billed lower; a rerun pays
only for turns without a WAV in the cache.

**5. Scenes** in `remotion/` after `STYLE.md`: two Opus agents per video, both with `scene-brief.md`.
The first sets up the video (section "Setup" there) and creates meaning colours and shared motifs;
only then do both build in parallel, the scenes split by `scene_id` into two contiguous halves. Then
`npx tsc --noEmit` clean.

**6. Acceptance and package.** One Opus agent with `acceptance.md`: checks the whole video on contact
sheets, fixes, then runs `package.py` (full render about 2 minutes per video minute, output in
`explainers/<key>/video/package/`) and both gates on the package. A hard error of a gate blocks the
next step.

**7. Final acceptance.** A fresh Opus agent that built or checked nothing on this video, with
`final-acceptance.md`. It changes nothing and rules **free**, **free with notes** or **blocked**.
Blocked goes with its reasons to the acceptance agent and afterwards to a new final acceptor. Only
"free" or "free with notes" may be uploaded or handed over.

**8. Upload (optional).** Without larvis-oss, the folder `explainers/<key>/video/package/` is the result:
`video.mp4` plays anywhere, `poster.jpg` is its cover. With a self-hosted larvis-oss
(github.com/LucasN-git/larvis-oss), upload only after the user approved it for this video, from their
larvis-oss checkout with `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` and `LARVIS_OWNER_ID` in its
`.env.local`:

```bash
node --env-file=.env.local scripts/videos/upload.mjs <workspace>/explainers/<key>/video/package --project <project-slug> --dry-run
```

then the same without `--dry-run`. `<project-slug>` names an existing larvis-oss project. A second upload
of the same key replaces the first; a podcast with the same key sits next to the video.

## Course/lecture variant

A lecture topic instead of a paper: several slide decks and supplements joined into one source
(`--kind course`), no verbatim quotes, every concept derived from the ground up, at least one fully
worked example per application, recomputed by a small program by both the script agent and the fact
checker, completeness against the course's learning objectives, no references to exams in sound or
picture, and a final acceptance that blocks only on factual errors, gates, placeholders and
unreadable explanations. `course-variant.md` holds the deviations from each brief; hand it to every
agent of a course video together with its brief.

## Typical fact-check findings

These kinds of finding came up again and again; a script avoids them from the start:

- Conjectures and research questions of the source told as findings.
- Percentages without a base (of what, how many respondents, self-report or measurement).
- The video's own reading or addition not audibly marked as such ("our reading", "from the text, not
  in the table").
- Limits named by the authors mixed with limits the video adds.
- Metaphors or images that claim more than the source (a loss of control shown as complete, "cracks"
  that close although nothing was evaluated).
- An idea attributed to "the participants" that came from a single person.

## Limits

- The sound gate checks the wording through speech recognition, not the sound: stress, melody and a
  wrong pronunciation that Whisper still recognises as the right word stay unchecked. Names Whisper
  does not know appear once on the listening list (spoken forms in `explainers/pronunciation.json`);
  whether they are right, only the user hears.
- The picture gate measures lines and motion, not meaning: whether a picture fits the sentence, text
  overlaps or is too small, and whether a scene looks good, the acceptance and final acceptance judge
  on stills. Whether a movement jerks or is too fast, only the user sees.
- The sound gate and word timing are built for English; another narration language needs changes to
  the tooling.
- A video does not replace reading the source.

## Report to the user

Per video: length, quotes (exact / layout), what the fact check found and how the re-check ended,
billed characters, package size, the final acceptance verdict with its notes, the package path (or
the larvis-oss link `/podcasts/<key>/video`, or: waiting for approval to upload), and the listening list
from `audiocheck.json` (time in the video, expected → heard) with the request to listen to those spots.
