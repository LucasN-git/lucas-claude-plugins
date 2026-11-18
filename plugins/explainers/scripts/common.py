"""Shared paths and helpers of the explainers scripts (standard library only).

Workspace
  Everything a run produces lives in a workspace: the folder named by the environment variable
  EXPLAINERS_HOME, else the current directory (where you run Claude). Layout:

    <workspace>/
      explainers/
        _cache/                 voice cache, one WAV per spoken turn (shared by all keys)
        voices.json             optional: your own voices (replaces the plugin's voices.json)
        pronunciation.json      optional: your own pronunciation rules (added to the plugin's)
        listener.md             optional: your listener profile (replaces the plugin's)
        context.md              optional: your own project, for the podcast's takeaways chapter
        <key>/                  one source (paper or lecture) = one key (slug)
          source.pdf            the source as one PDF (several PDFs are joined by source.py)
          source.json           title, authors, year, venue, kind (paper | course), parts
          text.txt              extracted text with "=== PDF PAGE n ===" markers (pdftotext -raw)
          text.alt.txt          second extraction (pdftotext default mode), for the quote check
          podcast/              podcast.py and voice.py episode
          video/                explainer video: script, storyboard, timing, voice-over, gates, package/
      remotion/                 the Remotion project, copied once from the plugin's template/remotion

The scripts live in the plugin and are called as python3 "${CLAUDE_PLUGIN_ROOT}/scripts/...".

ElevenLabs key
  Read in this order, the first hit wins: the environment variable ELEVENLABS_API_KEY, the line
  ELEVENLABS_API_KEY=... in ~/.config/explainers/.env, the macOS keychain entry
  "elevenlabs-api-key". The key only ever goes into a request header; it is never printed, logged
  or written anywhere by these scripts.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
SCRIPTS = PLUGIN / "scripts"
PODCAST_SCRIPTS = SCRIPTS / "podcast"
TEMPLATE = PLUGIN / "template" / "remotion"

SETUP_HINT = "run /explainers:explainers-setup (or python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py\")"
KEY_FILE = Path.home() / ".config" / "explainers" / ".env"
KEYCHAIN_SERVICE = "elevenlabs-api-key"
ELEVEN_API = "https://api.elevenlabs.io"

# Python with faster-whisper and numpy (words.py, audiocheck.py, visualcheck.py). EXPLAINERS_PYTHON
# names an interpreter directly; otherwise the venv that the setup creates.
DEFAULT_VENV = Path.home() / ".local" / "share" / "explainers" / "venv"

_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")


# ---------------------------------------------------------------- workspace

def workspace() -> Path:
    home = os.environ.get("EXPLAINERS_HOME", "").strip()
    return Path(home).expanduser().resolve() if home else Path.cwd().resolve()


def explainers_dir() -> Path:
    return workspace() / "explainers"


def check_key(key: str) -> str:
    if not _KEY_RE.match(key):
        sys.exit(f"key {key!r} is not a slug: lower-case letters, digits and '-', starting with a "
                 "letter or digit (e.g. lee2019sleep or week-03-memory); it doubles as the Remotion "
                 "composition id, which allows no '.' or '_'")
    return key


def item_dir(key: str) -> Path:
    return explainers_dir() / check_key(key)


def podcast_dir(key: str) -> Path:
    return item_dir(key) / "podcast"


def video_dir(key: str) -> Path:
    return item_dir(key) / "video"


def cache_dir() -> Path:
    return explainers_dir() / "_cache"


def remotion_dir() -> Path:
    return workspace() / "remotion"


def rel(p: Path) -> str:
    """Path relative to the workspace for printing, absolute if outside it."""
    try:
        return str(p.resolve().relative_to(workspace()))
    except ValueError:
        return str(p)


def config_file(name: str) -> Path:
    """A workspace override in explainers/<name> wins over the plugin's default."""
    own = explainers_dir() / name
    return own if own.exists() else PODCAST_SCRIPTS / name


