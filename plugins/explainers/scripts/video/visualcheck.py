#!/usr/bin/env python3
"""Image gate for an explainer video: measured weaknesses of the picture, with time and scene.

    python3 visualcheck.py <key> [--source auto|package|master|stills] [--frames]

Reads the finished picture and measures what a viewer would notice, without any model:
  - standing picture: hardly a pixel changes for STATIC_WARN_S or longer (STYLE.md: a fully still
    picture longer than a second is a fault; a slow drift counts as movement),
  - near-empty picture: almost no drawn lines or text (a black or blank frame),
  - unused area: UNUSED_WARN or more of the drawing area (left of the bullet column when the column
    is in use, inside the safe margins; 60 px cells) lies farther than one cell from anything drawn,
    for UNUSED_S or longer; this is the measurable side of empty stripes and of figures drawn too
    small in a long shot (title turns are exempt; the largest empty rectangle is reported alongside),
  - dense picture: line density above DENSE_WARN for DENSE_S or longer in a turn of the real world
    (crowded final pictures and tables; metaphor scenery is dense by design and exempt),
  - cut at the edge: strong lines touching the outermost pixels of the frame for a second or longer,
    only in scenes of the real world (metaphor scenes run sea and sky across the edge on purpose),
  - structure: every scene of timing.json has its own component in video.ts (otherwise the placeholder
    renders), the picture is not shorter than the voice-over,
  - on-screen text against the storyboard (static, from the scene files in
    remotion/src/videos/<key>/): every number shown must occur in that scene's
    storyboard entries, every Quote must stand word for word in the script, and every storyboard bullet
    should find its text in the scene file.

Source of the picture, in this order (--source auto): the encoded explainers/<key>/video/package/video.mp4
(what viewers get), the master render remotion/out/<key>.mp4, or stills rendered every second through
remotion/with-render-lock.sh (slow; standing pictures are then only seen to the second).
Frames are read with ffmpeg at 480x270 grey, SAMPLE_FPS per second.

Writes explainers/<key>/video/visualcheck.json and prints the warning list. With --frames it also
writes one still per warning (1920 px, from the source video) to
remotion/out/check/<key>/visual/, named by time, for the person or agent who judges.
Exit status 1 only for hard errors: a scene without component, a picture shorter than the sound or
older than a scene file, timing.json or episode.mp3 (the gate would judge an old render), a near-empty
picture for EMPTY_HARD_S or longer, a standing picture for STATIC_HARD_S or longer, or a Quote that is
not in the script. Everything else is a warning for the acceptance, including a Quote whose text is not
a string in the scene file. visualcheck.json says "running" while a run is under way; only the exit code
of a finished run counts.
Thresholds were calibrated on three finished 12 to 15 minute explainer videos. numpy comes from the
explainers Python (see words.py).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common as C  # noqa: E402

if C.help_only():
    np = None  # --help works without the explainers Python
else:
    try:
        import numpy as np
    except ImportError:
        C.reexec_in_venv("numpy")

REMOTION = C.remotion_dir()
LEAD_IN = 0.6                       # kit/timing.ts: a scene starts this long before its first word
W, H = 480, 270                     # analysis size; 1 px here = 4 px at 1080p
SAMPLE_FPS = 5
EDGE_LEVEL = 24                     # grey-level step that counts as a drawn line or letter
CHANGE_LEVEL = 6                    # grey-level change that counts as movement
STATIC_SHARE = 0.0004               # share of changed pixels below which a step counts as standing
STATIC_WARN_S = 2.0
STATIC_HARD_S = 10.0
EMPTY_INK = 0.004                   # line density of a near-empty picture
EMPTY_WARN_S = 1.0
EMPTY_HARD_S = 3.0
UNUSED_WARN = 0.50                  # share of the drawing area farther than one cell from anything drawn
UNUSED_S = 6.0
DENSE_WARN = 0.11                   # line density of the whole picture
DENSE_S = 4.0
BORDER_PX = 2                       # outermost pixels (8 px at 1080p)
BORDER_MIN = 10                     # line pixels on one side that make a cut (a line crossing the edge gives fewer)
BORDER_S = 1.0
GRID = 32                           # cells across (60 px at 1080p), 18 down
COLUMN_LEFT = 1260 / 1920           # bullet column of kit/Bullets.tsx (COLUMN.left 1270)
COLUMN_TEXT = 1330 / 1920
METAPHOR_KINDS = {"metaphor-story", "mapping"}


# ---------------------------------------------------------------- frames

def frames_from_video(path: Path, fps: float):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H}:flags=area,format=gray",
           "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = W * H
    n = 0
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield n / fps, np.frombuffer(buf, dtype=np.uint8).reshape(H, W)
        n += 1
    p.wait()


def stills_source(key: str, tmp: Path) -> Path:
    """Renders one still per second through the render lock and joins them into a 1 fps video."""
    subprocess.run(["./with-render-lock.sh", "node", "stills.mjs", key, "--every", "1", "--scale", "0.25",
                    "--out", str(tmp)], cwd=REMOTION, check=True)
    out = tmp / "stills.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-pattern_type", "glob", "-i",
                    str(tmp / "f*.png"), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def largest_empty_rect(occ: "np.ndarray") -> int:
    """Area in cells of the largest all-False rectangle of a boolean grid (histogram method)."""
    best = 0
    heights = np.zeros(occ.shape[1], dtype=int)
    for row in occ:
        heights = np.where(row, 0, heights + 1)
        stack: list[int] = []
        for i in range(len(heights) + 1):
            h = heights[i] if i < len(heights) else 0
            while stack and heights[stack[-1]] >= h:
                top = heights[stack.pop()]
                left = stack[-1] + 1 if stack else 0
                best = max(best, top * (i - left))
            stack.append(i)
    return best


def measure(frame: "np.ndarray", prev: "np.ndarray | None") -> dict:
    f = frame.astype(np.int16)
    gx = np.abs(np.diff(f, axis=1))[:-1, :]
    gy = np.abs(np.diff(f, axis=0))[:, :-1]
    edge = np.maximum(gx, gy) > EDGE_LEVEL
    edge = np.pad(edge, ((0, 1), (0, 1)))
    cw = W // GRID
    rows = H // cw
    cells = edge[: rows * cw, : GRID * cw].reshape(rows, cw, GRID, cw).sum(axis=(1, 3))
    occ = cells >= 3
    col_from = int(COLUMN_TEXT * GRID)
    column = bool(occ[2:12, col_from:].any())
    right = int(COLUMN_LEFT * GRID) if column else GRID - 1
    area = occ[1:rows - 1, 1:right]
    near = area.copy()                 # a cell next to a drawn cell counts as used (spacing, margins)
    near[1:, :] |= area[:-1, :]
    near[:-1, :] |= area[1:, :]
    near[:, 1:] |= near[:, :-1].copy()
    near[:, :-1] |= near[:, 1:].copy()
    unused = 1.0 - float(near.mean())
    empty = largest_empty_rect(area) / area.size
    b = BORDER_PX
    border = {"top": int(edge[:b, :].sum()), "bottom": int(edge[-b - 1:-1, :].sum()),
              "left": int(edge[:, :b].sum()), "right": int(edge[:, -b - 1:-1].sum())}
    change = 1.0 if prev is None else float((np.abs(f - prev.astype(np.int16)) > CHANGE_LEVEL).mean())
    return {"ink": float(edge.mean()), "empty": float(empty), "unused": unused, "column": column, "border": border, "change": change}


# ---------------------------------------------------------------- on-screen text

def scene_files(key: str) -> dict[str, Path]:
    folder = REMOTION / "src" / "videos" / key
    if not (folder / "video.ts").exists():
        sys.exit(f"{C.rel(folder / 'video.ts')} is missing; the video's scenes are registered there")
    paper = (folder / "video.ts").read_text(encoding="utf-8")
    paper = re.sub(r"/\*.*?\*/", "", paper, flags=re.S)
    paper = re.sub(r"(?<![:'\"])//.*$", "", paper, flags=re.M)
    imports = dict(re.findall(r"import\s*\{\s*(\w+)\s*\}\s*from\s*'\./scenes/(\w+)'", paper))
    block = paper[paper.find("scenes:"):]
    block = block[: block.find("}") + 1]
    out = {}
    for sid, comp in re.findall(r"'([\w-]+)'\s*:\s*(\w+)", block):
        if comp in imports:
            out[sid] = folder / "scenes" / f"{imports[comp]}.tsx"
    return out


STRING = re.compile(r"""(?<![\w.])(?:'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\]|\\.)*)`)""")
CODE_WORDS = {"start", "end", "middle", "none", "round", "butt", "linear", "smooth", "fade", "pan", "rise",
              "dive", "laptop", "headset", "cap", "compass", "wrench", "pencil", "list", "hold", "transparent"}


def screen_strings(src: str) -> list[str]:
    """String literals of a scene file that can end up on screen (no imports, cues, colours, paths)."""
    src = re.sub(r"^import\b.*?;\s*$", "", src, flags=re.M | re.S)
    src = re.sub(r"\b(?:cue|cueEnd)\(\s*\d+\s*,\s*(['\"`]).*?\1\s*\)", "", src)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"(?<![:'\"])//.*$", "", src, flags=re.M)
    out = []
    for m in STRING.finditer(src):
        s = next(g for g in m.groups() if g is not None)
        if "${" in s:
            s = re.sub(r"\$\{[^}]*\}", " ", s)
        t = s.strip()
        if re.fullmatch(r"[Mm][MmLlHhVvCcSsQqTtAaZz\d\s.,-]*", t):
            continue  # SVG path data
        if not t or t in CODE_WORDS or re.match(r"^(#|rgba?\(|url\(|(translate|scale|rotate|matrix)\()", t):
            continue
        if re.fullmatch(r"[\w-]+\.(tsx?|json|png|mp3)|[\d.\s,-]+px|[a-z]+[A-Z]\w*|[\d\s.,-]+|[a-z]+\d+[\w-]*", t):
            continue
        if not re.search(r"[A-Za-z0-9%]", t):
            continue
        out.append(t)
    return out


