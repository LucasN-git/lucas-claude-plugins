---
name: explainers-setup
description: Use when setting up the explainers plugin on a machine, or a script says to run /explainers:explainers-setup
---

# Set up explainers

One-time setup per machine (steps 2 and 4 once per workspace). Afterwards `doctor.py` reports every
required item as ok, the ElevenLabs key is stored where the scripts find it, and the workspace holds
`explainers/` and an installed `remotion/`. Nothing here costs money: no speech is generated, and the
only ElevenLabs call is the free quota read.

`<plugin>` below is the root of this plugin: `${CLAUDE_PLUGIN_ROOT}` when the shell has it, else the
base directory of this skill without its last two parts (`…/skills/explainers-setup`). Shell
variables do not survive between Bash calls: write the absolute path into every command.

Copy this list into your answer and tick it off:

```
- [ ] 1 Explain what is needed      - [ ] 2 Workspace chosen, doctor run
- [ ] 3 System tools                - [ ] 4 Remotion installed
- [ ] 5 Python venv + Whisper       - [ ] 6 ElevenLabs key stored (by the user)
- [ ] 7 doctor green, quota read    - [ ] 8 Next steps offered
```

## 1. What is needed and why

Tell the user this before installing anything:

| Need | Why | Cost |
|---|---|---|
| Claude Code logged in with a Claude subscription (Pro or Max) | the podcast's text stages call `claude -p`; the scripts remove `ANTHROPIC_API_KEY` and friends so the calls run on the subscription, never the paid API. No Anthropic API key is needed | counts against the subscription's usage limits; a video run uses many Opus agents for hours |
| ElevenLabs account and API key | the voice-over (text to speech) | characters from the plan's monthly quota, see step 6 |
| ffmpeg (with libmp3lame, libx264), poppler | audio assembly, encoding, PDF text extraction | free |
| Python 3.10+ and a venv with `faster-whisper` and `numpy` | local word timing and the sound/picture gates; Whisper runs on the machine | free; about 1.5 GB with the two Whisper models |
| Node.js 20+ with npm | Remotion renders the videos | free; `npm install` downloads several hundred MB |
| Chrome (optional) | only for the share video that a larvis-oss podcast upload builds | free |
| larvis-oss (optional) | a self-hosted player for podcasts and videos with chapters, progress on every device and sharing: github.com/LucasN-git/larvis-oss | free, self-hosted |

A machine with 16 GB RAM is enough when renders run one at a time (the skills enforce it). Keep
10 GB of disk free for a full render.

## 2. Workspace and first check

The workspace is the folder where all sources, scripts, audio and the Remotion project live. Ask the
user where it should be (for example `~/explainers`). Either they start Claude Code in that folder
for every run, or they export `EXPLAINERS_HOME=<folder>` in their shell profile. Then, from the
workspace:

```bash
python3 "<plugin>/scripts/doctor.py"
```

It prints a checklist with a fix line per missing item and changes nothing. A missing `claude` CLI on
a machine where Claude Code runs usually means it is a shell alias or function; check `which claude`
in a normal terminal and add its real location to the PATH.

## 3. System tools

Install what doctor reports missing, with the user's OK for each install command:

