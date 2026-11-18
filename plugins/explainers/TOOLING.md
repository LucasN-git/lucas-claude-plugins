# explainers: tooling reference

This file describes the scripts and the Remotion template of the `explainers` plugin: what each one
reads and writes, how they hang together, and what they promise. It is written for whoever writes the
skills on top of them and for maintainers. The skills tell Claude *when* to run what; this file says
*what* each step does.

## The two products

- **Paper podcast**: a two-voice episode (A presents, B examines) about one paper, close to the
  paper's wording, every verbatim quote checked against the PDF, voiced with ElevenLabs. Output:
  `episode.mp3` with ID3 chapters plus `episode.json`.
- **Explainer video**: a one-narrator animated video (Remotion, 1920x1080, 30 fps) about a paper or
  a lecture topic (the course variant: several slide PDFs joined into one source), voiced with
  ElevenLabs, timed to the word with local Whisper, checked by a sound gate and a picture gate, and
  packaged for upload (`package/video.mp4`, `poster.jpg`, `video.json`).

Writing the scripts, storyboards and scenes is model work that the skills direct; the tooling below
does everything deterministic around it: extraction, quote checks, the podcast's text stages (through
`claude -p`), voicing with a cost guard, timing, gates, packaging.

## Workspace

Everything a run produces lives in a **workspace**: the folder named by `EXPLAINERS_HOME`, else the
current directory (where the user runs Claude). The plugin itself is never written to.

```
<workspace>/
  explainers/
    _cache/                  voice cache: <hash>.wav + <hash>.json per spoken turn (shared by all keys);
                             .lock while a voice run is going
    voices.json              optional override of scripts/podcast/voices.json (replaces it)
    pronunciation.json       optional extra rules (merged into scripts/podcast/pronunciation.json; wins per text)
    listener.md              optional override of scripts/podcast/listener.md (podcast depth)
    context.md               optional: the user's own project, for the podcast's takeaways chapter
    <key>/                   one source = one key (slug: [a-z0-9][a-z0-9-]*)
      source.pdf             the source as one PDF
      source.json            metadata (below)
      text.txt               pdftotext -raw, "=== PDF PAGE n ===" markers (goes to the model, used by checks)
      text.alt.txt           pdftotext default mode (second chance for the quote check only)
      context.md             optional per-key context for the takeaways chapter (wins over explainers/context.md)
      podcast/
        dossier.json  script.draft.json  takeaways.json  script.json  check.json  script.md
        logs/                stdout/stderr of every claude -p call
        voice-probe/         <pair>_tempo-<t>.mp3 from voice.py probe
        episode.mp3  episode.json
      video/
        script.json          written by the script agent (skill), one narrator
        storyboard.json      written by the script agent (skill); storyboard.md is the human version
        check.json           check.py
        episode.mp3  episode.json   voice.py video
        words.json           words.py
        timing.json          build_timing.py
        audiocheck.json      audiocheck.py   (audiocheck_ok.json: optional confirmed artefacts)
        visualcheck.json     visualcheck.py
        package.json         optional package settings (poster, title, subtitle, description, encode)
        package/             package.py: video.mp4, poster.jpg, video.json
  remotion/                  copy of the plugin's template/remotion (doctor.py --init), then npm install
    src/kit/                 the animation kit (shared by all videos)
    src/videos/index.ts      list of videos (VIDEOS); one import + entry per video
    src/videos/<key>/        video.ts (VideoDef: id, timing, scenes, audio), scenes/, motifs/, colors.ts,
                             extra_cues.json
    public/audio/<key>       symlink -> ../../../explainers/<key>/video (narration for the render)
    out/                     renders, stills, check frames
```

`source.json`:

```json
{"key": "lee2019sleep", "kind": "paper", "title": "", "authors": "Min Lee; Sara Park",
 "year": "2019", "venue": "Journal of Examples", "description": "", "subtitle": "(optional)",
 "parts": [{"file": "paper.pdf", "pages": [1, 18]}]}
```

`kind` is `paper` or `course`. For a paper, title/authors/year/venue may stay empty: the podcast
dossier finds them and every consumer falls back to `podcast/dossier.json` → `bibliographic`. A course
video must set `title` (and usually `venue` = course name). `parts` lists the joined PDFs with their
page range in `source.pdf`, so a page marker in `text.txt` can be traced back to the original slides.

## Environment

