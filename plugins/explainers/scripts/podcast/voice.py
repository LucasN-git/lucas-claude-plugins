#!/usr/bin/env python3
"""Script -> episode.mp3 with chapter marks, voiced by ElevenLabs (the paid step of the pipeline).

    python3 voice.py probe   <key> [--pair A,B] [--dry-run] [--confirm N]
    python3 voice.py episode <key> [--pair NAME] [--tempo T] [--dry-run] [--confirm N]
    python3 voice.py video   <key> [--voice NAME] [--tempo T] [--dry-run] [--confirm N]

Paths are relative to the workspace ($EXPLAINERS_HOME or the current directory).

--dry-run costs nothing and may run anywhere, also in a subagent. A run that bills characters
(--confirm) happens only after the user has approved that exact number for that key, and never from
a subagent.

  probe    the same few turns (voices.json "probe") with every voice pair (or --pair A,B), each pair
           rendered at every probe tempo -> explainers/<key>/podcast/voice-probe/<pair>_tempo-<t>.mp3.
           A pair with a voice that is not in the account's My Voices (a Voice Library voice not added
           yet) is skipped with a warning, also in a dry run
  episode  the whole podcast script with one pair (voices.json "episode", or --pair/--tempo)
           -> explainers/<key>/podcast/episode.mp3 (ID3 chapter per script chapter) and episode.json
              (title, subtitle, voices, settings, start and length of every chapter and turn; the input
              of the larvis-oss podcast upload, which puts the episode into the Podcasts tab)
  video    an explainer-video script with one narrator (every turn speaker "A"), read by one voice chosen
           by name from the voices of voices.json "pairs" (--voice Alice, case-insensitive; default
           voices.json "video.voice"); tempo as for episode. Input explainers/<key>/video/script.json,
           gated by a check.json from video/check.py (quote check, no model call) that must be newer than
           the script.
           -> explainers/<key>/video/episode.mp3 and episode.json in the episode format (turn and chapter
              times in seconds of the finished file; the animation is synchronised to them). Same cache,
              model, voice settings, pauses, loudness, pronunciation list and cost guard as episode.
              video/words.py then adds words.json (start and end of every word, local whisper).

Cost guard (ElevenLabs bills characters; every plan has a monthly character quota):
- Before any request the script lists what it would send: turns, of which new (not cached), characters,
  the model's cost multiplier, used and remaining quota. It stops when the run would not fit the quota
  even in the worst case (context billed). Only one run at a time (lock file in the cache).
- Nothing is generated without confirmation: interactively by typing the character count, or with
  `--confirm N`, where N must equal the count shown; a different N aborts. Claude passes --confirm only
  after the user has confirmed that number in the chat. A run whose turns are all cached costs nothing
  and needs no confirmation.
- No retries and no regeneration: an HTTP error stops the run. Turns finished before it stay cached, so
  a new run (with a new confirmation) only pays for the rest.
- ElevenLabs does not document whether previous_text/next_text are billed. Both are capped (CONTEXT_*),
  the bill shows the worst case, and the run stops after the first turn whose reported cost (response
  header x-character-count) exceeds its own text, or that reports no cost at all. In practice eleven_v4
  has billed well below the text length; the shown cost is the upper bound.

Cache: every turn is one WAV in explainers/_cache/<hash>.wav (+ .json with text, voice, request id,
billed characters). The hash covers everything that shapes the audio: spoken text (after
pronunciation.json), voice, model, voice settings, output format. Tempo and pauses are applied when
assembling and are not part of it. The neighbour context is not part of it either: it is a soft hint for
intonation, and keying on it would make one edited turn re-bill its two neighbours. A changed script or
pronunciation rule therefore re-bills exactly the turns whose spoken text changed.

Why turn by turn with eleven_v4 and not Text to Dialogue:
- Text to Dialogue renders several turns in one request, recommended at most 2,000 characters. A cache
  entry would be a block of turns, so one corrected sentence re-bills the whole block; a request that cuts
  off early cannot be repaired turn by turn; and it gives no length per turn.
- Per-turn requests give the exact length of each turn (sample count) and so exact chapter marks, cache
  per turn, and keep the two voices apart. Continuity comes from previous_text/next_text.
- eleven_v4 is the model ElevenLabs recommends for long-form speech (request stitching works). v4 has no
  speed setting and no style setting, so the tempo is set here, after synthesis, with ffmpeg atempo
  (pitch kept): free and changeable without a new request.
- No audio tags and no break tags (v4 does not support break tags); the delivery comes from the voice,
  stability 0.5 (the middle: lower is more varied, higher more monotonous) and the punctuation.

Audio path: each turn arrives as raw PCM (pcm_24000; 44.1 kHz PCM needs a higher plan) and is stored as
WAV. The turns are joined in Python with exact silence (pause_s), so chapter starts come from sample
counts, not estimates. Only the joined file is encoded once to MP3 (tempo, loudness to -16 LUFS,
chapters from an ffmetadata file); encoding parts and joining MP3s would add padding per part.

Key: see common.py (ELEVENLABS_API_KEY, ~/.config/explainers/.env, macOS keychain "elevenlabs-api-key").
It is only placed in the request header; it is never printed, logged or written to a file.
"""

