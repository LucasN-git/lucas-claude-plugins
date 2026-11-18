# explainers

A Claude Code plugin that turns academic papers and lecture slides into study media:

- **Paper podcast.** A two-voice episode (one presents, one examines) that stays close to the
  paper's wording, with chapters from orientation to assessment and a takeaways chapter that can
  relate the paper to your own project. Every verbatim quote is checked against the PDF without a
  model; a quote that is not in the paper blocks the episode.
- **Explainer video.** An animated video with one narrator in a 3Blue1Brown-like style (dark board,
  lines that draw themselves, written terms, a moving camera, running bullets), built with Remotion.
  A team of agents writes script and storyboard, an adversarial fact checker tests every statement
  against the source, scene builders animate it, and an independent final acceptance judges the
  finished file. A local sound gate and picture gate catch misspoken words, silence, frozen or empty
  pictures and cut-off text. Works for a paper or for a lecture topic made of several slide PDFs.

Both are voiced with ElevenLabs behind a cost guard: every paid run shows the character count and
your remaining quota first and runs only after you approve that exact number.

## Requirements

| Need | Why | Notes |
|---|---|---|
| Claude Code with a Claude subscription (Pro or Max) | writing, reviewing and building is model work; the podcast scripts call `claude -p` | runs on the subscription, never the paid API; no Anthropic API key needed. A video run uses many agents for hours, so expect a good share of your usage limits |
| ElevenLabs account and API key | text to speech | a paid plan is recommended: a video is about 12,000 to 13,000 characters, a podcast 15,000 to 28,000; the free plan's monthly quota does not fit one video. See elevenlabs.io/pricing |
| ffmpeg (libmp3lame, libx264), poppler | audio, encoding, PDF text | `brew install ffmpeg poppler` / `apt install ffmpeg poppler-utils` |
| Python 3.10+ | scripts; a venv with `faster-whisper` and `numpy` for local Whisper | Python 3.12 is the safe choice for the venv |
| Node.js 20+ | Remotion | `npm install` in the workspace downloads several hundred MB |
| macOS or Linux, 16 GB RAM, about 3 GB disk plus 10 GB free for a render | | renders run one at a time |
| Chrome (optional) | share video of a podcast uploaded to larvis-oss | |
| larvis-oss (optional) | self-hosted player with chapters, progress and sharing | [github.com/LucasN-git/larvis-oss](https://github.com/LucasN-git/larvis-oss) |

## Install

```bash
claude plugin marketplace add LucasN-git/lucas-claude-plugins
claude plugin install explainers@lucas-claude-plugins
```

Then, in Claude Code inside the folder you want as your workspace:

```
/explainers:explainers-setup
```

It checks every requirement, installs the Remotion project and the Python venv, fetches the Whisper
models, and walks you through creating and storing the ElevenLabs key. You type the key into a prompt
in your own terminal; it never goes through the chat. It lands in `~/.config/explainers/.env` with
mode 600 (the macOS keychain or an `ELEVENLABS_API_KEY` variable work too).

## First podcast

```
/explainers:podcast
```

Give it a PDF and a short key for the paper (for example `lee2019sleep`). The text stages take
20 to 40 minutes in the background and end with a readable `script.md`: length, quote check, open
review points, ready or blocked. Ask for the voice-over when you are happy with it; Claude shows the
character count, asks you to approve it, and produces `episode.mp3` with chapter marks. Put a few
paragraphs about your own work into `explainers/context.md` and the takeaways chapter relates the
paper to it.

## First video

```
/explainers:explainer-video
```

Give it a PDF (or a folder of slides for a lecture topic) and a key. Claude confirms the defaults
(English, one narrator, 12 to 15 minutes, 1920x1080) and asks before the paid voice-over. A full run
takes several hours, most of it agents building and checking scenes; at most three agents run at once
and never two renders. The result is `explainers/<key>/video/package/`: `video.mp4` (under 47 MB),
`poster.jpg` and `video.json`.

## What ends up where

```
<workspace>/
  explainers/<key>/        source.pdf, source.json, extracted text
    podcast/               script.md, script.json, episode.mp3, episode.json
    video/                 script, storyboard, voice-over, word timing, gate results
      package/             video.mp4, poster.jpg, video.json
  explainers/_cache/       one WAV per spoken turn; a rerun pays only for changed turns
  remotion/                the Remotion project: the animation kit, one folder per video
```

## Optional player: larvis-oss

[larvis-oss](https://github.com/LucasN-git/larvis-oss) is a self-hosted personal dashboard with a
Podcasts tab: episodes and videos per project, a player with chapters, listening progress on every
device and a share button. Its upload scripts take the folders above unchanged. Run them from your
larvis-oss checkout, whose `.env.local` holds `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` and
`LARVIS_OWNER_ID`; `<slug>` names an existing project there. Always dry-run first:

```bash
node --env-file=.env.local scripts/podcasts/upload.mjs <workspace>/explainers/<key>/podcast --project <slug> --dry-run
node --env-file=.env.local scripts/videos/upload.mjs <workspace>/explainers/<key>/video/package --project <slug> --dry-run
```

Then the same without `--dry-run`. Without larvis-oss, the MP3 and MP4 play in any player.

## Limits

- English narration only; the sound gate and word timing are built for English.
- The sound gate checks the words through speech recognition, not stress or pronunciation; it prints
  a short listening list of spots for you to hear.
- The picture gate measures lines and motion, not meaning; whether a picture fits the sentence is
  judged by agents on stills.
- Scanned PDFs need OCR first (for example `ocrmypdf`).
- Podcasts and videos are study aids. They do not replace reading the source.

`TOOLING.md` describes every script, file format and the upload package for maintainers.

## License

MIT for the plugin. Remotion, which renders the videos, has its own license: free for individuals
and small teams, while larger companies may need a company license (see remotion.dev/license). The
Latin Modern fonts in `template/remotion/public/fonts/lm/` are under the GUST Font License
and Plus Jakarta Sans under the SIL Open Font License; see the notes in that folder.