| Variable | Meaning |
|---|---|
| `EXPLAINERS_HOME` | workspace root (default: current directory) |
| `ELEVENLABS_API_KEY` | ElevenLabs key; else `~/.config/explainers/.env` (line `ELEVENLABS_API_KEY=...`), else macOS keychain service `elevenlabs-api-key` |
| `EXPLAINERS_PYTHON` | Python with faster-whisper + numpy (default `~/.local/share/explainers/venv/bin/python`); words.py, audiocheck.py and visualcheck.py re-execute themselves with it |
| `EXPLAINERS_RENDER_LOCK` | path of the render lock directory (default `${TMPDIR:-/tmp}/explainers-render.lock`) |
| `CLAUDE_PLUGIN_ROOT` | set by Claude Code; scripts are called as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/..."` |

The key is read only by `common.py`, only ever placed in a request header, and never printed,
logged or written. Error messages that mention setup point to `/explainers:explainers-setup`
(**the setup skill must have exactly this name**, or `common.SETUP_HINT` has to change).

## Dependencies

- Python >= 3.10, standard library only for every script except words.py, audiocheck.py,
  visualcheck.py, which need `scripts/requirements.txt` (`faster-whisper==1.2.1`, `numpy>=1.26,<3`)
  in the explainers Python.
- Whisper models `small.en` and `small` in the local Hugging Face cache; nothing downloads them
  implicitly. `doctor.py --fetch-whisper` downloads both once (free).
- poppler (`pdftotext`, `pdfinfo`, `pdfunite`), ffmpeg + ffprobe with `libmp3lame` and `libx264`,
  Node.js >= 20 with npm/npx (Remotion 4.0.529), the `claude` CLI logged in with a Claude
  subscription. Chrome is optional (only the larvis-oss share video of a podcast upload needs it; Remotion
  fetches its own headless browser).
- No OCR: a PDF without a text layer stops at extraction with a hint to run OCR first (e.g. ocrmypdf).

## Scripts

All paths below are relative to the workspace. Every script prints `--help`.

### `scripts/common.py` (library)

Workspace paths (`workspace()`, `item_dir`, `podcast_dir`, `video_dir`, `cache_dir`, `remotion_dir`,
`config_file` for overrides), key slug validation, `source_meta`, `bib_fields`/`authors_short`, the
key lookup (`key_source`, `api_key`), the read-only ElevenLabs GET (`eleven_get`), and the venv
re-exec (`venv_python`, `reexec_in_venv`, `help_only`). Standard library only.

### `scripts/doctor.py`

```
python3 doctor.py [--quota] [--init] [--fetch-whisper]
```

Checklist with a fix line per missing item: Python version, explainers Python and its imports,
Whisper models in the cache, ffmpeg/ffprobe and their encoders, poppler, node >= 20 and npx,
`claude --version` (login is not checked; no model call), ElevenLabs key presence and where it was
found (never the key), Chrome (optional), workspace layout and overrides. `--quota` adds one free
`GET /v1/user/subscription` (plan, used/left characters, reset date). `--init` creates `explainers/`
and `explainers/_cache/` and copies `template/remotion` to `remotion/` if missing (no npm install; the
fix line says `cd remotion && npm install`). Exit 1 if a required item is missing.

### `scripts/source.py`

```
python3 source.py <key> <pdf | folder | pdf pdf ...> [--title T] [--authors A] [--year Y] [--venue V]
                  [--description D] [--kind paper|course] [--bib FILE [--bibkey K]] [--force]
python3 source.py <key> --meta-only [--title ...]
```

Writes `explainers/<key>/source.pdf` (one PDF copied; a folder's `*.pdf` in name order or several
PDFs in the given order joined with pdfunite), `source.json` (merged: command line and `--bib` win,
the rest is kept), `text.txt` and `text.alt.txt`. Passing the identical PDF again keeps everything;
another input needs `--force` (which re-extracts, so every check built on the text must run again).
Stops on a text layer under 100 characters per page. No model, no network.

### `scripts/podcast/podcast.py` (text stages, `claude -p`)

```
python3 podcast.py <key> [--pdf FILE|FOLDER ...] [--minutes N] [--from STAGE] [--model opus|sonnet]
                   [--context FILE]
```

Stages `extract → dossier → script → takeaways → refine`, then `script.md`. A stage runs when its file
is missing, when `--from` names it or an earlier one, or when an earlier stage ran in this call.
Outputs in `explainers/<key>/podcast/` (text in `explainers/<key>/`): `dossier.json` (every point with
quote, page and `quote_status` from quotes.py), `script.draft.json` (chapters orientation, problem,
concepts, method, findings, assessment), `takeaways.json` (chapter takeaways), `script.json`
(`{"chapters":[{id,title,turns:[{speaker:"A"|"B",text}]}]}`), `check.json` (`rounds`, `blocked`,
`words`, `minutes_estimate`), `script.md` (readable, with status). Target length by page count
(15/22/28 min) unless `--minutes`.