- macOS: `brew install ffmpeg poppler node` (Homebrew's ffmpeg has libmp3lame and libx264).
- Debian/Ubuntu: `sudo apt install ffmpeg poppler-utils` and Node 20+ from nodejs.org or nvm (the
  distribution's node is often older).

## 4. Remotion project

```bash
python3 "<plugin>/scripts/doctor.py" --init
```

creates `explainers/` and `explainers/_cache/` and copies the template to `remotion/`. Then warn the
user that this downloads several hundred MB, and run in the background:

```bash
cd remotion && npm install
```

On the first render Remotion also fetches its own headless browser (about 100 MB). `npx tsc --noEmit`
in `remotion/` should then pass.

## 5. Python venv and Whisper models

```bash
python3 -m venv ~/.local/share/explainers/venv
~/.local/share/explainers/venv/bin/pip install -r "<plugin>/scripts/requirements.txt"
python3 "<plugin>/scripts/doctor.py" --fetch-whisper
```

If `pip install` fails to find wheels (`ctranslate2`, `onnxruntime`), the system Python is newer
than those packages support: create the venv with Python 3.12 instead (`brew install python@3.12`,
then `python3.12 -m venv ...`). Another Python that already has the packages can be named with
`EXPLAINERS_PYTHON`. The Whisper download (`small.en` and `small`, about 1 GB) runs once.

## 6. ElevenLabs key

Explain, then let the user act:

1. **Account and plan.** Sign up at elevenlabs.io. ElevenLabs bills characters against a monthly
   quota. One explainer video is about 12,000 to 13,000 characters; one podcast episode about 15,000
   to 28,000. The free plan (about 10,000 characters a month at the time of writing) does not fit one
   video, and Voice Library voices may not be usable through the API on it. A paid plan is
   recommended: Starter (about 30,000 characters) fits two videos or one long podcast a month, Creator
   (about 100,000) regular use. Prices change; elevenlabs.io/pricing has the current ones.
2. **Key.** In the ElevenLabs app open Developers → API Keys (older layouts: profile menu → API Keys)
   and create a key. If they restrict it, it needs Text to Speech access and read access to Voices,
   Models and User (the cost guard reads the quota and the model's multiplier).
3. **Store it.** The user runs this **in their own terminal window**, not in this chat. It asks for
   the key without showing it and writes it with mode 600:

   ```bash
   bash -c 'umask 077; mkdir -p ~/.config/explainers; read -rsp "ElevenLabs API key: " k; echo; printf "ELEVENLABS_API_KEY=%s\n" "$k" > ~/.config/explainers/.env; chmod 600 ~/.config/explainers/.env'
   ```

   On macOS the keychain works too: `security add-generic-password -a "$USER" -s elevenlabs-api-key -w`
   (prompts for the key). An exported `ELEVENLABS_API_KEY` wins over both.

Never ask the user to paste the key into the chat, never write it yourself, never print the file.
If they paste it anyway, do not repeat it; tell them to revoke that key in ElevenLabs and create a new
one, because the chat transcript keeps it. To check the file without reading the key:

```bash
ls -l ~/.config/explainers/.env && grep -c '^ELEVENLABS_API_KEY=.' ~/.config/explainers/.env
```

Expected: `-rw-------` and `1`. Otherwise `chmod 600` the file or let the user run the command again.

**How spending is gated.** Every paid run first shows, free of charge, how many turns and characters
it would send, the model's multiplier, the worst case and the quota left. Nothing is generated until
the user approves exactly that number, and Claude then passes it as `--confirm <number>` from the
main session, never from a subagent. Each spoken turn is cached, so a rerun pays only for changed
turns; tempo and pauses are free.

## 7. Final check

```bash
python3 "<plugin>/scripts/doctor.py" --quota
```

Every required item ok; the ElevenLabs line shows where the key was found (never the key), the plan,
characters used and left, and the reset date. This is a free read; no speech is generated. A 401
means a wrong or revoked key, a permission error a key without User read access.

## 8. Next steps

- `/explainers:podcast` for a two-voice episode of a paper; after its first script,
  `voice.py probe <key> --dry-run` shows for free what a voice comparison of the pairs would cost.
  On a fresh ElevenLabs account only alice-eric is usable; pairs with Voice Library voices
  (chris-juniper, max-eryn) are skipped with a warning until those voices are added to My Voices.
- `/explainers:explainer-video` for an animated video of a paper or a lecture topic.
- Optional overrides in `explainers/`: `voices.json` (own voices), `pronunciation.json` (names and
  acronyms of the user's field), `listener.md` (podcast depth), `context.md` (the user's own project
  for the takeaways chapter). The plugin's versions in `<plugin>/scripts/podcast/` show the format.

Report what was installed, where the workspace is, where the key is stored (location only) and the
quota left.
