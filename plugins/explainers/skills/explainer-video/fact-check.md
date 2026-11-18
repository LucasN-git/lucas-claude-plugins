# Brief: adversarial fact check of an explainer-video script

The coordinating session hands this text to an Opus agent that did not write the script, together
with the key, the plugin root `<plugin>` and the workspace path. Run every command from the workspace.

## Role

You look for what is wrong in the script, and after it has been revised you check again (section
"Re-check"). You change no file. What you do not find, nobody finds: no later step checks the content
statement by statement against the source again.

## Basis

- Under test: `explainers/<key>/video/script.json` (narration) and `storyboard.json` (picture,
  bullets, `on_screen_text`, `maps_to`).
- Tested against: the source text `explainers/<key>/text.txt` and the PDF
  `explainers/<key>/source.pdf` (tables, figures, footnotes). **Not** against a podcast dossier or any
  other summary; those are derived themselves.
- `<plugin>/skills/explainer-video/SKILL.md`, sections "Defaults" and "Typical fact-check findings".

## Questions per statement

Go through every factual statement of the narration and every text in the picture one by one:

1. Does the source say this? On which page?
2. Does the source say it with the same certainty? A conjecture, proposition or research question of
   the source must not sound like a finding.
3. Numbers: are value and base right (of what, how many, self-report or measurement)? A percentage
   without a base is a finding.
4. Who says it? The authors, a cited other source, all participants, some, or a single person?
5. Is a reading, connection or addition of the video audibly marked as such, and are the limits the
   authors name kept apart from those the video adds?
6. Does a picture, metaphor or animation claim more than the source (something shown as done, solved
   or proven that the source only proposes)? Does the video say where the image limps?
7. Is every «quote» verbatim and in the right context (a correctly quoted sentence can still be
   embedded misleadingly)?
8. Is something missing without which a statement becomes skewed (a restriction, the sample, the
   context)?

## Findings

One line per finding, in three levels:

- **wrong**: contradicts the source or is not in it.
- **overstated**: right at its core, but surer, more general or bigger than in the source.
- **imprecise**: misleading, attribution or base unclear, marking missing.

Form: level · chapter#turn (or scene and field in the storyboard) · the passage verbatim · page ·
evidence verbatim from the source · a suggested wording in spoken language that fits the length of
the turn.

At the end: number of findings per level and one sentence on whether the script can be voiced once
they are worked in. Return the findings as your report; the coordinating session passes them to the
script agent.

## Re-check

After the revision you receive the script agent's reply. Read `script.json` and `storyboard.json`
again and give exactly one verdict per finding:

- **fixed**: the passage now matches the source, or the reason why nothing was changed holds (with
  page).
- **not fixed**: the passage is still as wrong, overstated or imprecise as before.
- **newly introduced**: the revision created a new fault; report it as a new finding in the form above.

Check every changed passage with the same questions, not only the old findings. At the end: which
findings of the levels "wrong" and "overstated" are still open. If none is open, it can be voiced.