- The takeaways chapter is the only one that sees the user's context (`--context`, else
  `explainers/<key>/context.md`, else `explainers/context.md`, prompt `takeaways.md`). Without any
  context it writes general takeaways (prompt `takeaways-general.md`). Chapters 1-6 are reviewed and
  revised in calls that never see the takeaways chapter.
- Model calls: `claude -p --model <m> --setting-sources "" --tools "" --strict-mcp-config
  --no-session-persistence --output-format json --json-schema ... --system-prompt ...` in an empty temp
  directory, with `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`,
  `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY` removed and CLAUDE.md files and auto-memory disabled, so it
  runs on the user's subscription, never the paid API. One retry per call; then the run stops. A full
  run is roughly 8-12 calls.
- `--pdf` runs `source.prepare` first (no `--force` here; replacing a source goes through source.py).
- Prompts live in `scripts/podcast/prompts/` (system, dossier, script, review, revise, takeaways,
  takeaways-general). The review issue type for context leaking into neutral chapters is `context_bias`.

### `scripts/podcast/quotes.py` (library)

Deterministic quote check: `find(quote, Source)` → `exact` (contiguous after normalising), `layout`
(same words in order, split only at line ends across interleaved column lines, at most 60 words apart),
or `missing` (anything else, or under 5 words, or an ellipsis fragment under 4 words). Pages are PDF
page indices from the markers, not printed page numbers.

### `scripts/podcast/voice.py` (ElevenLabs, the paid step)

```
python3 voice.py probe   <key> [--pair A,B] [--dry-run] [--confirm N]
python3 voice.py episode <key> [--pair NAME] [--tempo T] [--dry-run] [--confirm N]
python3 voice.py video   <key> [--voice NAME] [--tempo T] [--dry-run] [--confirm N]
```

- Gate: refuses a script without `check.json`, with `blocked` not `false`, or with a `script.json`
  newer than `check.json` (podcast: from podcast.py; video: from check.py).
- Cost guard: lists distinct turns, cached, new, characters, model
  multiplier, worst case with neighbour context, used/limit/left quota and reset date (free GETs
  `/v1/user/subscription`, `/v1/models`, `/v1/voices/<id>`). Stops if the worst case does not fit the
  quota or a voice is not in the account. `--dry-run` stops there and prints the number to approve.
  A real run needs `--confirm N` with N equal to the shown cost (or typing it in a terminal); without
  a TTY and without `--confirm` nothing is generated. Fully cached runs cost nothing, need no
  confirmation and do not even look up the key. No retries; an HTTP error stops the run; the run stops
  after any turn whose billed characters (`x-character-count`) are missing or exceed its text. One
  voice run at a time (`explainers/_cache/.lock`).
  **Rule for the skills:** `--dry-run` may run anywhere (also in a subagent); `--confirm` only in the
  main session, after the user approved that exact number for that key.
- Synthesis: one request per turn, `eleven_v4`, `pcm_24000`, `previous_text`/`next_text` capped at
  300/150 characters, seed from the cache hash, spoken form after `pronunciation.json` (plugin rules +
  workspace rules) and punctuation clean-up. Cache key = hash of spoken text, voice, model, voice
  settings, format, language (not tempo, pauses or context).
- Assembly: exact pauses (`pause_s`), one MP3 encode with `atempo`, loudnorm -16 LUFS, 64 kbit/s,
  ID3 chapters (episode/video).
- Outputs: `podcast/voice-probe/<pair>_tempo-<t>.mp3`; `podcast/episode.mp3` + `episode.json`;
  `video/episode.mp3` + `episode.json`.
- Voices: `voices.json` (`model`, `voice_settings`, `pause_s`, `episode.pair/tempo`, `video.voice`,
  `probe`, `pairs`). Shipped pairs: alice-eric (ElevenLabs default voices, work in every account),
  chris-juniper and max-eryn (public Voice Library voices; must be added to "My Voices" first). Default
  video narrator: Alice. `probe` skips (with a warning) every pair whose voices are not in the account,
  also in a dry run; `--pair A,B` restricts it to named pairs.

`episode.json` (input of the larvis-oss podcast upload, and of words.py/audiocheck.py/build_timing.py):

