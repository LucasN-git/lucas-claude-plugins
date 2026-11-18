---
name: podcast
description: Use when the user wants a study podcast (two voices) of a paper, or types /explainers:podcast
disable-model-invocation: true
---

# Paper podcast

Turns one paper (PDF) into a two-voice podcast episode that presents the paper precisely and close to
its wording: A presents, B examines. Chapters orientation, problem, concepts, method, findings and
assessment stay neutral; only the last chapter, takeaways, relates the paper to the user's own project.
Every verbatim quote is checked against the PDF without a model. The text stages run through `claude
-p` on the user's Claude subscription; the voice-over is a separate, paid ElevenLabs step that never
runs without the user's approval of the exact character count.

## Paths

- `<plugin>` is the root of this plugin: `${CLAUDE_PLUGIN_ROOT}` when the shell has it, else the
  base directory of this skill without its last two parts (`…/skills/podcast`). Shell variables do
  not survive between Bash calls: write the absolute path into every command.
- The workspace is `$EXPLAINERS_HOME`, else the current directory. Run every command from there.
  Results land in `explainers/<key>/podcast/`.
- Nothing set up yet (no `explainers/` folder, `doctor.py` reports a missing item): run
  `/explainers:explainers-setup` first.
- The pipeline's rules are in the docstring of `<plugin>/scripts/podcast/podcast.py`; the prompts in
  `<plugin>/scripts/podcast/prompts/` decide what the episode sounds like. Read them only when the
  user wants to change the episode's style.

## Inputs

- A key: a slug for the paper, `[a-z0-9][a-z0-9-]*`, e.g. `lee2019sleep` (author, year, first
  title word). Use the same key for a video of the same paper.
- The PDF. A paywalled paper: ask the user for the file. A scanned PDF without a text layer stops at
  extraction with a hint to run OCR (for example `ocrmypdf`).
- Optional, in the workspace: `explainers/context.md` (or `explainers/<key>/context.md`, which wins)
  with a few paragraphs on the user's own project, read only by the takeaways chapter; without it the
  takeaways stay general. `explainers/listener.md` overrides the listener profile (depth, prior
  knowledge). Offer to write `context.md` with the user if neither exists.

## Run

Start it in the background (one paper takes 20 to 40 minutes, roughly 8 to 12 model calls that count
against the subscription's usage limits):

```bash
python3 "<plugin>/scripts/podcast/podcast.py" <key> --pdf <paper.pdf> [--minutes N]
```

- Without `--minutes` the length follows the page count (15, 22 or 28 minutes).
- Once the source exists, drop `--pdf`. Replacing the PDF goes through
  `python3 "<plugin>/scripts/source.py" <key> <new.pdf> --force`, then `podcast.py <key> --from dossier`.
- `--from script` rewrites the episode from the existing dossier (after a prompt or context change);
  `--from takeaways` redoes only the last chapter; `--from refine` only re-reviews and re-checks.
- Several papers: one background process each, at most three at a time.
- The run stops after one failed retry of a model call; the logs are in
  `explainers/<key>/podcast/logs/`. "claude: command not found" or a login error: the `claude` CLI
  must be on the PATH and logged in with a Claude subscription.

What happens in `refine`: every «quote» is checked against the PDF text; a second model call reviews
the script against the paper (overstatement, drifting terms, filler, context leaking into the neutral
chapters; chapters 1 to 6 and takeaways reviewed separately); up to two revision rounds follow
automatically while a `must` issue or a quote problem remains.

## Report

Read `explainers/<key>/podcast/script.md` and report per paper: length in minutes, quote check counts
(exact / layout / missing), open review points (must / should), status (ready or blocked) and the path
to `script.md`. A blocked script lists its reasons at the end of `script.md`; name them, do not fix
them silently. Offer the voice-over as the next step; do not start it.

## Voice-over (only when the user asks for it for this key)

`voice.py` turns a ready script into `episode.mp3` with one chapter mark per chapter plus
`episode.json`. It refuses a blocked script or one changed after its check. Never part of a script
run; a subagent may run `--dry-run`, never `--confirm`.

1. `python3 "<plugin>/scripts/podcast/voice.py" episode <key> --dry-run` shows turns, new characters,
   the model multiplier, the worst case and the remaining quota. It costs nothing.
2. Ask the user (AskUserQuestion) with exactly that number, unless they already named a cap for this
   key that the number stays under. A podcast is roughly 15,000 to 28,000 characters; turns already in
   the cache cost nothing.
3. On their yes, in this session: the same command with `--confirm <number>` instead of `--dry-run`.
   A different number aborts; that is intended.
4. Report length, chapter count and the path; `ffprobe -v error -show_chapters
   explainers/<key>/podcast/episode.mp3` confirms the marks.

Voices: the pair and tempo in `voices.json` (default Alice and Eric, ElevenLabs default voices, tempo
1.1). `--pair chris-juniper` or `--pair max-eryn` use Voice Library voices that must be added to the
user's ElevenLabs account first. To compare pairs, `probe` instead of `episode` voices the same two
turns with every pair at every probe tempo into `podcast/voice-probe/`, with the same dry-run and
confirmation flow. A pair whose voices are not in the account's My Voices is skipped with a warning
(on a fresh account that leaves only alice-eric); `--pair a,b` limits the probe to named pairs. The user's own voices: copy `<plugin>/scripts/podcast/voices.json` to
`explainers/voices.json` and change the `voice_id` values. Names that come out wrong: add a rule to
`explainers/pronunciation.json` (format of `<plugin>/scripts/podcast/pronunciation.json`); it
re-bills only the turns that contain the word.

## Listening and sharing

Without larvis-oss, `episode.mp3` plays in any player that shows ID3 chapters. With a self-hosted larvis-oss
(github.com/LucasN-git/larvis-oss), upload only after the user approved it, from their larvis-oss checkout
(`.env.local` with `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `LARVIS_OWNER_ID`):

```bash
node --env-file=.env.local scripts/podcasts/upload.mjs <workspace>/explainers/<key>/podcast --project <project-slug> --dry-run
```

then the same without `--dry-run`. The upload also builds a share video (needs ffmpeg and Chrome;
`--no-share-video` skips it). An explainer video of the same paper: `/explainers:explainer-video`.

A script or episode does not replace reading the paper.