from __future__ import annotations

import argparse
import fcntl
import http.client
import hashlib
import json
import os
import re
import subprocess
import sys
import shutil
import tempfile
import time
import urllib.error
import urllib.request
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common as C  # noqa: E402  (workspace paths, key lookup, read-only API helper)

CACHE = C.cache_dir()
LEXICON_DEFAULT = HERE / "pronunciation.json"

API = "https://api.elevenlabs.io"
FORMAT = "pcm_24000"
RATE = 24000
LANGUAGE = "en"
# Neighbour context sent with each turn; capped because billing of context is undocumented.
CONTEXT_PREV = 300
CONTEXT_NEXT = 150
MP3_BITRATE = "64k"
LOUDNESS = "loudnorm=I=-16:TP=-1.5:LRA=11"
REQUEST_TIMEOUT_S = 300
# A reported cost above text * multiplier * this (+ a few characters) means context is being billed.
BILLING_TOLERANCE = 1.05


# ---------------------------------------------------------------- key and account

def api_key() -> str:
    return C.api_key()


def account(key: str, model: str, voice_ids: set[str]) -> dict:
    """Quota, model cost multiplier, and whether every voice is in the account. Aborts on any gap."""
    sub, err = C.eleven_get("/v1/user/subscription", key)
    if err:
        sys.exit(f"Quota not readable ({err}); nothing is generated without a known quota")
    models, err = C.eleven_get("/v1/models", key)
    if err:
        sys.exit(f"Models not readable ({err})")
    m = next((x for x in models if x.get("model_id") == model), None)
    if not m or not m.get("can_do_text_to_speech"):
        sys.exit(f"Model {model} is not available to this account")
    rates = m.get("model_rates") or {}
    mult = float(rates.get("character_cost_multiplier", 1.0)) * float(rates.get("cost_discount_multiplier", 1.0))
    for vid in sorted(voice_ids):
        _, err = C.eleven_get(f"/v1/voices/{vid}", key)
        if err:
            sys.exit(f"Voice {vid} is not in your account (My Voices): {err}. Add it from the ElevenLabs "
                     "Voice Library, or pick another voice in voices.json")
    return {"tier": sub.get("tier"), "used": int(sub["character_count"]), "limit": int(sub["character_limit"]),
            "reset": sub.get("next_character_count_reset_unix"), "multiplier": mult,
            "max_len": int(m.get("maximum_text_length_per_request") or 0)}


# ---------------------------------------------------------------- script -> spoken turns

@dataclass
class Turn:
    chapter: str
    index: int
    speaker: str
    voice_id: str
    voice_name: str
    text: str          # spoken form, exactly what is sent and billed
    prev: str          # context, not billed if ElevenLabs keeps its word, not part of the key
    next: str
    key: str = ""