```json
{"key": "<key>", "slug": "<key>", "bibkey": "<key>", "file": "episode.mp3", "title": "...", "subtitle": "Lee & Park 2019 · Venue",
 "description": "...", "pair": "alice-eric" | "voice": "Alice",
 "voices": {"A": {"name", "role", "voice_id"}, "B": {...}},
 "model", "voice_settings", "tempo", "pause_s", "characters_spoken", "created",
 "seconds": 812.4,
 "chapters": [{"id", "title", "start", "end"}],
 "turns": [{"chapter", "turn", "speaker", "key", "start", "seconds"}]}
```

Times are seconds of the finished MP3 (tempo applied). `turns[].key` is the cache hash of the turn.

### `scripts/video/check.py`

```
python3 check.py <key>
```

Quote gate for `video/script.json` (one narrator, every turn `speaker: "A"`): every «…» span through
quotes.py against `text.txt`/`text.alt.txt` (extracted from `source.pdf` if missing), unbalanced marks
and other speakers fail. Pass: `video/check.json` `{"blocked": false, "words", "minutes_estimate",
"quote_check"}`. Fail: removes check.json, lists problems, exit 1. A script without quotes (course
videos) passes; it still needs this gate because voice.py requires check.json.

### `scripts/video/words.py`

```
python3 words.py <key> [--model small.en]
```

After `voice.py video`. Transcribes every turn WAV from the cache with faster-whisper (local, free),
aligns recognised words to the script tokens, snaps boundaries to measured pauses. Refuses if the
script is no longer the voiced one (cache hashes differ). Output `video/words.json`:
`{"key", "bibkey", "model", "tempo", "turns": [{"chapter", "turn", "key", "start", "end", "matched",
"words": [{"word", "start", "end", "matched"}]}]}` (seconds of the finished episode).

### `scripts/video/build_timing.py`

```
python3 build_timing.py <key>              estimate (150 wpm, 0.4 s / 1.4 s pauses), before the voice-over
python3 build_timing.py <key> --voiced     measured: video/episode.json + video/words.json
python3 build_timing.py <key> --episode E [--words W] [--extra F]
```

Reads `video/script.json`, `video/storyboard.json` (list of `{chapter, turn, scene_id, kind, visual,
animation:[{at, do}], bullets:[{at, text}], on_screen_text, source}`) and optional
`remotion/src/videos/<key>/extra_cues.json` (`{scene_id: {scene_turn_index: [phrase, ...]}}`). Every cue
phrase (`animation[].at` + extra cues) must occur exactly once in its turn text. Output
`video/timing.json` (`paper` and `key` = the key, `source`, `cue_method`, `seconds`, `chapters`,
`scenes:[{id, turns, start, end}]`, `turns:[{chapter, turn, scene_id, scene_turn, kind, speaker,
start, seconds, words, cues:[{at, share, t}]}]`). Scenes must be contiguous. Run it through
`remotion/with-render-lock.sh` while a render may read the file.

### `scripts/video/audiocheck.py` (sound gate)

```
python3 audiocheck.py <key> [--fresh] [--listen 12]
```

Local, free. Transcribes every turn of `video/episode.mp3` with two Whisper models (small.en finds,
small confirms), compares against the spoken form with a large normalisation (numbers, spelled
letters, minus/dash, British/American spelling, ...), checks silence, dropouts, clipping, true peak,
loudness (integrated and per turn), speaking rate, lengths against episode.json/timing.json, and,
once `video/package/video.mp4` exists, that the package carries the same voice-over in sync.
Optional `video/audiocheck_ok.json` confirms recognition artefacts after a human listened
(`{"artifacts": [{"expected", "heard", "why", "turn"?}]}`). Output `video/audiocheck.json`
(`verdict`: `running` during a run, then `ok` or `blocked`; `hard`, `warnings`, `listen`, `signal`,
`package`, `turns`, ...) and a printed listening list with times in the video. Exit 1 on a hard error.

### `scripts/video/visualcheck.py` (picture gate)

```
python3 visualcheck.py <key> [--source auto|package|master|stills] [--frames]
```

Local, no model. Measures standing pictures, near-empty pictures, unused drawing area, dense pictures,
lines cut at the edge (480x270 grey, 5 fps) on `video/package/video.mp4`, else `remotion/out/<key>.mp4`,
else stills rendered through the lock. Static checks against `remotion/src/videos/<key>/video.ts` and
its scene files: every timing scene has a component, on-screen numbers occur in the storyboard,
`<Quote>` texts stand in the script, storyboard bullets appear in the scene file. Hard errors (exit 1):
missing component, picture shorter than the voice-over or older than its inputs, long empty or
standing picture, a Quote not in the script. Output `video/visualcheck.json`; with `--frames` one
still per warning in `remotion/out/check/<key>/visual/`.