def source_meta(key: str) -> dict:
    """source.json of a key ({} if missing or unreadable)."""
    p = item_dir(key) / "source.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        return {}


# ---------------------------------------------------------------- bibtex (optional)

def bib_fields(bib_file: Path, bibkey: str) -> dict[str, str] | None:
    """Fields of one entry of a .bib file (braces removed); None if the entry is not there."""
    text = bib_file.read_text(encoding="utf-8")
    m = re.search(r"@\w+\{" + re.escape(bibkey) + r",(.*?)\n\}", text, re.S)
    if not m:
        return None
    fields: dict[str, str] = {}
    for fm in re.finditer(r"^\s*(\w+)\s*=\s*\{(.*?)\},?\s*$", m.group(1), re.M):
        fields[fm.group(1).lower()] = re.sub(r"[{}]", "", fm.group(2)).strip()
    return fields


def authors_short(authors: str) -> str:
    """"Smith, Jane and Doe, John" or "Jane Smith; John Doe" -> "Smith & Doe" / "Smith et al."."""
    parts = [a.strip() for a in re.split(r"\s+and\s+|;", authors) if a.strip()]
    names = [a.split(",")[0].strip() if "," in a else a.split()[-1] for a in parts]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) <= 3:
        return ", ".join(names[:-1]) + " & " + names[-1]
    return names[0] + " et al."


# ---------------------------------------------------------------- ElevenLabs key and read-only calls

def _key_from_file() -> str:
    try:
        for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.strip().partition("=")
            if sep and k.strip() in ("ELEVENLABS_API_KEY", "export ELEVENLABS_API_KEY"):
                return v.strip().strip("'\"")
    except OSError:
        pass
    return ""


def _key_from_keychain() -> str:
    if sys.platform != "darwin":
        return ""
    try:
        r = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def key_source() -> tuple[str, str]:
    """(key, where it was found) or ("", "") — for callers that must not exit."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        return key, "environment variable ELEVENLABS_API_KEY"
    key = _key_from_file()
    if key:
        return key, str(KEY_FILE).replace(str(Path.home()), "~")
    key = _key_from_keychain()
    if key:
        return key, f"macOS keychain entry {KEYCHAIN_SERVICE}"
    return "", ""


def api_key() -> str:
    key, _ = key_source()
    if not key:
        sys.exit("No ElevenLabs API key: set ELEVENLABS_API_KEY, or put ELEVENLABS_API_KEY=... into "
                 f"{str(KEY_FILE).replace(str(Path.home()), '~')}, or store it in the macOS keychain as "
                 f"{KEYCHAIN_SERVICE}. To set it up, {SETUP_HINT}.")
    return key


def eleven_get(path: str, key: str, timeout: int = 30):
    """Read-only GET against the ElevenLabs API. Returns (data, error); the error never contains the key."""
    req = urllib.request.Request(ELEVEN_API + path, headers={"xi-api-key": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8")), ""
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:200].replace(key, "***")
        return None, f"HTTP {e.code}: {body}"
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, str(e).replace(key, "***")[:200]


# ---------------------------------------------------------------- Python with faster-whisper

def help_only() -> bool:
    """True when the command line only asks for --help (heavy imports can then be skipped)."""
    return any(a in ("-h", "--help") for a in sys.argv[1:])


def venv_python() -> Path:
    env = os.environ.get("EXPLAINERS_PYTHON", "").strip()
    return Path(env).expanduser() if env else DEFAULT_VENV / "bin" / "python"


def reexec_in_venv(what: str) -> None:
    """Called when an import failed: re-run this script with the explainers Python, or exit with a hint."""
    py = venv_python()
    if py.exists() and Path(sys.executable).resolve() != py.resolve():
        os.execv(str(py), [str(py), *sys.argv])
    sys.exit(f"{what} is missing. Expected a Python with the packages of scripts/requirements.txt at {py} "
             f"(or set EXPLAINERS_PYTHON). To set it up, {SETUP_HINT}.")