def lexicon_rules() -> list[dict]:
    """The plugin's pronunciation rules plus the workspace's explainers/pronunciation.json (which wins
    for the same text)."""
    by_text = {r["text"]: r for r in json.loads(LEXICON_DEFAULT.read_text(encoding="utf-8"))["rules"]}
    own = C.explainers_dir() / "pronunciation.json"
    if own.exists():
        try:
            by_text.update({r["text"]: r for r in json.loads(own.read_text(encoding="utf-8"))["rules"]})
        except (ValueError, KeyError, TypeError) as e:
            sys.exit(f"{C.rel(own)} is not valid ({e}); expected {{\"rules\": [{{\"text\", \"spoken\"}}, ...]}}")
    return list(by_text.values())


def load_lexicon() -> list[tuple[re.Pattern, str]]:
    rules = [r for r in lexicon_rules() if r.get("spoken")]
    rules.sort(key=lambda r: -len(r["text"]))
    return [(re.compile(r"(?<![\w-])" + re.escape(r["text"]) + r"(?![\w])"), r["spoken"]) for r in rules]


def speakable(text: str, lexicon) -> str:
    s = text.replace("«", "").replace("»", "")
    s = s.translate({0x2019: "'", 0x2018: "'", 0x201A: "'", 0x201C: '"', 0x201D: '"', 0x201E: '"'})
    # Dashes and ellipses are played as audible hesitations by eleven_v3/v4.
    s = re.sub(r"(?<=\d)[–—](?=\d)", " to ", s)
    s = re.sub(r"\s*[—–]\s*", ", ", s).replace("…", ".")
    s = re.sub(r"\band/or\b", "and or", s)
    s = re.sub(r"(?<=[A-Za-z])/(?=[A-Za-z])", " and ", s)
    for pattern, spoken in lexicon:
        s = pattern.sub(spoken, s)
    s = re.sub(r"(?<=\w\.)\.", "", s)      # "I.T.." at a sentence end
    s = re.sub(r",\s*,", ",", s)
    return re.sub(r"\s+", " ", s).strip().lstrip(", ")


def tail(s: str, n: int) -> str:
    return s if len(s) <= n else s[-n:].split(" ", 1)[-1]


def head(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0]