### `scripts/video/package.py`

```
python3 package.py <key> [--skip-render] [--skip-encode] [--max-mb 47] [--preset P] [--tune T]
                   [--aq-mode N] [--height H] [--audio-kbps K] [--poster SPEC] [--check-stills s,s]
```

Renders `<key>` with `npx remotion render ... --concurrency=2` through the render lock to
`remotion/out/<key>.mp4`, encodes two-pass x264 under `--max-mb`, writes the poster from the master,
writes `video.json`, checks size, duration, audio, ftyp. Title/subtitle are resolved before the
render (package.json → source.json → podcast dossier); no title stops the run early.

### `scripts/video/sheets.py`

```
python3 sheets.py <stills dir> <out dir> [cols rows]
```

Contact sheets (default 3x3) from `f<frame>.png` stills of `remotion/stills.mjs`; prints the seconds
of each sheet's tiles.

### Remotion helpers (`template/remotion/`)

- `stills.mjs`: `node stills.mjs <composition> [--every S] [--at s,s] [--frames f,f] [--out dir]
  [--scale x]`, one bundle, one browser, stills as `f<frame>.png`.
- `with-render-lock.sh <command ...>`: one render/stills/timing run at a time (lock in the temp folder,
  refreshed every minute, abandoned after 20 minutes without refresh). bash, macOS and Linux.
- Compositions: `<key>` (whole video with narration) and `<key>-<scene_id>` (one scene with its
  stretch of narration), plus `kit-gallery`. `npm run typecheck` = `tsc --noEmit`.

## Upload package contract (`explainers/<key>/video/package/`)

| File | Content |
|---|---|
| `video.mp4` | H.264 yuv420p + AAC, `+faststart`, at most `--max-mb` (default 47 MB, below the 50 MiB upload limit) |
| `poster.jpg` | 1280 px wide still from the master (default: 6 s before the end of the last scene) |
| `video.json` | metadata, below |

```json
{
  "key": "lee2019sleep",
  "slug": "lee2019sleep",
  "bibkey": "lee2019sleep",
  "title": "Sleep and Memory Consolidation",
  "subtitle": "Lee & Park 2019 · Journal of Examples",
  "description": "12 minutes, in English. Explainer video narrated by an AI voice.",
  "seconds": 734.52,
  "chapters": [{"id": "intro", "title": "Why this matters", "start": 0.0, "end": 58.2}],
  "narrator": {"name": "Alice"},
  "file": "video.mp4",
  "poster": "poster.jpg"
}
```

`key` is the stable slug (a second upload replaces the first; the same key as the podcast episode of
the same paper, so both sit together). `slug` carries the same value because the larvis-oss upload
scripts (`scripts/videos/upload.mjs`, `scripts/podcasts/upload.mjs`) read that field; `bibkey` repeats
it as an alias. `episode.json` has all three as well.
The podcast upload takes the folder `explainers/<key>/podcast/` (`episode.mp3` + `episode.json`, fields
above).

## Skills on top of the tooling

- `skills/explainers-setup/` (`/explainers:explainers-setup`, the name `common.SETUP_HINT` points
  to): doctor, `doctor.py --init`, `npm install` in `remotion/`, the venv from `requirements.txt`,
  `doctor.py --fetch-whisper`, the ElevenLabs key (typed by the user into a hidden prompt in their own
  terminal, stored in `~/.config/explainers/.env` with mode 600), `doctor.py --quota`.
- `skills/podcast/` (`/explainers:podcast`, user-invoked only): `podcast.py`, report from `script.md`,
  the gated voice-over, the optional larvis-oss upload.
- `skills/explainer-video/` (`/explainers:explainer-video`, user-invoked only): the coordinating
  workflow with the agent briefs `script-brief.md`, `fact-check.md`, `scene-brief.md`,
  `acceptance.md`, `final-acceptance.md` and the deviations for lecture topics in
  `course-variant.md`. The briefs create the `public/audio/<key>` links and add each video to
  `src/videos/index.ts`.
- `template/remotion/STYLE.md` is the binding style guide for scenes; `src/kit/theme.ts`,
  `src/kit/Bullets.tsx` and `visualcheck.py` refer to it by name.
- `src/videos/example/` contains `script.json` and `storyboard.json` as small format examples next to
  its `timing.json`.
