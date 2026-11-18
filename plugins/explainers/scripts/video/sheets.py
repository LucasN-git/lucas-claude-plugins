#!/usr/bin/env python3
"""Contact sheets from a folder of stills, to look at a whole scene or video at once.

    python3 sheets.py <stills dir> <out dir> [cols rows]

Reads the f<frame>.png files that remotion/stills.mjs writes (frame numbers at 30 fps) and
joins them in frame order into sheets of cols x rows tiles (default 3 x 3, each tile 1920/cols wide),
named sheet<nnn>_<first s>-<last s>.jpg. Prints one line per sheet with the seconds of its tiles, so a
finding on a sheet can be traced back to a moment in the scene or video. Needs only ffmpeg (xstack).
"""
import glob
import os
import re
import subprocess
import sys

FPS = 30

if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help") else 2)
src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
rows = int(sys.argv[4]) if len(sys.argv) > 4 else 3
os.makedirs(out, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, "f*.png")))
if not files:
    sys.exit(f"no f<frame>.png in {src}")
n = cols * rows
cw = 1920 // cols
ch = cw * 9 // 16
for k in range(0, len(files), n):
    chunk = files[k:k + n]
    secs = [int(re.search(r"f(\d+)", os.path.basename(f)).group(1)) / FPS for f in chunk]
    name = os.path.join(out, f"sheet{k // n:03d}_{secs[0]:06.1f}-{secs[-1]:06.1f}.jpg")
    inputs = [arg for f in chunk for arg in ("-i", f)]
    filt = "".join(f"[{i}:v]scale={cw}:{ch}[v{i}];" for i in range(len(chunk)))
    if len(chunk) == 1:
        filt += "[v0]copy[o]"
    else:
        layout = "|".join(f"{(i % cols) * (cw + 4)}_{(i // cols) * (ch + 4)}" for i in range(len(chunk)))
        filt += "".join(f"[v{i}]" for i in range(len(chunk))) + \
            f"xstack=inputs={len(chunk)}:layout={layout}:fill=0x404040[o]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", filt, "-map", "[o]",
                    "-q:v", "3", name], check=True)
    print(name, " ".join(f"{s:.1f}" for s in secs))
