#!/usr/bin/env python3
"""Word timings for a voiced explainer video: words.json with start and end of every script word.

    python3 words.py <key> [--model small.en]

Runs after `podcast/voice.py video <key>` and costs nothing: it reads the turn WAVs from the voice
cache (explainers/_cache/<hash>.wav, the hashes listed in explainers/<key>/video/episode.json),
transcribes each turn locally with faster-whisper (word timestamps) and aligns the recognised words to
the known turn text of script.json. Output explainers/<key>/video/words.json:

    {"key", "bibkey", "model", "tempo", "turns": [{"chapter", "turn", "key", "start", "end", "matched",
      "words": [{"word", "start", "end", "matched"}]}]}

- `word` is the script token exactly as split at whitespace from the turn text («» and punctuation
  kept), so " ".join(words) == the turn text and a word can be mapped back by its index.
- Times are seconds of the finished episode.mp3: turn start from episode.json plus the time in the
  turn WAV divided by the tempo (atempo scales time linearly).
- matched=true: the word was recognised and carries whisper's own timestamps. matched=false: whisper
  heard it differently (a number, an abbreviation spoken via pronunciation.json) or not at all; its time
  is shared out by length within the recognised span that stood in its place, or interpolated between
  the neighbouring matched words. The turn's `matched` is the share of matched words.
- Pauses measured in the waveform (ffmpeg silencedetect) override whisper at their edges: the word
  before a pause ends where the silence starts, the word after it starts where the silence ends. These
  sentence and clause starts are exact; times inside a run of speech are whisper's (about 0.1 s).
- The script must still be the one that was voiced: every turn's cache key, recomputed from script.json,
  must equal the key in episode.json; otherwise the run stops (voice the script again first).

faster-whisper and numpy come from the explainers Python (EXPLAINERS_PYTHON, else
~/.local/share/explainers/venv; see scripts/requirements.txt). Started with another Python, the script
re-executes itself with that one. The Whisper model must already be in the local Hugging Face cache
(nothing is downloaded here); doctor.py --fetch-whisper downloads it once, free of charge.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "podcast"))
import common as C  # noqa: E402

if C.help_only():
    WhisperModel = None  # --help works without the explainers Python
    np = None
else:
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        C.reexec_in_venv("faster-whisper / numpy")

import voice as V  # noqa: E402  (cache paths, spoken form and cache key; no request on import)

DEFAULT_MODEL = "small.en"
# A pause is at least SILENCE_MIN_S below SILENCE_DB; boundaries move onto it from at most SNAP_MAX_S away.
SILENCE_DB = -35
SILENCE_MIN_S = 0.15
SNAP_MAX_S = 0.8
_NORM = re.compile(r"[^a-z0-9]")


def norm(word: str) -> str:
    return _NORM.sub("", word.lower())


def load_model(name: str) -> "WhisperModel":
    try:
        return WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True)
    except Exception as e:  # noqa: BLE001  (missing model files surface as various errors)
        sys.exit(f"Whisper model {name} is not in the local cache ({e}); nothing downloaded. Fetch it once with "
                 f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/doctor.py" --fetch-whisper')


def recognise(model: "WhisperModel", wav: Path) -> list[dict]:
    """Recognised words with times in seconds of the turn WAV.

    The audio is decoded with ffmpeg, not by faster-whisper: its own decoder (PyAV) fails with some
    PyAV versions (open() got an unexpected keyword argument 'metadata_errors')."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segments, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), language="en", word_timestamps=True, beam_size=5,
                                   condition_on_previous_text=False, vad_filter=False)
    return [{"w": w.word.strip(), "start": w.start, "end": w.end}
            for s in segments for w in (s.words or []) if norm(w.word)]


def _share(tokens: list[str], start: float, end: float) -> list[tuple[float, float]]:
    """Split [start, end] over tokens in proportion to their length."""
    weights = [len(norm(t)) + 1 for t in tokens]
    total, out, t = sum(weights), [], start
    for w in weights:
        nxt = t + (end - start) * w / total
        out.append((t, nxt))
        t = nxt
    return out


def align(tokens: list[str], heard: list[dict], duration: float) -> list[dict]:
    """Script tokens -> [{word, start, end, matched}] in seconds of the turn WAV."""
    a, b = [norm(t) for t in tokens], [norm(h["w"]) for h in heard]
    out: list[dict | None] = [None] * len(tokens)
    gaps = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                h = heard[j1 + k]
                out[i1 + k] = {"word": tokens[i1 + k], "start": h["start"], "end": h["end"], "matched": True}
        elif op == "replace":
            # Same letters split differently ("knowledge-based" heard as "knowledge" "-based") is a match.
            same = "".join(a[i1:i2]) == "".join(b[j1:j2])
            for k, (s, e) in enumerate(_share(tokens[i1:i2], heard[j1]["start"], heard[j2 - 1]["end"])):
                out[i1 + k] = {"word": tokens[i1 + k], "start": s, "end": e, "matched": same}
        elif op == "delete":
            gaps.append((i1, i2))
    for i1, i2 in gaps:  # words nobody heard: between the neighbours that were placed
        lo = out[i1 - 1]["end"] if i1 > 0 and out[i1 - 1] else 0.0
        hi = next((o["start"] for o in out[i2:] if o), duration)
        for k, (s, e) in enumerate(_share(tokens[i1:i2], lo, max(lo, hi))):
            out[i1 + k] = {"word": tokens[i1 + k], "start": s, "end": e, "matched": False}
    return out  # type: ignore[return-value]