def numbers_in(text: str) -> set[str]:
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def flat(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def text_check(key: str, timing: dict, board: list[dict], script: dict) -> tuple[list[dict], list[str]]:
    warnings, hard = [], []
    files = scene_files(key)
    for sc in timing["scenes"]:
        if sc["id"] not in files:
            hard.append(f"{sc['id']}: no component in video.ts, the video shows the placeholder")
    turn_text = {(c["id"], i): t["text"] for c in script["chapters"] for i, t in enumerate(c["turns"])}
    script_flat = flat(" ".join(turn_text.values()))
    for sid, path in files.items():
        if not path.exists():
            hard.append(f"{sid}: scene file {path.name} is missing")
            continue
        src = path.read_text(encoding="utf-8")
        entries = [e for e in board if e["scene_id"] == sid]
        ref = " ".join(json.dumps({k: e.get(k) for k in ("bullets", "on_screen_text", "visual", "animation", "source", "maps_to")},
                                  ensure_ascii=False) for e in entries)
        ref_numbers = numbers_in(ref)
        strings = screen_strings(src)
        for s in strings:
            for n in numbers_in(s) - ref_numbers:
                if (len(n) == 1 and not re.search(re.escape(n) + r"\s*%", s)) or set(n) <= {"0", "."}:
                    continue  # single digits are mostly list markers or counters
                warnings.append({"scene": sid, "kind": "number not in the storyboard", "text": s, "detail": n})
        for tag in re.finditer(r"<Quote\b(.*?)/>", src, re.S):
            m = re.search(r"\btext=(?:\{\s*)?(?:(['\"`])(.*?)\1|([A-Za-z_]\w*)\s*\})", tag.group(1), re.S)
            q = None
            if m and m.group(2) is not None:
                q = m.group(2)
            elif m:
                const = re.search(r"\bconst\s+" + m.group(3) + r"\s*=\s*(['\"`])(.*?)\1", src, re.S)
                q = const.group(2) if const else None
            if q is None or "${" in q:
                warnings.append({"scene": sid, "kind": "quote not checkable", "text": tag.group(0)[:80],
                                 "detail": "the quote's text is not a string literal in the file; check by hand"})
                continue
            if len(flat(q)) >= 12 and flat(q.replace("…", " ").replace("...", " ")) not in script_flat:
                parts = [p for p in re.split(r"…|\.\.\.", q) if len(flat(p)) >= 8]
                if not parts or not all(flat(p) in script_flat for p in parts):
                    hard.append(f"{sid}: on-screen quote is not in the script like this: \"{q[:80]}\"")
        shown = flat(" ".join(strings))
        for e in entries:
            for b in e.get("bullets", []):
                words = [w for w in re.findall(r"[A-Za-z0-9%]+", b["text"]) if len(w) > 2 or w[0].isdigit()]
                hit = [w for w in words if flat(w) in shown]
                if words and len(hit) / len(words) < 0.6:
                    warnings.append({"scene": sid, "kind": "bullet missing on screen", "text": b["text"],
                                     "detail": f"{len(hit)}/{len(words)} words in the scene file"})
    return warnings, hard


# ---------------------------------------------------------------- runs

def runs(times: list[float], flags: list[bool], step: float, min_s: float) -> list[tuple[float, float]]:
    out, start = [], None
    if not times:
        return out
    for t, f in zip(times + [times[-1] + step], flags + [False]):
        if f and start is None:
            start = t
        elif not f and start is not None:
            if t - start >= min_s - 1e-6:
                out.append((start, t))
            start = None
    return out


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", help="slug of the video (explainers/<key>/video/)")
    ap.add_argument("--source", choices=["auto", "package", "master", "stills"], default="auto")
    ap.add_argument("--frames", action="store_true", help="one still per warning to remotion/out/check/<key>/visual/")
    args = ap.parse_args()

    vid = C.video_dir(args.key)
    timing = json.loads((vid / "timing.json").read_text(encoding="utf-8"))
    board = json.loads((vid / "storyboard.json").read_text(encoding="utf-8"))
    script = json.loads((vid / "script.json").read_text(encoding="utf-8"))
    bounds = [(0.0 if i == 0 else sc["start"] - LEAD_IN, sc["id"]) for i, sc in enumerate(timing["scenes"])]

    def scene_at(t: float) -> str:
        return [sid for start, sid in bounds if start <= t][-1]

    turn_starts = [(tr["start"] - LEAD_IN, tr["kind"]) for tr in timing["turns"]]

    def kind_at(t: float) -> str:
        kind = [k for start, k in turn_starts if start <= t]
        return kind[-1] if kind else ""

    def real_world(t: float) -> bool:
        """False while a metaphor turn is on screen (sea and sky run over the edge, scenery is dense)."""
        return kind_at(t) not in METAPHOR_KINDS

    candidates = {"package": vid / "package" / "video.mp4", "master": REMOTION / "out" / f"{args.key}.mp4"}
    order = ["package", "master"] if args.source == "auto" else [args.source]
    tmpdir = tempfile.TemporaryDirectory()
    source, fps = None, SAMPLE_FPS
    for name in order:
        if name in candidates and candidates[name].exists():
            source = (name, candidates[name])
            break
    if source is None and args.source in ("package", "master"):
        sys.exit(f"{C.rel(candidates[args.source])} is missing")
    if source is None:
        source, fps = ("stills", stills_source(args.key, Path(tmpdir.name))), 1
    result_file = vid / "visualcheck.json"
    if result_file.exists():  # a crash must not leave an older "ok" behind
        result_file.write_text(json.dumps({"verdict": "running"}) + "\n", encoding="utf-8")

    hard: list[str] = []
    if source[0] != "stills":
        # The picture must be newer than everything it is built from, or the gate judges an old video.
        inputs = [*(REMOTION / "src" / "videos" / args.key).rglob("*.ts*"), *(REMOTION / "src" / "videos" / args.key).rglob("*.json"),
                  vid / "timing.json", vid / "episode.mp3"]
        newer = [p.name for p in inputs if p.exists() and p.stat().st_mtime > source[1].stat().st_mtime]
        if newer:
            hard.append(f"{source[1].name} is older than {', '.join(sorted(newer)[:5])}: render and package again first")
    times, data, prev = [], [], None
    for t, frame in frames_from_video(source[1], fps):
        data.append(measure(frame, prev))
        times.append(t)
        prev = frame
    step = 1 / fps
    seconds = times[-1] + step if times else 0.0
    if not times:
        hard.append(f"no frames readable from {source[1]}")
    if source[0] != "stills" and seconds + 0.1 < timing["seconds"]:
        hard.append(f"picture ({seconds:.1f} s) shorter than the voice-over ({timing['seconds']:.1f} s)")

    warnings: list[dict] = []

    def add(kind: str, a: float, b: float, detail: str, is_hard: bool = False) -> None:
        w = {"kind": kind, "start": round(a, 1), "end": round(b, 1), "seconds": round(b - a, 1),
             "time": mmss(a), "scene": scene_at(a), "detail": detail, "hard": is_hard}
        warnings.append(w)
        if is_hard:
            hard.append(f"{w['time']} {w['scene']}: {kind} {w['seconds']} s ({detail})")

    if source[0] != "stills":
        for a, b in runs(times, [d["change"] < STATIC_SHARE for d in data], step, STATIC_WARN_S):
            add("standing picture", a - step, b, "hardly a pixel moves", b - a + step >= STATIC_HARD_S)
    for a, b in runs(times, [d["ink"] < EMPTY_INK for d in data], step, EMPTY_WARN_S):
        add("near-empty picture", a, b, "hardly any lines or text", b - a >= EMPTY_HARD_S)
    for a, b in runs(times, [d["unused"] >= UNUSED_WARN and kind_at(t) != "title" for t, d in zip(times, data)],
                    step, UNUSED_S):
        seg = [d for t, d in zip(times, data) if a <= t < b]
        share = sum(d["unused"] for d in seg) / len(seg)
        rect = sum(d["empty"] for d in seg) / len(seg)
        where = "left of the bullet column" if sum(d["column"] for d in seg) > len(seg) / 2 else "in the picture"
        add("unused area", a, b, f"~{share:.0%} of the drawing area {where} empty, largest empty rectangle ~{rect:.0%}")
    for a, b in runs(times, [d["ink"] >= DENSE_WARN and real_world(t) for t, d in zip(times, data)], step, DENSE_S):
        seg = [d["ink"] for t, d in zip(times, data) if a <= t < b]
        add("dense picture", a, b, f"line density up to {max(seg):.3f} (threshold {DENSE_WARN})")
    for side in ("top", "bottom", "left", "right"):
        flags = [d["border"][side] >= BORDER_MIN and real_world(t) for t, d in zip(times, data)]
        for a, b in runs(times, flags, step, BORDER_S):
            add("cut at the edge", a, b, f"lines touch the edge ({side})")

    text_warnings, text_hard = text_check(args.key, timing, board, script)
    hard += text_hard
    warnings.sort(key=lambda w: w["start"])

    if args.frames and source[0] != "stills":
        fdir = REMOTION / "out" / "check" / args.key / "visual"
        fdir.mkdir(parents=True, exist_ok=True)
        for old in fdir.glob("*.jpg"):
            old.unlink()
        for w in warnings:
            at = (w["start"] + w["end"]) / 2
            out = fdir / f"{at:07.1f}_{w['scene']}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(source[1]), "-frames:v", "1",
                            "-q:v", "3", str(out)], check=True)
            w["still"] = C.rel(out)

    summary = {k: sum(1 for w in warnings if w["kind"] == k) for k in dict.fromkeys(w["kind"] for w in warnings)}
    result = {"key": args.key, "source": f"{source[0]}: {source[1].name}", "seconds": round(seconds, 2),
              "verdict": "blocked" if hard else "ok", "hard": hard, "warnings": warnings,
              "text": text_warnings, "summary": summary,
              "params": {"static_warn_s": STATIC_WARN_S, "static_hard_s": STATIC_HARD_S,
                         "unused_warn": UNUSED_WARN, "unused_s": UNUSED_S,
                         "dense_warn": DENSE_WARN, "dense_s": DENSE_S},
              "series": {"t": [round(t, 2) for t in times], "ink": [round(d["ink"], 4) for d in data],
                         "empty": [round(d["empty"], 3) for d in data], "unused": [round(d["unused"], 3) for d in data], "change": [round(d["change"], 5) for d in data]}}
    result_file.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmpdir.cleanup()

    print(f"{args.key}: source {result['source']}, {seconds:.1f} s, {len(times)} frames")
    print("Picture warnings (time in the video, scene, kind):")
    for w in warnings:
        print(f"  {w['time']}  {w['scene']:<22} {w['kind']} {w['seconds']} s — {w['detail']}" + ("  [HARD]" if w["hard"] else ""))
    if not warnings:
        print("  none")
    if text_warnings:
        print("On-screen text against the storyboard:")
        for w in text_warnings:
            print(f"  {w['scene']:<22} {w['kind']}: \"{w['text']}\" ({w['detail']})")
    print(f"\n{C.rel(result_file)}")
    if hard:
        for h in hard:
            print(f"  HARD: {h}")
        sys.exit(f"BLOCKED: {len(hard)} hard error(s) in the picture")
    print("Picture gate passed (warnings go to the review).")


if __name__ == "__main__":
    main()
