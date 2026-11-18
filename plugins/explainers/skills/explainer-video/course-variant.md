# Course variant: explainer video of a lecture topic

Read this only for a course video (source prepared with `--kind course`). Hand it to every agent of
such a video together with its brief. Where this file says nothing, the briefs apply; where it says
something else, this file wins.

## What the video is for

The viewer has heard the lecture once and wants to understand the whole topic in one pass before
practising with flashcards and exercises. The video may move briskly but derives every concept from
the ground up. After watching, the viewer can explain the concept (what it is, why it exists, how it
works) and has seen it applied step by step in a worked example.

Standard: everything must be factually right, and the picture must be clear on the whole. Small
visual weaknesses are acceptable; pace beats polish.

## No exam references in the video

A video explains the material and mentions no exam: narration and picture contain no words such as
"exam", "exam task", "part a", "points", no exam year, no task number, no exam tips ("exams ask
for ..."). An example is "a worked example", not "an exam-style task"; its steps are "step one" or
named after what they do. Common mistakes may appear as "common mistakes" when they sharpen
understanding. Past exams, if the user provides them, stay a silent source: they help decide which
examples a video works through and appear only in `explainers/<key>/video/sources.md` and in the
storyboard's `source` field, never in the video. An exam the user keeps unseen for a final rehearsal
is not used at all: the video may know its task types but shows none of its functions, numbers or
sub-tasks. What stands on the slides (laws, identities, tables, procedures) still belongs in the video.

## Sources

- **The course's slides and supplements are authoritative**, also for spelling, notation and terms.
  Where the course departs from a common convention, the course wins; the video may mention the other
  notation once.
- General knowledge of the field may fill in where the slides are thin. It must be right and must not
  contradict the course.
- `source.json` `parts` lists which PDF sits on which pages of `source.pdf`; the script agent also
  writes `explainers/<key>/video/sources.md` with that list, the past exams it looked at, and a
  section "Not in the video" (see below). Past exams do not go into `source.pdf`; they are read
  directly.

## Script and storyboard (deviates from `script-brief.md`)

- One narrator, every turn `speaker` `"A"`. Length by material: 1,200 to 2,300 words (8 to 15
  minutes), at most 12,900 characters. The coordinating session names a target per video;
  completeness (below) beats the target, the character cap stays. 5 to 8 chapters, about one scene per
  45 seconds.
- Structure: (1) what the topic is for and where it sits in the larger system, (2) the concepts in
  order, each derived instead of asserted, (3) a fully worked example, built up step by step in the
  picture, (4) common mistakes that sharpen understanding, (5) key points. The first turn names the
  course and the topic. A chapter on the user's own project is dropped.
- If a video covers several applications (for example a formula and a data table), each gets its
  own worked example.
- No verbatim quotes in «...». `check.py` still runs and must pass, because the voice-over requires its
  `check.json`.
- Every example is computed in the script **completely and verifiably**: all inputs named, every
  intermediate step, the result. The script agent also recomputes each example with a small program
  (a derivation, a worked calculation, a table, an algorithm trace, ...) and
  stores program and output under `explainers/<key>/video/recompute/`.
- In the storyboard, `on_screen_text` of every computation picture lists every number and table cell
  that appears. `source` names the page in `source.pdf` or `"own example"`.
- **Completeness against learning objectives.** The script agent reads the learning objectives on the
  slides (and the user's flashcards for the topic, if provided) and makes sure each one can be answered
  from the video. What it leaves out on purpose (tool handling, organisational matters, outlooks
  marked beyond the course) it lists in `sources.md` under "Not in the video".
- Metaphors still sparing; with this kind of material the circuit, the table or the timeline usually
  carries the explanation itself.

## Fact check (deviates from `fact-check.md`)

Checked against `source.pdf` and its text, against past exams if provided (task form only), and
against the subject itself. Additional duties:

- Recompute every worked example independently, with your own program and without reusing the script
  agent's recomputation. Every differing cell is a finding "wrong".
- Check every definition, rule and name against the slides. What contradicts the slides is "wrong";
  what is right but named differently than in the course is "imprecise".
- Check whether the example hits the kind of application the course practises.
- Every exam reference in narration or picture is a finding "imprecise".
- The questions about a paper's conjectures, samples and attributions do not apply.

Voicing starts only when no finding "wrong" or "overstated" is open.

## Scenes, acceptance, package

- `scene-brief.md` and `STYLE.md` apply unchanged. Worked examples appear as tables, circuits,
  timelines and memory pictures that build up; every number in the picture comes from the storyboard.
- Camera moves sparingly and only when every text afterwards stands fully in the picture.
- Set `title` and `venue` in `source.json` (`source.py <key> --meta-only --title "<topic>" --venue
  "<course>"`), or `title`, `subtitle` (`<course> · <topic>`) and `description` in
  `explainers/<key>/video/package.json`, because a course video has no bibliographic entry.

## Final acceptance (deviates from `final-acceptance.md`)

Only these block: a gate with exit 1, a factual error in sound or picture (also a wrong number or
table cell; computation pictures are checked against the recomputation), a placeholder, and text or
graphics so cut, covered or small that an explanation can no longer be followed. Everything else, also
a briefly cut label, unused area or short dead air, is a note and does not hold the video up. The
criteria about a paper's caveats do not apply.
