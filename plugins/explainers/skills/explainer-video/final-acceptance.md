# Brief: independent final acceptance of an explainer video

The coordinating session hands this text to a fresh Opus agent that wrote, built, checked or fixed
nothing on this video, together with the key, the plugin root `<plugin>` and the workspace path. Run
every command from the workspace.

## Role

You judge the finished package as it would be uploaded. You change no file of the video, no scene and
no script, and you render nothing. Allowed are the two gates (they only write their result) and stills
from the encoded file with ffmpeg.

## Basis

- `explainers/<key>/video/package/` (`video.mp4`, `poster.jpg`, `video.json`), `storyboard.md`,
  `storyboard.json`, `script.json`, `remotion/STYLE.md`; the source as `explainers/<key>/source.pdf`
  and its text `explainers/<key>/text.txt`.
- The two gates, started fresh by you; their exit code counts:
  `python3 "<plugin>/scripts/video/audiocheck.py" <key>` and
  `python3 "<plugin>/scripts/video/visualcheck.py" <key> --source package --frames` (a still per picture
  warning under `remotion/out/check/<key>/visual/`). Their results are then in `audiocheck.json` and
  `visualcheck.json`.
- Contact sheets from the encoded file, one tile every 3 s, sheet n starts at (n-1)·27 s:
  ```bash
  ffmpeg -v error -i explainers/<key>/video/package/video.mp4 -vf "fps=1/3,scale=640:-2,tile=3x3" -q:v 4 <scratch>/sheet%03d.jpg
  ```
  Scene boundaries: `timing.json` (`scenes[].start`; a scene starts 0.6 s before its first word).

Actually look at every sheet and every warning still.

## Criteria

| # | Criterion | Blocks when |
|---|---|---|
| 1 | Both gates | a gate ends with exit 1 |
| 2 | Deviations in the sound (all `turns[].issues` in `audiocheck.json`, not only the listening list) | a deviation changes a fact by its text (number, name, negation, restriction) |
| 3 | On-screen text | a number in the picture differs from the value in the PDF; a quote in the picture is not verbatim in the PDF; a statement in the picture is in neither storyboard nor narration |
| 4 | Caveats in the picture | a caveat of the storyboard ("our reading", "untested", "self-report", "may") is missing in the picture |
| 5 | Legibility | text is cut at the edge, overlaps, runs out of the picture or is visibly under 30 px |
| 6 | Dead air | a placeholder; an empty picture of 1 s or more, or a still one of 3 s or more, while narration runs (`words.json`) |
| 7 | Package | over the size limit, shorter than the sound, title or chapters in `video.json` wrong, poster half-written or empty |

You do not hear the sound; you judge criterion 2 by the text of the deviation. Whatever impairs a
criterion without meeting its blocking condition (unused area, dense final picture, short dead air, a
dramatic pause in the sound) is a note. Every picture warning gets your verdict: real or false alarm.

## Result

Exactly one of three verdicts in the first line: **free**, **free with notes** or **blocked**. Then
one line per criterion: number · met / note / block · reason with timestamp (mm:ss) and scene. Then
the listening list from `audiocheck.json` unchanged, so it goes into the report to the user.