def pauses(wav: Path) -> list[tuple[float, float]]:
    """Silent stretches of the turn WAV (ffmpeg silencedetect), in seconds."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(wav), "-af",
                        f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN_S}", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends))


def snap(words: list[dict], silent: list[tuple[float, float]], duration: float) -> int:
    """Moves word boundaries next to a measured pause onto the pause edges; returns how many moved.

    Whisper's word times are off by about a tenth of a second (its start tends late, its end early).
    At a pause the waveform itself says where speech stops and starts again, and these are the
    sentence and clause starts an animation cuts on. A pause is assigned to the boundary between two
    words whose whisper times lie closest to it, and only if both lie within SNAP_MAX_S."""
    moved = 0
    for s0, s1 in silent:
        if s0 <= 0.01:  # leading silence: the first word starts where it ends
            if words and abs(words[0]["start"] - s1) <= SNAP_MAX_S:
                words[0]["start"], moved = s1, moved + 1
            continue
        if s1 >= duration - 0.01:  # trailing silence
            if words and abs(words[-1]["end"] - s0) <= SNAP_MAX_S and s0 > words[-1]["start"]:
                words[-1]["end"], moved = s0, moved + 1
            continue
        k = min(range(len(words) - 1), default=None,
                key=lambda i: abs(words[i]["end"] - s0) + abs(words[i + 1]["start"] - s1))
        if k is None or abs(words[k]["end"] - s0) > SNAP_MAX_S or abs(words[k + 1]["start"] - s1) > SNAP_MAX_S:
            continue
        if s0 > words[k]["start"] and s1 < words[k + 1]["end"]:
            words[k]["end"], words[k + 1]["start"], moved = s0, s1, moved + 1
    return moved


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", help="slug of the video (explainers/<key>/video/)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="faster-whisper model in the local cache")
    args = ap.parse_args()
    folder = C.video_dir(args.key)
    ep_file, script_file = folder / "episode.json", folder / "script.json"
    if not ep_file.exists():
        sys.exit(f"{C.rel(ep_file)} is missing; first voice it: python3 \"${{CLAUDE_PLUGIN_ROOT}}/scripts/podcast/voice.py\" video {args.key}")
    episode = json.loads(ep_file.read_text(encoding="utf-8"))
    chapters = json.loads(script_file.read_text(encoding="utf-8"))["chapters"]
    cfg = {"model": episode["model"], "voice_settings": episode["voice_settings"]}
    voice = episode["voices"]["A"]
    spoken = V.spoken_turns(chapters, {"A": voice}, cfg)
    if [t.key for t in spoken] != [t["key"] for t in episode["turns"]]:
        sys.exit("script.json is no longer the voiced script (cache keys differ from episode.json); "
                 f"voice it again first: voice.py video {args.key} --voice {voice['name']}")
    texts = {(c["id"], i): t["text"] for c in chapters for i, t in enumerate(c["turns"])}
    tempo = episode["tempo"]
    model = load_model(args.model)
    turns, total_words, total_matched = [], 0, 0
    for n, t in enumerate(episode["turns"], 1):
        wav = V.CACHE / f"{t['key']}.wav"
        if not wav.exists():
            sys.exit(f"turn WAV missing in the cache: {wav}")
        tokens = texts[(t["chapter"], t["turn"])].split()
        raw = t["seconds"] * tempo
        words = align(tokens, recognise(model, wav), raw)
        snap(words, pauses(wav), raw)
        matched = sum(w["matched"] for w in words)
        total_words, total_matched = total_words + len(words), total_matched + matched
        for w in words:
            w["start"] = round(t["start"] + w["start"] / tempo, 3)
            w["end"] = round(min(t["start"] + w["end"] / tempo, t["start"] + t["seconds"]), 3)
        turns.append({"chapter": t["chapter"], "turn": t["turn"], "key": t["key"], "start": t["start"],
                      "end": round(t["start"] + t["seconds"], 3), "matched": round(matched / len(words), 3),
                      "words": words})
        print(f"[{n}/{len(episode['turns'])}] {t['chapter']}#{t['turn']}: {matched}/{len(words)} words recognised",
              flush=True)
    out = folder / "words.json"
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"key": args.key, "bibkey": args.key, "model": f"faster-whisper {args.model}", "tempo": tempo,
                               "turns": turns}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(out)
    print(f"{C.rel(out)}: {total_matched}/{total_words} words recognised directly "
          f"({total_matched / total_words:.1%}), the rest interpolated")


if __name__ == "__main__":
    main()