def load_script(key: str, video: bool = False) -> list[dict]:
    """The script, only if its check.json says not blocked and is not older than the script."""
    d = C.video_dir(key) if video else C.podcast_dir(key)
    script, check = d / "script.json", d / "check.json"
    gate = f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/video/check.py" {key}'
    if not script.exists() or not check.exists():
        sys.exit(f"{C.rel(d)} has no checked script (script.json and check.json); first run "
                 + (gate if video else f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/podcast/podcast.py" {key}'))
    if json.loads(check.read_text(encoding="utf-8")).get("blocked") is not False:
        sys.exit("check.json reports the script as blocked; the reasons are "
                 + (f"shown by {gate}" if video else f"at the end of {C.rel(d / 'script.md')}"))
    if script.stat().st_mtime > check.stat().st_mtime + 5:
        sys.exit("script.json is newer than check.json, so the check no longer holds; first run "
                 + (gate if video else f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/podcast/podcast.py" {key} --from refine'))
    return json.loads(script.read_text(encoding="utf-8"))["chapters"]


def spoken_turns(chapters: list[dict], pair: dict, cfg: dict) -> list[Turn]:
    lexicon = load_lexicon()
    flat = [(c["id"], i, t) for c in chapters for i, t in enumerate(c["turns"])]
    texts = [speakable(t["text"], lexicon) for _, _, t in flat]
    turns = []
    for n, ((chap, i, t), text) in enumerate(zip(flat, texts)):
        voice = pair[t["speaker"]]
        turn = Turn(chap, i, t["speaker"], voice["voice_id"], voice["name"], text,
                    tail(texts[n - 1], CONTEXT_PREV) if n > 0 else "",
                    head(texts[n + 1], CONTEXT_NEXT) if n + 1 < len(texts) else "")
        turn.key = cache_key(turn, cfg)
        turns.append(turn)
    return turns


def cache_key(t: Turn, cfg: dict) -> str:
    shape = {"text": t.text, "voice_id": t.voice_id, "model": cfg["model"],
             "voice_settings": cfg["voice_settings"], "format": FORMAT, "language": LANGUAGE}
    return hashlib.sha256(json.dumps(shape, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32]


def cached(t: Turn) -> Path | None:
    p = CACHE / f"{t.key}.wav"
    try:
        with wave.open(str(p), "rb") as w:
            ok = (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE) and w.getnframes() > 0
    except (OSError, EOFError, wave.Error):
        return None
    return p if ok else None


# ---------------------------------------------------------------- cost guard

def fmt(n: int) -> str:
    return f"{n:,}"


def guard(turns: list[Turn], cfg: dict, args) -> tuple[list[Turn], float, str]:
    """Shows the bill and returns the turns to generate, the cost multiplier and the key, or exits.
    Never sends a synthesis request. The key is looked up only when something is not cached."""
    todo, seen = [], set()
    for t in turns:
        if t.key not in seen and not cached(t):
            todo.append(t)
        seen.add(t.key)
    chars = sum(len(t.text) for t in todo)
    context = sum(len(t.prev) + len(t.next) for t in todo)
    print(f"{len(seen)} distinct turns, {len(seen) - len(todo)} of them cached, {len(todo)} new")
    if not todo:
        print("Everything is cached: costs nothing.")
        if args.dry_run:
            sys.exit(0)
        return [], 0.0, ""
    key = api_key()
    acct = account(key, cfg["model"], {t.voice_id for t in todo})
    too_long = [t for t in todo if acct["max_len"] and len(t.text) > acct["max_len"]]
    if too_long:
        sys.exit(f"{len(too_long)} turn(s) longer than {acct['max_len']} characters; split them in the script")
    cost = round(chars * acct["multiplier"])
    worst = round((chars + context) * acct["multiplier"])
    rest = acct["limit"] - acct["used"]
    reset = datetime.fromtimestamp(acct["reset"]).strftime("%Y-%m-%d") if acct["reset"] else "?"
    print(f"Model {cfg['model']} (multiplier {acct['multiplier']:g}), plan {acct['tier']}")
    print(f"Cost:       {fmt(cost)} characters ({fmt(chars)} of text)")
    print(f"At most:    {fmt(worst)} characters, if ElevenLabs bills the context ({fmt(context)}) without "
          "reporting it in the response header; if it reports it, the run stops after the first turn")
    print(f"Quota:      {fmt(acct['used'])} of {fmt(acct['limit'])} used, {fmt(rest)} left, "
          f"{fmt(rest - cost)} after this run (resets on {reset})")
    if worst > rest:
        sys.exit("Does not fit the remaining quota in the worst case; nothing generated")
    if args.dry_run:
        print(f"Dry run: nothing generated. After approval of {cost} characters: --confirm {cost}")
        sys.exit(0)
    if args.confirm is not None:
        if args.confirm != cost:
            sys.exit(f"--confirm {args.confirm} does not match {cost}; nothing generated")
    elif not sys.stdin.isatty():
        sys.exit(f"Not confirmed; nothing generated. After approval: --confirm {cost}")
    elif input(f"Type {cost} to confirm: ").strip() != str(cost):
        sys.exit("Not confirmed; nothing generated")
    return todo, acct["multiplier"], key


# ---------------------------------------------------------------- synthesis

def synthesize(todo: list[Turn], cfg: dict, key: str, multiplier: float) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for n, t in enumerate(todo, 1):
        body = {"text": t.text, "model_id": cfg["model"], "voice_settings": cfg["voice_settings"],
                "language_code": LANGUAGE, "seed": int(t.key[:8], 16)}
        if t.prev:
            body["previous_text"] = t.prev
        if t.next:
            body["next_text"] = t.next
        req = urllib.request.Request(f"{API}/v1/text-to-speech/{t.voice_id}?output_format={FORMAT}",
                                     data=json.dumps(body).encode(), method="POST",
                                     headers={"xi-api-key": key, "Content-Type": "application/json"})
        label = f"[{n}/{len(todo)}] {t.speaker} {t.voice_name:8} {t.chapter}#{t.index} {len(t.text)} chars"
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as r:
                pcm = r.read()
                billed = r.headers.get("x-character-count") or r.headers.get("character-cost")
                request_id = r.headers.get("request-id")
                ctype = r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            sys.exit(f"{label}: ElevenLabs refused ({e.code}): {e.read().decode(errors='replace')[:300]}\n"
                     f"Stopped without retry; {n - 1} turn(s) of this run are cached.")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            # The request may have been rendered and billed; its audio is then in the ElevenLabs history.
            sys.exit(f"{label}: connection lost ({e}). Stopped without retry; {n - 1} turn(s) of this run "
                     "are cached. Whether this turn was billed shows in the History of your ElevenLabs account.")
        if not pcm or len(pcm) % 2 or "json" in ctype or "text" in ctype:
            sys.exit(f"{label}: response is not PCM audio ({ctype}, {len(pcm)} bytes, request-id "
                     f"{request_id}); stopped")
        fd, tmp_name = tempfile.mkstemp(dir=CACHE, suffix=".tmp")
        os.close(fd)
        with wave.open(tmp_name, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm)
        os.replace(tmp_name, CACHE / f"{t.key}.wav")
        (CACHE / f"{t.key}.json").write_text(json.dumps({
            "text": t.text, "voice_id": t.voice_id, "voice": t.voice_name, "model": cfg["model"],
            "voice_settings": cfg["voice_settings"], "format": FORMAT, "request_id": request_id,
            "billed": billed, "created": datetime.now().isoformat(timespec="seconds"),
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        seconds = len(pcm) / 2 / RATE
        print(f"{label} {seconds:.1f} s, billed {billed or '?'}")
        if not (billed or "").isdigit():
            sys.exit(f"ElevenLabs does not report the billed characters ({billed!r}); without this control "
                     "nothing more is generated. Stopped; the turn is cached.")
        if int(billed) > len(t.text) * multiplier * BILLING_TOLERANCE + 5:
            sys.exit(f"ElevenLabs billed {billed} instead of {len(t.text)} characters: the context is apparently "
                     "billed too. Stopped; lower CONTEXT_PREV/CONTEXT_NEXT in voice.py or set them to 0.")


# ---------------------------------------------------------------- assembly

def frames(path: Path) -> bytes:
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
            sys.exit(f"{path}: unexpected WAV format")
        return w.readframes(w.getnframes())


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{cmd[0]} failed: {r.stderr[-800:]}")
    return r.stdout.strip()


def ffmeta(value: str) -> str:
    return re.sub(r"([=;#\\\n])", r"\\\1", value)


def assemble(turns: list[Turn], cfg: dict, tempo: float, target: Path, meta: dict,
             chapter_titles: dict[str, str] | None) -> dict:
    """Joins cached turns with exact pauses, encodes once. Returns timings in output seconds."""
    pause_turn = int(cfg["pause_s"]["turn"] * RATE) * b"\x00\x00"
    pause_chapter = int(cfg["pause_s"]["chapter"] * RATE) * b"\x00\x00"
    pcm = bytearray()
    chapters, timeline = [], []
    for n, t in enumerate(turns):
        if n:
            pcm += pause_chapter if t.chapter != turns[n - 1].chapter else pause_turn
        if not chapters or chapters[-1]["id"] != t.chapter:
            chapters.append({"id": t.chapter, "start": len(pcm) // 2})
        part = frames(CACHE / f"{t.key}.wav")
        timeline.append({"chapter": t.chapter, "turn": t.index, "speaker": t.speaker, "key": t.key,
                         "start": round(len(pcm) / 2 / RATE / tempo, 3),
                         "seconds": round(len(part) / 2 / RATE / tempo, 3)})
        pcm += part
    total = len(pcm) // 2
    for i, c in enumerate(chapters):
        c["end"] = chapters[i + 1]["start"] if i + 1 < len(chapters) else total
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav, meta_file, out = Path(tmp) / "all.wav", Path(tmp) / "meta.txt", Path(tmp) / "out.mp3"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(bytes(pcm))
        lines = [";FFMETADATA1"] + [f"{k}={ffmeta(v)}" for k, v in meta.items()]
        if chapter_titles:
            for c in chapters:
                lines += ["[CHAPTER]", "TIMEBASE=1/1000",
                          f"START={round(c['start'] / RATE / tempo * 1000)}",
                          f"END={round(c['end'] / RATE / tempo * 1000)}",
                          f"title={ffmeta(chapter_titles[c['id']])}"]
        meta_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        filters = ([f"atempo={tempo}"] if tempo != 1.0 else []) + [LOUDNESS]
        run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-i", str(meta_file),
             "-map", "0:a", "-map_metadata", "1", "-map_chapters", "1" if chapter_titles else "-1",
             "-af", ",".join(filters), "-ar", str(RATE), "-ac", "1",
             "-c:a", "libmp3lame", "-b:a", MP3_BITRATE, "-id3v2_version", "3", str(out)])
        shutil.move(str(out), str(target))
    expected = total / RATE / tempo
    measured = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(target)]))
    if abs(measured - expected) > 0.5:
        print(f"Warning: {target.name} is {measured:.1f} s long, expected {expected:.1f} s")
    return {"seconds": round(measured, 2),
            "chapters": [{"id": c["id"], "title": (chapter_titles or {}).get(c["id"], c["id"]),
                          "start": round(c["start"] / RATE / tempo, 3),
                          "end": round(c["end"] / RATE / tempo, 3)} for c in chapters],
            "turns": timeline}


# ---------------------------------------------------------------- commands

ROLES = {"A": "presents", "B": "examines"}
DESCRIPTION = ("Paper podcast for listening instead of reading. The chapters up to the assessment present "
               "the paper neutrally and close to its wording; only the final chapter relates it to the "
               "listener. Verbatim quotes are checked against the PDF. Not a substitute for reading notes.")
VIDEO_DESCRIPTION = ("Explainer-video voice-over with one narrator. Verbatim quotes are checked against the PDF. "
                     "Not a substitute for reading notes.")


def meta_of(key: str) -> dict:
    """Title and short line for ID3 tags and episode.json: source.json first, then the podcast dossier,
    then the key itself."""
    src = C.source_meta(key)
    bib: dict = {}
    dossier = C.podcast_dir(key) / "dossier.json"
    if dossier.exists():
        try:
            bib = json.loads(dossier.read_text(encoding="utf-8")).get("bibliographic", {})
        except ValueError:
            bib = {}
    title = (src.get("title") or bib.get("title") or "").strip()
    authors = (src.get("authors") or bib.get("authors") or "").strip()
    year = str(src.get("year") or bib.get("year") or "").strip()
    venue = (src.get("venue") or bib.get("venue") or "").split(",")[0].strip()
    if not title:
        return {"title": key, "short": key, "year": year, "subtitle": src.get("subtitle") or key}
    short = " ".join(x for x in (C.authors_short(authors), year) if x) or (venue or key)
    subtitle = src.get("subtitle") or (short + (f" · {venue}" if venue and venue not in short else ""))
    return {"title": title, "short": short, "year": year, "subtitle": subtitle}


def id3(key: str, kind: str) -> dict:
    m = meta_of(key)
    return {"title": f"{m['short']}: {m['title']}" if m["short"] != m["title"] else m["title"],
            "artist": f"Explainers, {kind}", "album": kind, "date": m["year"], "comment": f"key {key}"}


def missing_voices(plan: dict[str, list[Turn]]) -> dict[str, list[str]]:
    """Per pair, the names of its voices that are not in the account (read-only lookups, free).
    Only asked when something is not cached, like the cost guard."""
    if all(cached(t) for turns in plan.values() for t in turns):
        return {}
    key = api_key()
    known: dict[str, bool] = {}
    gaps = {}
    for name, turns in plan.items():
        names = []
        for vid, vname in sorted({(t.voice_id, t.voice_name) for t in turns}):
            if vid not in known:
                known[vid] = not C.eleven_get(f"/v1/voices/{vid}", key)[1]
            if not known[vid]:
                names.append(vname)
        if names:
            gaps[name] = names
    return gaps


def probe(key: str, cfg: dict, args) -> None:
    chapters = load_script(key)
    p = cfg["probe"]
    first, last = p["turns"]
    chosen = [n.strip() for n in args.pair.split(",") if n.strip()] if args.pair else list(cfg["pairs"])
    unknown = [n for n in chosen if n not in cfg["pairs"]]
    if unknown:
        sys.exit(f"unknown pair(s) {', '.join(unknown)}; voices.json has {', '.join(cfg['pairs'])}")
    plan = {}
    for name in chosen:
        turns = [t for t in spoken_turns(chapters, cfg["pairs"][name], cfg)
                 if t.chapter == p["chapter"] and first <= t.index <= last]
        if not turns:
            sys.exit(f"chapter {p['chapter']} has no turns {first}-{last}; change voices.json \"probe\"")
        plan[name] = turns
    # Library voices (added from the ElevenLabs Voice Library) are only usable once they are in the
    # account's My Voices. Such pairs are skipped with a warning instead of failing the whole probe.
    for name, names in missing_voices(plan).items():
        print(f"Skipping pair {name}: {', '.join(names)} not in your account (My Voices). Add the voice from "
              "the ElevenLabs Voice Library, or remove the pair from explainers/voices.json")
        del plan[name]
    if not plan:
        sys.exit("No pair left whose voices are all in your account; nothing generated")
    everything = [t for turns in plan.values() for t in turns]
    todo, multiplier, key_ = guard(everything, cfg, args)
    if todo:
        synthesize(todo, cfg, key_, multiplier)
    out = C.podcast_dir(key) / "voice-probe"
    tags = id3(key, "paper podcast")
    for name, turns in plan.items():
        for tempo in p["tempos"]:
            target = out / f"{name}_tempo-{tempo:.2f}.mp3"
            r = assemble(turns, cfg, tempo, target, {**tags, "title": f"Voice probe {name}, tempo {tempo:.2f}"}, None)
            print(f"{C.rel(target)}  {r['seconds']:.1f} s")


def render(folder: Path, chapters: list[dict], turns: list[Turn], cfg: dict, tempo: float, tags: dict,
           info: dict) -> None:
    """Synthesised turns -> folder/episode.mp3 + episode.json (info first, then settings and timings)."""
    target = folder / "episode.mp3"
    r = assemble(turns, cfg, tempo, target, tags, {c["id"]: c["title"] for c in chapters})
    (folder / "episode.json").write_text(json.dumps({
        **info, "model": cfg["model"], "voice_settings": cfg["voice_settings"], "tempo": tempo,
        "pause_s": cfg["pause_s"], "characters_spoken": sum(len(t.text) for t in {t.key: t for t in turns}.values()),
        "created": datetime.now().isoformat(timespec="seconds"), **r,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{C.rel(target)}  {r['seconds'] / 60:.1f} min, {len(r['chapters'])} chapters")
    for c in r["chapters"]:
        print(f"  {time.strftime('%H:%M:%S', time.gmtime(c['start']))}  {c['title']}")


def episode(key: str, cfg: dict, args) -> None:
    name = args.pair or cfg["episode"]["pair"]
    if not name or name not in cfg["pairs"]:
        sys.exit(f"No voice pair chosen; --pair {'|'.join(cfg['pairs'])} or voices.json episode.pair")
    tempo = args.tempo or cfg["episode"]["tempo"]
    chapters = load_script(key)
    turns = spoken_turns(chapters, cfg["pairs"][name], cfg)
    print(f"Episode {key}, pair {name}, tempo {tempo:.2f}")
    todo, multiplier, key_ = guard(turns, cfg, args)
    if todo:
        synthesize(todo, cfg, key_, multiplier)
    pair = cfg["pairs"][name]
    meta = meta_of(key)
    # "slug" (read by the larvis-oss upload scripts) and "bibkey" (an alias) repeat "key".
    render(C.podcast_dir(key), chapters, turns, cfg, tempo, id3(key, "paper podcast"), {
        "key": key, "slug": key, "bibkey": key, "file": "episode.mp3", "title": meta["title"], "subtitle": meta["subtitle"],
        "description": DESCRIPTION, "pair": name,
        "voices": {s: {"name": v["name"], "role": ROLES.get(s, ""), "voice_id": v["voice_id"]}
                   for s, v in pair.items()}})


def voices(cfg: dict) -> dict[str, dict]:
    """Every single voice of voices.json "pairs", by lower-case name."""
    return {v["name"].lower(): v for pair in cfg["pairs"].values() for v in pair.values()}


def video(key: str, cfg: dict, args) -> None:
    pool = voices(cfg)
    names = ", ".join(v["name"] for v in pool.values())
    chosen = args.voice or (cfg.get("video") or {}).get("voice")
    if not chosen:
        sys.exit(f"No voice chosen; --voice {names}")
    voice = pool.get(chosen.lower())
    if not voice:
        sys.exit(f"Voice {chosen} is not in voices.json; choose from: {names}")
    tempo = args.tempo or (cfg.get("video") or {}).get("tempo") or cfg["episode"]["tempo"]
    chapters = load_script(key, video=True)
    speakers = {t["speaker"] for c in chapters for t in c["turns"]}
    if speakers != {"A"}:
        sys.exit(f"A video script has exactly one narrator (speaker A); this one has {sorted(speakers)}")
    turns = spoken_turns(chapters, {"A": voice}, cfg)
    estimate = json.loads((C.video_dir(key) / "check.json").read_text(encoding="utf-8")).get("minutes_estimate")
    print(f"Video {key}, voice {voice['name']}, tempo {tempo:.2f}, estimated {estimate} min")
    todo, multiplier, key_ = guard(turns, cfg, args)
    if todo:
        synthesize(todo, cfg, key_, multiplier)
    meta = meta_of(key)
    render(C.video_dir(key), chapters, turns, cfg, tempo, id3(key, "explainer video"), {
        "key": key, "slug": key, "bibkey": key, "file": "episode.mp3", "title": meta["title"], "subtitle": meta["subtitle"],
        "description": VIDEO_DESCRIPTION, "voice": voice["name"],
        "voices": {"A": {"name": voice["name"], "role": "narrates", "voice_id": voice["voice_id"]}}})


def load_config() -> dict:
    path = C.config_file("voices.json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"{path} is not valid JSON: {e}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["probe", "episode", "video"])
    ap.add_argument("key", help="slug of the source (explainers/<key>/)")
    ap.add_argument("--pair", help="episode: voice pair from voices.json; probe: only these pairs, comma-separated "
                    "(default: every pair whose voices are in your account)")
    ap.add_argument("--voice", help="video: one voice from voices.json, by name (default: video.voice)")
    ap.add_argument("--tempo", type=float, help="0.8 to 1.25 (default from voices.json)")
    ap.add_argument("--dry-run", action="store_true", help="only show cost and quota; generates nothing")
    ap.add_argument("--confirm", type=int, help="the approved character count; must match exactly")
    args = ap.parse_args()
    C.check_key(args.key)
    if args.tempo is not None and not 0.8 <= args.tempo <= 1.25:
        sys.exit("--tempo between 0.8 and 1.25")
    cfg = load_config()
    # One run at a time: two runs would both bill the same uncached turns.
    CACHE.mkdir(parents=True, exist_ok=True)
    lock = open(CACHE / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Another voice-over run is in progress; nothing generated")
    {"probe": probe, "episode": episode, "video": video}[args.command](args.key, cfg, args)


if __name__ == "__main__":
    main()
