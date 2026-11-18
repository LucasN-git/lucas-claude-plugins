#!/usr/bin/env python3
"""Build the upload package of an explainer video: render, encode to a size limit, poster, video.json.

    python3 package.py <key> [options]

Steps (output to explainers/<key>/video/package/):
  1. Renders the whole video with Remotion (composition <key>, --concurrency=2) to
     remotion/out/<key>.mp4, through remotion/with-render-lock.sh (one render at a time).
     --skip-render takes the existing file.
  2. Encodes it in two x264 passes to at most --max-mb (default 47 MB; the larvis-oss upload takes at most
     50 MiB per file). The bitrate follows from the length: target bits minus audio (AAC), with 3 %
     headroom; if the file still ends up too large, the second pass runs again with 6 % less.
     -movflags +faststart, yuv420p. Result: package/video.mp4.
  3. Writes package/poster.jpg (1280 px wide) from the rendered master at an adjustable moment.
  4. Writes package/video.json, the contract of the larvis-oss video upload:
     key (and slug and bibkey, the same value, for the larvis-oss upload scripts), title, subtitle, description,
     seconds, chapters [{id,title,start,end}], narrator {name}, file, poster.
  5. Checks: size, duration equal to the voice-over, audio track present, ftyp header; optionally
     writes stills from the encoded file (--check-stills) to remotion/out/check/<key>/.

Optional settings per video in explainers/<key>/video/package.json (the command line wins):
  {"poster": "s18-recap@27.5",      moment of the poster: seconds in the video ("612.4") or
                                     "<scene_id>@<s>" (s seconds after the scene start; negative = before its end)
   "title": "…",                     overrides the title (default: source.json, then the podcast dossier)
   "subtitle": "…",                  line under the title (default: "<authors short> <year> · <venue>")
   "description": "…",               Markdown (default: source.json "description" plus length and language)
   "encode": {"preset": "veryslow", "tune": "animation", "aq_mode": 3, "height": 1080, "audio_kbps": 64}}

Title and subtitle: package.json, else explainers/<key>/source.json (title, authors, year, venue,
subtitle), else the bibliographic block of explainers/<key>/podcast/dossier.json. A course video sets
at least source.json "title" (source.py --title). Without any title the script stops before the
render. Chapters and narrator come from video/episode.json, scene bounds from video/timing.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common as C  # noqa: E402

LEAD_IN = 0.6  # as kit/timing.ts: a scene starts this long before its first word


def run(cmd: list, **kw) -> subprocess.CompletedProcess:
    print('$', ' '.join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def probe(path: Path) -> dict:
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def duration(path: Path) -> float:
    return float(probe(path)['format']['duration'])


def poster_seconds(spec: str | float, timing: dict) -> float:
    s = str(spec)
    if '@' not in s:
        return float(s)
    scene_id, off = s.split('@', 1)
    scenes = timing['scenes']
    idx = next((i for i, sc in enumerate(scenes) if sc['id'] == scene_id), None)
    if idx is None:
        sys.exit(f'poster: no scene {scene_id} in timing.json')
    start = 0.0 if idx == 0 else scenes[idx]['start'] - LEAD_IN
    end = scenes[idx + 1]['start'] - LEAD_IN if idx + 1 < len(scenes) else scenes[idx]['end']
    o = float(off)
    return start + o if o >= 0 else end + o


def encode(master: Path, out: Path, video_kbps: int, enc: dict, logdir: Path) -> None:
    vf = ['format=yuv420p']
    if int(enc['height']) != 1080:
        vf.insert(0, f"scale=-2:{int(enc['height'])}:flags=lanczos")
    x264 = ['-c:v', 'libx264', '-preset', enc['preset'], '-b:v', f'{video_kbps}k', '-x264-params', f"aq-mode={int(enc['aq_mode'])}"]
    if enc.get('tune'):
        x264 += ['-tune', enc['tune']]
    passlog = str(logdir / 'x264')
    run(['ffmpeg', '-y', '-v', 'error', '-stats', '-i', master, '-an', '-vf', ','.join(vf), *x264, '-pass', '1', '-passlogfile', passlog, '-f', 'mp4', '/dev/null'])
    run(['ffmpeg', '-y', '-v', 'error', '-stats', '-i', master, '-vf', ','.join(vf), *x264, '-pass', '2', '-passlogfile', passlog,
         '-c:a', 'aac', '-b:a', f"{int(enc['audio_kbps'])}k", '-movflags', '+faststart', out])


def titles(key: str, cfg: dict, episode: dict) -> tuple[str, str]:
    """(title, subtitle): package.json, source.json, podcast dossier, episode.json — first hit wins."""
    src = C.source_meta(key)
    bib: dict = {}
    dossier = C.podcast_dir(key) / 'dossier.json'
    if dossier.exists():
        try:
            bib = json.loads(dossier.read_text(encoding='utf-8')).get('bibliographic', {})
        except ValueError:
            bib = {}
    title = str(cfg.get('title') or src.get('title') or bib.get('title') or '').strip()
    if not title and episode.get('title') and episode.get('title') != key:
        title = episode['title']
    if not title:
        sys.exit(f'no title for {key}: set it with source.py {key} --meta-only --title "…" '
                 f'(or "title" in {C.rel(C.video_dir(key) / "package.json")})')
    subtitle = cfg.get('subtitle') or src.get('subtitle')
    if not subtitle:
        authors = src.get('authors') or bib.get('authors') or ''
        year = str(src.get('year') or bib.get('year') or '')
        venue = (src.get('venue') or bib.get('venue') or '').split(',')[0].strip()
        short = ' '.join(x for x in (C.authors_short(authors), year) if x)
        subtitle = ' · '.join(x for x in (short, venue) if x)
    return title, subtitle


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('key', help='slug of the video (explainers/<key>/video/)')
    ap.add_argument('--skip-render', action='store_true', help='take the existing remotion/out/<key>.mp4')
    ap.add_argument('--skip-encode', action='store_true', help='keep the existing package/video.mp4 (only poster, video.json, checks)')
    ap.add_argument('--max-mb', type=float, default=47.0, help='upper limit of the video file in MB (10^6 bytes)')
    ap.add_argument('--preset')
    ap.add_argument('--tune')
    ap.add_argument('--aq-mode', type=int)
    ap.add_argument('--height', type=int, help='picture height of the encoded file (1080, 900, 720)')
    ap.add_argument('--audio-kbps', type=int)
    ap.add_argument('--poster', help='moment of the poster: seconds or <scene_id>@<s>')
    ap.add_argument('--check-stills', help='seconds (comma list) at which stills are taken from the encoded file')
    a = ap.parse_args()

    key = C.check_key(a.key)
    vid = C.video_dir(key)
    remotion = C.remotion_dir()
    if not (vid / 'episode.json').exists():
        sys.exit(f'{C.rel(vid)}/episode.json is missing (voice-over first)')
    if not (vid / 'timing.json').exists():
        sys.exit(f'{C.rel(vid)}/timing.json is missing (build_timing.py {key} --voiced)')
    if not a.skip_render and not (remotion / 'node_modules').exists():
        sys.exit(f'{C.rel(remotion)} is not set up (no node_modules); {C.SETUP_HINT}')
    cfg_file = vid / 'package.json'
    cfg = json.loads(cfg_file.read_text(encoding='utf-8')) if cfg_file.exists() else {}
    enc = {'preset': 'slow', 'tune': 'animation', 'aq_mode': 3, 'height': 1080, 'audio_kbps': 64, **cfg.get('encode', {})}
    for k in ('preset', 'tune', 'aq_mode', 'height', 'audio_kbps'):
        v = getattr(a, k)
        if v is not None:
            enc[k] = v
    episode = json.loads((vid / 'episode.json').read_text(encoding='utf-8'))
    timing = json.loads((vid / 'timing.json').read_text(encoding='utf-8'))
    # Title and subtitle are settled before the render, so a missing title does not waste a render.
    title, subtitle = titles(key, cfg, episode)
    pkg = vid / 'package'
    pkg.mkdir(parents=True, exist_ok=True)
    master = remotion / 'out' / f'{key}.mp4'

    # 1. render
    if not a.skip_render:
        run(['./with-render-lock.sh', 'npx', 'remotion', 'render', key, f'out/{key}.mp4', '--concurrency=2'], cwd=remotion)
    if not master.exists():
        sys.exit(f'{C.rel(master)} is missing')
    seconds = duration(master)
    audio_seconds = duration(vid / episode.get('file', 'episode.mp3'))

    # 2. encode
    video = pkg / 'video.mp4'
    limit = a.max_mb * 1e6
    if not a.skip_encode:
        kbps = int((limit * 8 * 0.97 / seconds - enc['audio_kbps'] * 1000) / 1000)
        with tempfile.TemporaryDirectory() as tmp:
            for attempt in range(3):
                print(f'target: {kbps} kbit/s video + {enc["audio_kbps"]} kbit/s audio, {enc}', flush=True)
                encode(master, video, kbps, enc, Path(tmp))
                if video.stat().st_size <= limit:
                    break
                kbps = int(kbps * 0.94)
            else:
                sys.exit(f'{C.rel(video)} stays above {a.max_mb} MB')
    if not video.exists():
        sys.exit(f'{C.rel(video)} is missing')

    # 3. poster from the master (not from the encoded file)
    spec = a.poster or cfg.get('poster') or f"{timing['scenes'][-1]['id']}@-6"
    at = poster_seconds(spec, timing)
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{at:.3f}', '-i', master, '-frames:v', '1', '-vf', 'scale=1280:-2:flags=lanczos', '-q:v', '2', pkg / 'poster.jpg'])

    # 4. video.json
    minutes = max(1, round(seconds / 60))
    description = cfg.get('description')
    if not description:
        lead = str(C.source_meta(key).get('description') or '').strip()
        description = (f'{lead} ' if lead else '') + f'{minutes} minute{"s" if minutes != 1 else ""}, in English. Explainer video narrated by an AI voice.'
    voices = episode.get('voices') or {}
    narrator = episode.get('voice') or next((v.get('name') for v in voices.values() if v.get('name')), '')
    chapters = [{'id': c['id'], 'title': c['title'], 'start': round(float(c['start']), 3), 'end': round(float(c['end']), 3)} for c in episode['chapters']]
    if chapters:
        chapters[-1]['end'] = round(seconds, 3)  # the last chapter runs to the end of the file (outro)
    meta = {
        'key': key,
        'slug': key,
        'bibkey': key,
        'title': title,
        'subtitle': subtitle,
        'description': description,
        'seconds': round(seconds, 2),
        'chapters': chapters,
        'narrator': {'name': narrator},
        'file': 'video.mp4',
        'poster': 'poster.jpg',
    }
    (pkg / 'video.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # 5. checks
    info = probe(video)
    streams = {s['codec_type']: s for s in info['streams']}
    size = video.stat().st_size
    vdur = float(info['format']['duration'])
    head = video.read_bytes()[4:8]
    v = streams.get('video', {})
    problems = []
    if size > limit:
        problems.append('too large')
    if 'audio' not in streams:
        problems.append('no audio track')
    if head != b'ftyp':
        problems.append('no ftyp header')
    if abs(vdur - seconds) > 0.25:
        problems.append(f'duration {vdur:.2f} s differs from the master {seconds:.2f} s')
    if vdur + 0.05 < audio_seconds:
        problems.append(f'video ({vdur:.2f} s) shorter than the voice-over ({audio_seconds:.2f} s)')
    print(f"\n{C.rel(video)}\n  {size / 1e6:.2f} MB ({size / 1048576:.2f} MiB), {v.get('width')}x{v.get('height')}, "
          f"{int(info['format']['bit_rate']) / 1000:.0f} kbit/s total, {vdur:.2f} s (voice-over {audio_seconds:.2f} s, outro {vdur - audio_seconds:.2f} s), "
          f"audio: {streams.get('audio', {}).get('codec_name', '-')}, header: {head.decode('latin1')}")
    print(f"  poster at {at:.2f} s -> {C.rel(pkg / 'poster.jpg')}")
    if a.check_stills:
        cdir = remotion / 'out' / 'check' / key
        if cdir.exists():
            shutil.rmtree(cdir)
        cdir.mkdir(parents=True)
        for t in [float(x) for x in a.check_stills.split(',') if x.strip()]:
            run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', cdir / f't{t:07.2f}.png'])
        print(f'  stills from the encoded file: {C.rel(cdir)}')
    if problems:
        sys.exit('CHECK FAILED: ' + '; '.join(problems))
    print('  checks passed.')


if __name__ == '__main__':
    main()
