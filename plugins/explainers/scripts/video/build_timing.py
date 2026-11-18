#!/usr/bin/env python3
"""Builds timing.json for one explainer video: when each turn is spoken and when each storyboard cue falls.

The Remotion scenes never hard-code frames. They ask "turn i of this scene" and "the moment the
narrator says <phrase>", and both answers come from timing.json. Rebuilding this file re-times the
whole video, so the same scenes work before and after the voice-over exists.

Two sources for turn times:

  estimate (default)  No audio yet. Each turn lasts words / 150 wpm; 0.4 s pause between turns,
                      1.4 s between chapters (the same pauses the podcast voice pipeline inserts).
  episode             --episode path/to/episode.json from the voice pipeline
                      (turns:[{chapter,turn,speaker,key,start,seconds}], chapters:[{id,title,start,end}]).
                      Turn start and length are taken as measured.

Cue times: a cue is a literal phrase from the turn text (storyboard `animation[].at`, plus the extra
phrases a scene asks for in the video's extra_cues.json). Two methods:

  char_share  turn start + turn length x the phrase's character position / turn length in characters.
              Used for the estimate, and for an episode without word timings.
  words       --words path/to/words.json from video/words.py: the cue takes the start time of
              the phrase's first word. words.json lists every whitespace token of the turn text in order
              ({"turns":[{"chapter","turn","words":[{"word","start","end","matched"}]}]}, seconds of
              the finished episode), so the phrase's first word is found by its token index. A turn
              whose token count does not match the script falls back to char_share and is reported.

Usage (<key> = the slug; a path to the video folder works too):
  python3 build_timing.py <key>                       estimate, before the voice-over
  python3 build_timing.py <key> --voiced              = --episode and --words of explainers/<key>/video/
  python3 build_timing.py <key> --episode .../episode.json [--words .../words.json]

Inputs in explainers/<key>/video/: script.json, storyboard.json. Optional extra cues:
<workspace>/remotion/src/videos/<key>/extra_cues.json ({scene_id: {scene_turn_index: [phrase, ...]}}).
Output: explainers/<key>/video/timing.json. Run it through remotion/with-render-lock.sh while another
render may be reading timing.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

WORDS_PER_MINUTE = 150
PAUSE_TURN = 0.4
PAUSE_CHAPTER = 1.4
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common as C  # noqa: E402


def words(text: str) -> int:
    return len(re.findall(r"\S+", text))


def load(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", help="slug of the video, or a path to explainers/<key>/video")
    ap.add_argument("--voiced", action="store_true", help="use episode.json and words.json of the video folder")
    ap.add_argument("--episode", type=Path, help="episode.json of the voice-over (measured turn times)")
    ap.add_argument("--words", type=Path, help="words.json from video/words.py (needs --episode)")
    ap.add_argument("--extra", type=Path, help="extra_cues.json (default: remotion/src/videos/<key>/)")
    args = ap.parse_args()

    if "/" in args.key or Path(args.key).is_dir():
        paper_dir = Path(args.key).resolve()
        paper = paper_dir.parent.name if paper_dir.name == "video" else paper_dir.name
    else:
        paper = C.check_key(args.key)
        paper_dir = C.video_dir(paper)
    if args.voiced:
        args.episode = args.episode or paper_dir / "episode.json"
        args.words = args.words or paper_dir / "words.json"
        for f in (args.episode, args.words):
            if not f.exists():
                sys.exit(f"{f} is missing (--voiced needs the voice-over and words.py first)")
    for f in ("script.json", "storyboard.json"):
        if not (paper_dir / f).exists():
            sys.exit(f"{paper_dir / f} is missing")
    script = load(paper_dir / "script.json")
    board = load(paper_dir / "storyboard.json")
    extra_path = args.extra or C.remotion_dir() / "src" / "videos" / paper / "extra_cues.json"
    extra = load(extra_path) if extra_path.exists() else {}

    if args.words and not args.episode:
        sys.exit("--words needs --episode (word times belong to one voiced episode)")
    word_times = {}
    if args.words:
        word_times = {(t["chapter"], t["turn"]): t["words"] for t in load(args.words)["turns"]}
    fallbacks = []

    board_by_turn = {(e["chapter"], e["turn"]): e for e in board}
    measured = None
    if args.episode:
        ep = load(args.episode)
        measured = {(t["chapter"], t["turn"]): t for t in ep["turns"]}

    turns, chapters = [], []
    clock = 0.0
    scene_turn_count: dict[str, int] = {}
    errors = []
    for ci, chapter in enumerate(script["chapters"]):
        ch_start = None
        for ti, turn in enumerate(chapter["turns"]):
            key = (chapter["id"], ti)
            text = turn["text"]
            if measured is not None:
                m = measured.get(key)
                if m is None:
                    errors.append(f"episode.json has no turn {key}")
                    continue
                start, seconds = float(m["start"]), float(m["seconds"])
            else:
                if turns:
                    clock += PAUSE_CHAPTER if ti == 0 else PAUSE_TURN
                start, seconds = clock, words(text) / WORDS_PER_MINUTE * 60
                clock = start + seconds
            if ch_start is None:
                ch_start = start

            entry = board_by_turn.get(key)
            if entry is None:
                errors.append(f"storyboard.json has no turn {key}")
                continue
            scene_id = entry["scene_id"]
            scene_index = scene_turn_count.get(scene_id, 0)
            scene_turn_count[scene_id] = scene_index + 1

            phrases = [a["at"] for a in entry.get("animation", [])]
            phrases += extra.get(scene_id, {}).get(str(scene_index), [])
            cues = []
            for phrase in dict.fromkeys(phrases):
                n = text.count(phrase)
                if n != 1:
                    errors.append(f"{scene_id} turn {scene_index}: cue {phrase!r} occurs {n}x in the text")
                    continue
                pos = text.index(phrase)
                share = pos / len(text)
                t_cue = start + share * seconds
                words_here = word_times.get(key)
                if words_here is not None:
                    if len(words_here) == len(text.split()):
                        idx = len(text[:pos].split())
                        if pos > 0 and not text[pos - 1].isspace():
                            idx -= 1  # phrase starts inside a token
                        t_cue = float(words_here[idx]["start"])
                    elif key not in fallbacks:
                        fallbacks.append(key)
                cues.append({"at": phrase, "share": round(share, 4), "t": round(t_cue, 3)})

            turns.append({
                "chapter": chapter["id"], "turn": ti, "scene_id": scene_id, "scene_turn": scene_index,
                "kind": entry.get("kind"), "speaker": turn.get("speaker"),
                "start": round(start, 3), "seconds": round(seconds, 3), "words": words(text),
                "cues": cues,
            })
        end = turns[-1]["start"] + turns[-1]["seconds"] if turns else 0.0
        chapters.append({"id": chapter["id"], "title": chapter["title"], "start": round(ch_start or 0.0, 3),
                         "end": round(end, 3)})

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    scenes: list[dict] = []
    for i, t in enumerate(turns):
        if not scenes or scenes[-1]["id"] != t["scene_id"]:
            if any(s["id"] == t["scene_id"] for s in scenes):
                print(f"scene {t['scene_id']} is not contiguous", file=sys.stderr)
                return 1
            scenes.append({"id": t["scene_id"], "turns": [], "start": t["start"]})
        scenes[-1]["turns"].append(i)
        scenes[-1]["end"] = round(t["start"] + t["seconds"], 3)

    out = {
        "paper": paper,
        "key": paper,
        "source": "episode" if measured is not None else "estimate",
        "cue_method": "words" if word_times else "char_share",
        "params": {"words_per_minute": WORDS_PER_MINUTE, "pause_turn": PAUSE_TURN, "pause_chapter": PAUSE_CHAPTER},
        "seconds": round(turns[-1]["start"] + turns[-1]["seconds"], 3),
        "chapters": chapters,
        "scenes": scenes,
        "turns": turns,
    }
    for key in fallbacks:
        print(f"words.json: token count of turn {key} differs from the script, cues use char_share", file=sys.stderr)
    target = paper_dir / "timing.json"
    target.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{C.rel(target)}: {out['source']}, {len(turns)} turns, {len(scenes)} scenes, {out['seconds'] / 60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
