#!/usr/bin/env python3
"""Check (and optionally prepare) everything the explainers pipeline needs, as a checklist with fixes.

    python3 doctor.py                      check only; nothing is changed, nothing is billed
    python3 doctor.py --quota              also ask ElevenLabs for the remaining characters (free GET
                                           /v1/user/subscription; no speech is generated)
    python3 doctor.py --init               create <workspace>/explainers/ and copy the Remotion template
                                           to <workspace>/remotion/ if it is missing (no npm install)
    python3 doctor.py --fetch-whisper      download the two Whisper models (small.en, small) into the
                                           local Hugging Face cache, free; needed by words.py/audiocheck.py

Workspace = $EXPLAINERS_HOME or the current directory. The ElevenLabs key is never printed; only
where it was found. The claude CLI is checked with `claude --version` only (no model call), so
whether you are logged in shows on the first real podcast run.

Exit status 0 when every required item is fine, 1 otherwise (optional items only warn).
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

WHISPER_MODELS = ("small.en", "small")
MIN_PY = (3, 10)
MIN_NODE = 20

results: list[tuple[str, str, str, str]] = []  # (status, item, detail, fix)


def add(status: str, item: str, detail: str = "", fix: str = "") -> None:
    results.append((status, item, detail, fix))


def run(cmd: list[str], timeout: int = 20) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)


def brew_or_apt(mac: str, linux: str) -> str:
    return f"macOS: brew install {mac}; Debian/Ubuntu: sudo apt install {linux}"


# ---------------------------------------------------------------- checks

def check_python() -> None:
    v = sys.version_info
    ok = (v.major, v.minor) >= MIN_PY
    add("ok" if ok else "missing", "python3", f"{v.major}.{v.minor}.{v.micro}",
        "" if ok else f"install Python {MIN_PY[0]}.{MIN_PY[1]} or newer")


def check_venv() -> Path | None:
    py = C.venv_python()
    venv_fix = (f"python3 -m venv {C.DEFAULT_VENV} && {C.DEFAULT_VENV}/bin/pip install -r "
                f"\"{C.SCRIPTS / 'requirements.txt'}\"  (or set EXPLAINERS_PYTHON to a Python that has them)")
    if not py.exists():
        add("missing", "explainers Python (faster-whisper, numpy)", f"{py} not found", venv_fix)
        return None
    code, out = run([str(py), "-c", "import faster_whisper, numpy; print(faster_whisper.__version__, numpy.__version__)"], 60)
    if code:
        add("missing", "explainers Python (faster-whisper, numpy)", f"{py}: import failed", venv_fix)
        return None
    fw, np_ = (out.split() + ["?", "?"])[:2]
    add("ok", "explainers Python (faster-whisper, numpy)", f"{py} (faster-whisper {fw}, numpy {np_})")
    return py


def check_whisper(py: Path | None, fetch: bool) -> None:
    if py is None:
        add("missing", "Whisper models " + ", ".join(WHISPER_MODELS), "needs the explainers Python first")
        return
    for name in WHISPER_MODELS:
        if fetch:
            code, out = run([str(py), "-c", f"from faster_whisper.utils import download_model; print(download_model({name!r}))"], 1800)
            add("ok" if code == 0 else "missing", f"Whisper model {name}",
                "downloaded" if code == 0 else out.splitlines()[-1][:160] if out else "download failed",
                "" if code == 0 else "check the network and run again with --fetch-whisper")
            continue
        code, out = run([str(py), "-c", f"from faster_whisper.utils import download_model; download_model({name!r}, local_files_only=True)"], 60)
        add("ok" if code == 0 else "missing", f"Whisper model {name}", "in the local cache" if code == 0 else "not cached",
            "" if code == 0 else f'python3 "{Path(__file__).resolve()}" --fetch-whisper  (free, about 0.5 GB each)')


def check_tools() -> None:
    for tool, fix in (("ffmpeg", brew_or_apt("ffmpeg", "ffmpeg")), ("ffprobe", brew_or_apt("ffmpeg", "ffmpeg")),
                      ("pdftotext", brew_or_apt("poppler", "poppler-utils")),
                      ("pdfunite", brew_or_apt("poppler", "poppler-utils")),
                      ("pdfinfo", brew_or_apt("poppler", "poppler-utils"))):
        path = shutil.which(tool)
        add("ok" if path else "missing", tool, path or "not on PATH", "" if path else fix)
    if shutil.which("ffmpeg"):
        _, out = run(["ffmpeg", "-hide_banner", "-encoders"])
        for enc, use in (("libmp3lame", "MP3 of the voice-over"), ("libx264", "video package")):
            ok = enc in out
            add("ok" if ok else "missing", f"ffmpeg encoder {enc}", use if ok else f"missing ({use})",
                "" if ok else "install an ffmpeg build with libmp3lame and libx264 (the Homebrew and apt builds have both)")


def check_node() -> None:
    node = shutil.which("node")
    if not node:
        add("missing", f"node >= {MIN_NODE}", "not on PATH", "install Node.js (https://nodejs.org or brew install node)")
        return
    _, out = run(["node", "--version"])
    m = re.match(r"v(\d+)", out)
    major = int(m.group(1)) if m else 0
    ok = major >= MIN_NODE
    add("ok" if ok else "missing", f"node >= {MIN_NODE}", out, "" if ok else "update Node.js")
    npx = shutil.which("npx")
    add("ok" if npx else "missing", "npx", npx or "not on PATH", "" if npx else "comes with Node.js/npm")


def check_claude() -> None:
    path = shutil.which("claude")
    if not path:
        add("missing", "claude CLI", "not on PATH", "install Claude Code (https://claude.com/claude-code) and log in "
            "with your Claude subscription; the podcast scripts run `claude -p` on it, never the paid API")
        return
    code, out = run(["claude", "--version"])
    add("ok" if code == 0 else "missing", "claude CLI", (out.splitlines() or ["?"])[0] + " (login not checked)",
        "" if code == 0 else "reinstall Claude Code")


def check_key(quota: bool) -> None:
    key, where = C.key_source()
    if not key:
        add("missing", "ElevenLabs API key", "not found",
            "create a key at elevenlabs.io (Profile -> API keys; it needs text-to-speech, voices read, models read "
            "and user read), then either export ELEVENLABS_API_KEY=... or write the line ELEVENLABS_API_KEY=... into "
            f"{str(C.KEY_FILE).replace(str(Path.home()), '~')} (chmod 600)"
            + (", or: security add-generic-password -s elevenlabs-api-key -a $USER -w" if sys.platform == "darwin" else ""))
        return
    add("ok", "ElevenLabs API key", f"found in {where} (not shown)")
    if not quota:
        return
    sub, err = C.eleven_get("/v1/user/subscription", key)
    if err:
        add("missing", "ElevenLabs quota", f"not readable: {err}", "check the key and its permissions (user read)")
        return
    used, limit = int(sub.get("character_count", 0)), int(sub.get("character_limit", 0))
    reset = sub.get("next_character_count_reset_unix")
    when = datetime.fromtimestamp(reset).strftime("%Y-%m-%d") if reset else "?"
    tier = sub.get("tier", "?")
    add("ok" if limit - used > 0 else "warn", "ElevenLabs quota",
        f"plan {tier}: {used:,} of {limit:,} characters used, {limit - used:,} left (resets {when}); "
        "a 12-minute video needs about 12,000 characters",
        "" if tier != "free" else "the free plan does not allow commercial use of the audio")


def check_chrome() -> None:
    candidates = [shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")]
    candidates += [p for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                               "/Applications/Chromium.app/Contents/MacOS/Chromium") if Path(p).exists()]
    found = next((c for c in candidates if c), None)
    add("ok" if found else "warn", "Chrome (optional)", found or "not found",
        "" if found else "only needed for the share video of a podcast upload in larvis-oss; Remotion fetches its own "
        "headless browser on the first render")


def check_workspace(init: bool) -> None:
    ws = C.workspace()
    ex = C.explainers_dir()
    rem = C.remotion_dir()
    if init:
        ex.mkdir(parents=True, exist_ok=True)
        (ex / "_cache").mkdir(exist_ok=True)
        if not rem.exists():
            shutil.copytree(C.TEMPLATE, rem, symlinks=True, ignore=shutil.ignore_patterns("node_modules", "out"))
            (rem / "public" / "audio").mkdir(parents=True, exist_ok=True)
    add("ok", "workspace", f"{ws}" + (" (EXPLAINERS_HOME)" if C.workspace() != Path.cwd().resolve() else " (current directory)"))
    add("ok" if ex.is_dir() else "missing", "explainers/", str(ex) if ex.is_dir() else "missing",
        "" if ex.is_dir() else f'python3 "{Path(__file__).resolve()}" --init')
    if ex.is_dir():
        keys = sorted(p.name for p in ex.iterdir() if p.is_dir() and not p.name.startswith("_"))
        add("ok", "keys", ", ".join(keys) if keys else "none yet")
        for name in ("voices.json", "pronunciation.json", "listener.md", "context.md"):
            if (ex / name).exists():
                add("ok", f"override explainers/{name}", "used instead of / in addition to the plugin default")
    if not rem.is_dir():
        add("missing", "remotion/ (video only)", "missing", f'python3 "{Path(__file__).resolve()}" --init, then: cd "{rem}" && npm install')
    elif not (rem / "node_modules").is_dir():
        add("missing", "remotion/ (video only)", f"{rem} has no node_modules", f'cd "{rem}" && npm install')
    else:
        add("ok", "remotion/ (video only)", str(rem))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quota", action="store_true", help="read the remaining ElevenLabs characters (free API call)")
    ap.add_argument("--init", action="store_true", help="create explainers/ and remotion/ in the workspace")
    ap.add_argument("--fetch-whisper", action="store_true", help="download the Whisper models (free)")
    a = ap.parse_args()

    check_python()
    py = check_venv()
    check_whisper(py, a.fetch_whisper)
    check_tools()
    check_node()
    check_claude()
    check_key(a.quota)
    check_chrome()
    check_workspace(a.init)

    mark = {"ok": "[ok]     ", "warn": "[warn]   ", "missing": "[MISSING]"}
    width = max(len(r[1]) for r in results)
    for status, item, detail, fix in results:
        print(f"{mark[status]} {item:<{width}}  {detail}")
        if fix:
            print(f"{'':10} {'':<{width}}  fix: {fix}")
    missing = [r for r in results if r[0] == "missing"]
    print()
    if missing:
        print(f"{len(missing)} item(s) missing. Podcast scripts need: python3, poppler, claude CLI. Voice-over needs: "
              "ffmpeg, ElevenLabs key. Videos also need: explainers Python, Whisper models, node, remotion/.")
        sys.exit(1)
    print("Everything is in place.")


if __name__ == "__main__":
    main()
