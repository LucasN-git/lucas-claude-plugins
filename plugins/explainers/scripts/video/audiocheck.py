#!/usr/bin/env python3
"""Sound gate for a voiced explainer video: does the voice-over say the script, and is the track sound?

    python3 audiocheck.py <key> [--fresh] [--listen 12]

Runs after `podcast/voice.py video <key>` (and again after `package.py`), locally and free of
charge: no ElevenLabs request. Writes explainers/<key>/video/audiocheck.json and prints a listening
list: the few places, with their time in the video, that a person should hear on purpose.
Exit status 1 when a hard error is found, 0 otherwise (warnings and the listening list do not block).

Text against script, turn by turn
  Every turn of episode.json is cut out of episode.mp3 (what the viewer hears, tempo applied) and
  transcribed with faster-whisper small.en. The expected text is the turn as it was sent to ElevenLabs
  (voice.py's spoken form: «» removed, dashes as commas, abbreviations from pronunciation.json). Both sides
  are normalised before they are compared: lower case, hyphens and slashes split, contractions expanded,
  British spellings mapped to American ones, digits accepted as any spoken form ("2024" = "twenty
  twenty-four", "94%" = "ninety-four percent"). Digits spoken one by one are the same as a digit
  string with the same digits in the same order, across commas and groups ("zero one zero one" =
  "0101", "one one zero one, one one zero one" = "11011101" = "1101 1101"); a string with another
  digit or another number of digits stays a changed number. A run of numbers is compared number by
  number, also when some have more than one digit ("six, seven, eight, nine, ten" = "6, 7, 8, 9,
  10"); another, a missing or an extra number stays a deviation. Whisper writes thousands groups as
  separate pieces and so joins two numbers that meet ("two, six hundred thousand" as "2 ,600 ,000"):
  a grouped number may also be read as two numbers parted at a comma whose right part does not start
  with a zero ("2,600,000" = "two six hundred thousand"; "300,000" stays one number). "1.5" is also
  "one and a half" (any whole number "and a half"). An "x" in the recognition between two numbers is
  the spoken "times", but only where the script says "times" ("300,000 x 5"); an "x" next to a word
  or letter stays the variable x. A word with a number attached is read
  run by run ("and16" = "and sixteen", "ram16k" = "ram sixteen k"); where difflib splits such a span
  around a word both sides share, neighbouring differences up to MERGE_GAP words apart are compared
  as one span. Digits share no word with number words, so difflib puts words the recognition adds
  right next to a differently written span into that span ("nine ten" / "9 10 in"); if the span is the
  same speech without them, they are split off as an insertion and judged like any other extra words
  (below). A hyphen right in front of an operand, a single letter or a number, in the recognition
  is the spoken "minus" ("A -B" = "A minus B"); "x-bar" or "16-bit" are not. Where the script says
  "dash" (Unix permissions, "L.S. dash L"), a hyphen in the recognition may stand for it ("r -x",
  "rw -", "ls -l"), each hyphen once and only as the word dash, never as a letter or number; a hyphen
  right before the word dash ("r -dash") does not count, because whisper writes a single spoken dash
  that way too. Letters the script spells out one by one and whisper writes as one word ("r w x" /
  "rwx", "d r w x" / "drwx") are split back into letters before the alignment, so the numbers around
  them stay in step ("r w x is seven" / "rwx is 7"); no letter changes. A difference survives
  only if
    - the letters differ, not only the split ("data set" / "dataset"),
    - it is not a lone article or filler ("the", "a", "uh"),
    - it is not a near spelling of the same word (similarity >= 0.8; for names: see below),
    - a second, independent model (faster-whisper small, multilingual) also differs at that place,
    - and, for words only the recognition has, the sound has room for them: two or more words packed
      into a fraction of a second (more than MAX_LPS letters per second), words over silence, or extra
      words at a turn's edge that the turn's length cannot hold are dismissed as Whisper inventions
      ("thank you for watching"); they stay in audiocheck.json under turns[].dismissed. Numbers
      written with a possessive or plural ("2's", "1990s", "twos") count as the same number.
  Whisper misspells names it does not know; a name (capitalised in the script, not sentence-initial, or
  listed in pronunciation.json) that neither model writes as in the script is listed once per name, at its
  first occurrence, so its pronunciation can be heard once.

Confirmed recognition artefacts (optional explainers/<key>/video/audiocheck_ok.json)
  Whisper writes some words of a subject wrongly every time (a pin name "sel" as "cell"). After
  hearing the place, the coordinating session may confirm such a deviation as an artefact:
    {"artifacts": [
      {"expected": "sel", "heard": ["cell", "cel"], "why": "pin name, whisper does not know it"},
      {"turn": "recap#0", "expected": "d mux routes", "heard": "dmux roots", "why": "…"}]}
  An entry without "turn" holds for the whole video, one with "turn" (chapter#index) only there.
  "expected" is the script's spoken text, "heard" one recognised form or a list of them (one per
  model, if they write it differently), "why" is required; neither text may be empty. An entry is a
  substitution: a deviation is confirmed only if replacing the entry's expected words, where they
  occur as a whole in the deviating run, by one of its heard forms leaves exactly the recognised run
  (after the normalisation above; every other word must match), and only if that holds for the first
  model's run and for every deviation of the second model at the same place. A word the voice says but
  whisper drops leaves no recognised text to name ("r w dash is six" heard as "rw is 6", only "dash"
  missing), so an entry may also name up to NEAR_WORDS words around the deviation that are the same
  speech on both sides ({"turn": "rights#2", "expected": "r w dash is six", "heard": "rw is 6"}); the
  entry must still turn the script into exactly what was heard. A confirmed deviation
  does not count as a hard error nor toward the turn's share of deviating words and is not on the
  listening list; it stays in audiocheck.json (turns[].confirmed and the top-level "confirmed", with
  the entry numbers and their reason), and entries that matched
  nothing are listed as "artifacts_unused" (the run prints confirmed ones under "Confirmed"). Without
  the file the gate behaves as without the
  feature; a malformed file stops the run.

Signal (ffmpeg and numpy on episode.mp3)
  - silence longer than SILENCE_WARN_S (hard from SILENCE_HARD_S) inside a turn, below SILENCE_DB,
  - dropouts: holes of DROPOUT_MS to DROPOUT_MAX_MS below DROPOUT_DB with speech level on both edges
    (a natural pause fades out first),
  - clipping (samples at or above CLIP_LEVEL), true peak and integrated loudness (ebur128),
  - per-turn loudness from the momentary values (gated mean) and jumps between neighbouring turns,
  - speaking rate per turn (letters of the spoken text per second) against the median of the episode,
    a sign of a rushed, dragged or cut-off turn,
  - lengths: episode.mp3 against episode.json and timing.json; the packaged package/video.mp4, once it
    exists (until then the run says the package check is pending), must carry the same voice-over
    (envelope correlation), not be silent and not be shifted.

Hard errors (exit 1): a script turn missing in episode.json or the script changed since voicing, a
turn whose confirmed deviations exceed TURN_WER_HARD of its words or that drops or adds
RUN_HARD words in a row, a confirmed deviation that drops or changes a negation or a number (any
deviation touching one is always on the listening list; "confirmed" here means by the second model,
an artefact confirmed in audiocheck_ok.json counts toward none of these), silence of SILENCE_HARD_S inside a turn, clipping, a length mismatch, and a packaged
video that is older than episode.mp3 or whose sound is missing, different or shifted by more than
SYNC_HARD_S in any window of SYNC_WINDOW_S. audiocheck.json says "running" while a run is under way; only
the exit code of a finished run counts.

The raw recognition of both models is kept in audiocheck.json per turn (keyed by the turn's cache key
and a hash of episode.mp3), so a second run only transcribes what changed; --fresh ignores it.
faster-whisper and numpy come from the explainers Python, like video/words.py; the two Whisper models
(small.en and small) must be in the local cache (doctor.py --fetch-whisper).
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import itertools
import json

import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "podcast"))
sys.path.insert(0, str(SCRIPTS / "video"))
import common as C  # noqa: E402

if C.help_only():
    np = None  # --help works without the explainers Python
else:
    try:
        import numpy as np
        from faster_whisper import WhisperModel  # noqa: F401  (import check; words.py loads the model)
    except ImportError:
        C.reexec_in_venv("faster-whisper / numpy")

import voice as V  # noqa: E402  (spoken form and cache key; no request on import)
import words as W  # noqa: E402  (model loading; same recognition settings as the word timings)

RATE = 16000
MODELS = ("small.en", "small")       # first model finds, second confirms
# Thresholds, calibrated on three finished 12 to 15 minute explainer videos.
SILENCE_DB = -40
SILENCE_WARN_S = 1.2                 # inside a turn; normal sentence pauses stay below about 0.8 s
SILENCE_HARD_S = 2.0
DROPOUT_DB = -60                     # a hole inside speech: 5 ms windows below this level ...
DROPOUT_MS = 100                     # ... for at least this long (shorter: stop consonants) ...
DROPOUT_MAX_MS = 280                 # ... and at most this long (longer: abrupt pauses, see silence)
DROPOUT_EDGE_DB = -30                # speech level right at both edges of the hole
DROPOUT_EDGE_MS = 25
CLIP_LEVEL = 0.999
TRUE_PEAK_WARN = -0.5                # dBTP; voice.py normalises to -1.5, the MP3 encoder adds up to ~0.8 dB
LOUDNESS_RANGE = (-18.0, -14.0)      # integrated LUFS; voice.py aims at -16
TURN_JUMP_WARN = 3.0                 # LU between neighbouring turns
RATE_DEVIATION_WARN = 0.15           # share off the median speaking rate (letters per second)
TURN_WER_HARD = 0.08
RUN_HARD = 4
SYNC_HARD_S = 0.15
SYNC_WINDOW_S = 60
SYNC_MIN_CORR = 0.8                  # the three calibrated packages lie at 0.99 to 1.00
NAME_SIMILAR = 0.8
MAX_LPS = 30                         # letters per second no voice reaches (median about 13)
SPEECH_DB = -35
LISTEN_DEFAULT = 12

FILLERS = {"a", "an", "the", "uh", "um", "oh", "and"}
NEGATIONS = {"not", "no", "never", "nor", "none", "cannot", "without", "neither", "nothing"}
CONTRACTIONS = {
    "it's": "it is", "that's": "that is", "there's": "there is", "here's": "here is", "what's": "what is",
    "who's": "who is", "let's": "let us", "i'm": "i am", "won't": "will not", "can't": "cannot",
    "shan't": "shall not",
}
ALIASES = {"ctrl": "control", "okay": "ok", "vs": "versus"}  # how whisper writes a word that was said in full
SUFFIXES = [("n't", " not"), ("'re", " are"), ("'ve", " have"), ("'ll", " will"), ("'d", " would")]
SPELLING = [(re.compile(p), r) for p, r in (
    (r"isation", "ization"), (r"ise(s|d)?$", r"ize\1"), (r"ising$", "izing"), (r"yse(s|d)?$", r"yze\1"),
    (r"(?<=\w\w)our(s|ed|ing)?$", r"or\1"), (r"elling$", "eling"), (r"elled$", "eled"), (r"tre(s)?$", r"ter\1"),
    (r"ogue(s)?$", r"og\1"), (r"ence$", "ense"))]
ONES = ONES_WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen " \
       "sixteen seventeen eighteen nineteen".split()
TENS = TENS_WORDS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER_WORDS = (set(ONES_WORDS) | set(TENS_WORDS[2:])
                | {"hundred", "thousand", "million", "billion", "percent", "half", "quarter", "point"})
ORDINAL = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
           "nine": "ninth", "twelve": "twelfth"}
DIGIT_OF = {w: str(i) for i, w in enumerate(ONES_WORDS[:10])}
MERGE_GAP = 2                        # matched tokens between two hunks that may still be one misaligned span
# A minus sign: a hyphen right in front of an operand, a single letter or a number ("A -B", "x-1").
MINUS_SIGN = re.compile(r"[-−](?=(?:[A-Za-z]|\d+(?:[.,]\d+)?)(?![\w']))")
MINUS_MARK = "qqminusqq"
# Any other hyphen may stand for a spoken "dash" ("r -x", "rw -", "ls -l"); one written right in front of
# the word dash ("r -dash") does not, because whisper writes a single spoken dash that way too.
DASH_SIGN = re.compile(r"-(?!dash\b)", re.I)
DASH_MARK = "qqdashqq"
DASH_SUBSETS_MAX = 10                # hyphens in one deviation tried in every combination up to this many
SPELLED_MAX = 8                      # longest run of spelled-out letters that whisper may write as one word
OK_FILE = "audiocheck_ok.json"
NEAR_WORDS = 4                       # context words on either side an audiocheck_ok.json entry may name


# ---------------------------------------------------------------- normalising

def say_below_100(n: int) -> str:
    return ONES[n] if n < 20 else TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])


def say(n: int, with_and: bool = False) -> str:
    if n < 100:
        return say_below_100(n)
    for size, word in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            head, rest = divmod(n, size)
            tail = "" if rest == 0 else (" and " if with_and and rest < 100 else " ") + say(rest, with_and)
            return say(head, with_and) + " " + word + tail
    return str(n)


def number_forms(token: str) -> set[str]:
    """Spoken forms of a written number token ("2024", "94%", "1,200", "2.5", "21st"), letters only."""
    t = token.lower().replace(",", "")
    percent = t.endswith("%")
    t = t.rstrip("%")
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)?", t)
    forms: set[str] = set()
    if m:
        n = int(m.group(1))
        cands = {say(n), say(n, True)}
        if 1100 <= n <= 2099 and n % 100:
            hi, lo = divmod(n, 100)
            cands.add(say(hi) + " " + (say(lo) if lo >= 10 else "oh " + say(lo)))
        if 1100 <= n <= 1999 and n % 100 == 0:
            cands.add(say(n // 100) + " hundred")
        if 1000 < n < 10000 and n % 100 == 0:
            cands.add(say(n // 100) + " hundred")
        if m.group(2):
            out = set()
            for c in cands:
                words = c.split()
                last = words[-1]
                last = ORDINAL.get(last, (last[:-1] + "ieth") if last.endswith("y") else last + "th")
                out.add(" ".join(words[:-1] + [last]))
            cands = out
        forms = cands
    elif re.fullmatch(r"\d+\.\d+", t):
        whole, frac = t.split(".")
        forms = {say(int(whole)) + " point " + " ".join(ONES[int(d)] for d in frac)}
        if frac == "5" and int(whole) > 0:
            forms.add(say(int(whole)) + " and a half")          # "1.5" = "one and a half"
    if not forms:
        return set()
    return {re.sub(r"[^a-z]", "", f + (" percent" if percent else "")) for f in forms}


def tokens(text: str) -> list[str]:
    """Words of a text for comparison: lower case, punctuation off, hyphens split, contractions expanded."""
    text = text.replace("’", "'").replace("‘", "'").replace("%", " percent").lower()
    out = []
    for raw in re.split(r"[\s/–—-]+", text):
        w = re.sub(r"^[^\w%]+|[^\w%']+$", "", raw).strip("'")
        if not w:
            continue
        if re.search(r"\d", w):
            out.append(re.sub(r"(?<=\d)'?s$", "", w))   # "2's", "1990s": the same number, written by whisper
            continue
        w = CONTRACTIONS.get(w, ALIASES.get(w, w))
        for suf, rep in SUFFIXES:
            if w.endswith(suf) and " " not in w:
                w = w[: -len(suf)] + rep
        for part in w.split():
            part = part.replace("'s", "").replace("'", "") if part.endswith("'s") else part.replace("'", "")
            for pat, rep in SPELLING:
                part = pat.sub(rep, part)
            if part.endswith("s") and part[:-1] in NUMBER_WORDS:
                part = part[:-1]                              # "twos", "fifties"
            if part.endswith("ies") and part[:-3] + "y" in NUMBER_WORDS:
                part = part[:-3] + "y"
            if part:
                out.append(part)
    return out


def letters(words: list[str]) -> str:
    return re.sub(r"[^a-z0-9%]", "", "".join(words))


def digit_forms(digits: str) -> set[str]:
    """A digit run read as a number or digit by digit, a zero also as "oh" or "o" ("40" = "four o")."""
    forms = set(number_forms(digits))
    if len(digits) <= 4:
        acc = {""}
        for d in digits:
            acc = {x + y for x in acc for y in ({"zero", "oh", "o"} if d == "0" else {ONES[int(d)]})}
        forms |= acc
    return forms


def token_forms(w: str) -> set[str]:
    """Spoken forms of one comparison token, letters only.

    Identifiers of letters and digits ("a2", "4o", "gpt4") are read run by run, so "a two" = "a2" and
    "four o" = "4o" = "40"; a different digit stays a different form ("a three" is not "a2")."""
    grouped = re.fullmatch(r"\d{1,3}(,\d{3})+", w)
    w = re.sub(r"[^a-z0-9.%]", "", w)
    if re.fullmatch(r"[\d.,]+%?|\d+(st|nd|rd|th)", w):
        forms = number_forms(w) | (digit_forms(w) if w.isdigit() else set())
        if grouped:
            # Whisper writes thousands groups as pieces (" ,600"), so two numbers that meet are joined
            # ("2" ",600" ",000" = "2,600,000" for "two, six hundred thousand"): a comma may also part
            # two numbers if the right one does not start with a zero ("300,000" stays one number).
            g = grouped.group(0)
            for p in (m.start() for m in re.finditer(",", g)):
                if g[p + 1] != "0":
                    forms |= {x + y for x in token_forms(g[:p]) for y in token_forms(g[p + 1:])}
        return forms or {re.sub(r"[^a-z0-9]", "", w)}
    w = w.replace(".", "")
    if re.search(r"\d", w) and re.search(r"[a-z]", w):
        acc = {""}
        for run in re.findall(r"\d+|[a-z]+", w):
            acc = {x + f for x in acc for f in (digit_forms(run) if run.isdigit() else {run})}
        return acc
    return {w}


def digit_string(run: list[str]) -> str:
    """Letters of a run with every single digit word as its digit: "zero one zero one" = "0101" =
    "01 01". Digits keep their order and number, so a different or missing digit stays different."""
    return letters([DIGIT_OF.get(w, w) for w in run])


def same_spoken(a: list[str], b: list[str]) -> bool:
    """True if two token runs are the same speech written differently (split, digits, spelling).

    Every token stands for its spoken forms (token_forms); the runs are the same speech if one choice
    of forms gives the same letters on both sides. The check walks both runs token by token and keeps
    only the unmatched rest of the side that is ahead, so a long run of numbers ("six, seven, ..., ten,
    eleven" / "6, 7, ..., 10, 11") is compared number by number, without listing every combination."""
    if letters(a) == letters(b) or digit_string(a) == digit_string(b):
        return True
    fa, fb = [token_forms(w) for w in a], [token_forms(w) for w in b]
    seen: set[tuple[int, int, int, str]] = set()
    stack = [(0, 0, 0, "")]        # (tokens of a used, tokens of b used, side that is ahead, its rest)
    while stack:
        state = stack.pop()
        if state in seen:
            continue
        seen.add(state)
        i, j, side, rest = state
        if not rest:
            if i == len(fa) and j == len(fb):
                return True
            if i < len(fa):
                stack.extend((i + 1, j, 0, f) for f in fa[i])
            elif j < len(fb):
                stack.extend((i, j + 1, 1, f) for f in fb[j])
            continue
        if side == 0 and j < len(fb):
            nxt = [(i, j + 1, f) for f in fb[j]]
        elif side == 1 and i < len(fa):
            nxt = [(i + 1, j, f) for f in fa[i]]
        else:
            continue
        for ni, nj, f in nxt:
            if rest.startswith(f):
                stack.append((ni, nj, side, rest[len(f):]))
            elif f.startswith(rest):
                stack.append((ni, nj, 1 - side, f[len(rest):]))
    return False


def similar(a: list[str], b: list[str]) -> float:
    return difflib.SequenceMatcher(None, letters(a), letters(b)).ratio()


# ---------------------------------------------------------------- comparison

def names_in(text: str, lexicon_names: set[str], common: set[str]) -> set[str]:
    """Proper names of a turn, lower case: capitalised words not at a sentence start and never written
    lower-case anywhere in the script (`common`), plus the names listed in pronunciation.json."""
    found = set()
    for m in re.finditer(r"(?<![.!?:;«»\"”)]\s)(?<!^)\b([A-Z][a-z]+(?:'[A-Za-z]+)?)\b", text.strip()):
        word = m.group(1).lower().replace("'", "")
        if word not in common:
            found.add(word)
    for n in lexicon_names:
        if re.search(r"\b" + re.escape(n) + r"\b", text, re.I):
            found.add(n.lower())
    return found


def with_minus(heard: list[str], j1: int, j2: int, minus_at: set[int]) -> list[str]:
    """heard[j1:j2] with the spoken "minus" put back before every token a minus sign stood in front of,
    including the token right after the run ("a [minus] b" heard as "a -b")."""
    out = []
    for j in range(j1, j2 + 1):
        if j in minus_at:
            out.append("minus")
        if j < j2:
            out.append(heard[j])
    return out


def with_dashes(heard: list[str], j1: int, j2: int, dash_at: dict[int, int]) -> list[list[str]]:
    """heard[j1:j2] with the spoken "dash" put back before some of the tokens a hyphen stood in front of
    (also the token right after the run), every combination: whisper writes a hyphen both for a spoken
    dash ("r -x" = "r dash x") and inside a word ("dash -w" for "dash w"). Only the word dash is added,
    never a letter or a number. dash_at counts the hyphens in front of each token ("r - -": two)."""
    marks = [j for j in range(j1, j2 + 1) if j in dash_at]
    if sum(dash_at[j] for j in marks) > DASH_SUBSETS_MAX:
        choices = [{}, {j: dash_at[j] for j in marks}]
    else:
        choices = [dict(zip(marks, n)) for n in itertools.product(*(range(dash_at[j] + 1) for j in marks))]
    out = []
    for chosen in choices:
        run = []
        for j in range(j1, j2 + 1):
            run += ["dash"] * chosen.get(j, 0)
            if j < j2:
                run.append(heard[j])
        out.append(run)
    return out


def spell_out(expected: list[str], toks: list[str], starts: list[float], ends: list[float],
              marks: list) -> tuple[list[str], list[float], list[float], list]:
    """Recognised tokens with a word that is a run of letters the script spells out one by one split
    into those letters ("rwx" for "r w x", "drwx" for "d r w x"), times shared out, marks moved along.

    Only the split changes, never a letter, so the comparison itself treats both forms as the same
    speech already; the split only lets the alignment find the letters again, which keeps the numbers
    around them ("r w x is seven" / "rwx is 7") in step."""
    runs: set[str] = set()
    k = 0
    while k < len(expected):
        if not re.fullmatch(r"[a-z]", expected[k]):
            k += 1
            continue
        m = k
        while m < len(expected) and re.fullmatch(r"[a-z]", expected[m]):
            m += 1
        runs |= {"".join(expected[a:b]) for a in range(k, m) for b in range(a + 2, min(m, a + SPELLED_MAX) + 1)}
        k = m
    whole = set(expected)
    out_t, out_s, out_e, shift = [], [], [], []
    for j, t in enumerate(toks):
        shift.append(len(out_t))
        if t in runs and t not in whole:
            n, a, b = len(t), starts[j], ends[j]
            out_t += list(t)
            out_s += [round(a + (b - a) * p / n, 3) for p in range(n)]
            out_e += [round(a + (b - a) * (p + 1) / n, 3) for p in range(n)]
        else:
            out_t.append(t)
            out_s.append(starts[j])
            out_e.append(ends[j])
    shift.append(len(out_t))
    return out_t, out_s, out_e, [{shift[j]: m[j] for j in m} if isinstance(m, dict) else {shift[j] for j in m}
                                 for m in marks]


def with_times(heard: list[str], j1: int, j2: int) -> list[str]:
    """heard[j1:j2] with every "x" between two numbers as the spoken "times" ("300,000 x 5"); an "x"
    next to a word or a letter (a variable) stays "x"."""
    def number(j: int) -> bool:
        return 0 <= j < len(heard) and (bool(re.search(r"\d", heard[j])) or heard[j] in NUMBER_WORDS)
    return ["times" if heard[j] == "x" and number(j - 1) and number(j + 1) else heard[j] for j in range(j1, j2)]


def diff(expected: list[str], heard: list[str], names: set[str],
         minus_at: set[int] = frozenset(), dash_at: dict[int, int] | None = None) -> tuple[list[dict], list[dict]]:
    """Deviations [{op, i1, i2, j1, j2}] after the tolerance rules, and name mismatches."""
    hunks, name_hits = [], []
    ops = [o for o in difflib.SequenceMatcher(None, expected, heard, autojunk=False).get_opcodes() if o[0] != "equal"]
    # difflib can split one differently written span around a word both sides share ("and sixteen and
    # add sixteen" / "and16 and add16" aligns the bare "and"); such neighbours are compared as one span.
    merged: set[int] = set()
    for k in range(len(ops)):
        for m in range(k + 1, min(k + 3, len(ops))):
            if ops[m][1] - ops[m - 1][2] > MERGE_GAP:
                break
            if same_spoken(expected[ops[k][1]:ops[m][2]], heard[ops[k][3]:ops[m][4]]):
                merged.update(range(k, m + 1))
                break
    for k, (op, i1, i2, j1, j2) in enumerate(ops):
        if k in merged:
            continue
        e, h = expected[i1:i2], heard[j1:j2]
        if same_spoken(e, h):
            continue
        if "minus" in e and minus_at and same_spoken(e, with_minus(heard, j1, j2, minus_at)):
            continue
        if "times" in e and "x" in h and same_spoken(e, with_times(heard, j1, j2)):
            continue
        if "dash" in e and dash_at and any(same_spoken(e, r) for r in with_dashes(heard, j1, j2, dash_at)):
            continue
        if op == "replace" and len(h) > 1:
            # Digits share no token with number words, so difflib cannot anchor words the recognition
            # adds next to a differently written span ("... ten" / "... 10 in"); if the span is the
            # same speech without them, they are an insertion (and go through no_room like any other).
            tail = next((k for k in range(1, len(h)) if same_spoken(e, h[:len(h) - k])), 0)
            head = 0 if tail else next((k for k in range(1, len(h)) if same_spoken(e, h[k:])), 0)
            if tail:                           # extra words after the span: inserted behind it
                op, i1, j1 = "insert", i2, j2 - tail
            elif head:                         # extra words before the span: inserted in front of it
                op, i2, j2 = "insert", i1, j1 + head
            if tail or head:
                e, h = [], heard[j1:j2]
        if not h and all(w in FILLERS for w in e) and len(e) <= 1:
            continue
        if not e and all(w in FILLERS for w in h) and len(h) <= 1:
            continue
        name_part = [w for w in e if w in names]
        if op == "replace" and name_part:
            # Only the name is exempt (whisper cannot spell it); the rest of the run is compared.
            name_hits.append({"name": name_part[0], "i1": i1, "i2": i2, "j1": j1, "j2": j2})
            rest = [w for w in e if w not in names]
            if not rest or len(letters(h)) <= len(letters(name_part)) + 2 or similar(rest, h) >= NAME_SIMILAR:
                continue
        if op == "replace" and len(e) <= 2 and similar(e, h) >= NAME_SIMILAR:
            continue
        hunks.append({"op": op, "i1": i1, "i2": i2, "j1": j1, "j2": j2})
    return hunks, name_hits


def speech_share(audio: np.ndarray, a: float, b: float) -> float:
    """Share of 10 ms windows in [a, b] whose level is speech (above SPEECH_DB)."""
    x = audio[int(max(0.0, a) * RATE): int(max(a + 0.01, b) * RATE)]
    hop = RATE // 100
    n = len(x) // hop
    if n == 0:
        return 0.0
    db = 20 * np.log10(np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9)
    return float(np.mean(db > SPEECH_DB))


def no_room(h: dict, expected: list[str], heard: list[str], starts: list[float], ends: list[float],
            turn: dict, audio: np.ndarray, median_lps: float) -> str:
    """Why words that only the recognition has cannot have been spoken ('' if they can).

    Whisper invents closing phrases ("thank you for watching") at the end of a cut, often in both
    models. Spoken words need sound and time: words packed into a fraction of a second, words over
    silence, or extra words at a turn's edge that the turn's length has no room for are dismissed. A
    sentence the voice really added is loud, takes its time and makes the turn longer, and stays."""
    run = heard[h["j1"]:h["j2"]]
    a, b = starts[h["j1"]], ends[h["j2"] - 1]
    extra = len(letters(run))
    if len(run) >= 2 and extra / max(b - a, 0.02) > MAX_LPS:   # one word: whisper's times are too rough
        return f"{len(run)} words in {b - a:.2f} s"
    if b - a >= 0.2 and speech_share(audio, a, b) < 0.3:
        return "heard over silence"
    at_edge = h["i1"] == len(expected) or h["i1"] == 0
    if at_edge and median_lps:
        need = (len(letters(expected)) + extra) / median_lps
        if need > turn["seconds"] * (1 + RATE_DEVIATION_WARN) and len(run) >= 2:
            return f"turn has no room for it ({need:.1f} s needed, {turn['seconds']:.1f} s long)"
    return ""


def confirmed(hunk: dict, others: list[dict]) -> bool:
    lo, hi = hunk["i1"] - 1, max(hunk["i2"], hunk["i1"] + 1) + 1
    return any(o["i1"] < hi and max(o["i2"], o["i1"] + 1) > lo for o in others)


# ---------------------------------------------------------------- confirmed recognition artefacts

def load_artifacts(path: Path) -> list[dict] | None:
    """The entries of audiocheck_ok.json as token runs, None without the file; a malformed file stops."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path.name} is not valid JSON: {e}")
    entries = data.get("artifacts") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        sys.exit(f'{path.name}: expected {{"artifacts": [{{"expected": …, "heard": …, "why": …}}, …]}}')
    out = []
    for n, a in enumerate(entries, 1):
        heard = a.get("heard") if isinstance(a, dict) else None
        heard = [heard] if isinstance(heard, str) else heard if isinstance(heard, list) else []
        exp = tokens(a.get("expected") or "") if isinstance(a, dict) else []
        alts = [tokens(h) if isinstance(h, str) else [] for h in heard]
        if not exp or not alts or not all(alts) or not str(a.get("why") or "").strip():
            sys.exit(f"{path.name}, entry {n}: needs \"expected\" and \"heard\" (a text or a list of texts), "
                     f"both not empty, and \"why\"")
        if any(same_spoken(exp, h) for h in alts):
            sys.exit(f"{path.name}, entry {n}: \"heard\" already equals \"expected\", the entry confirms nothing")
        out.append({"n": n, "turn": a.get("turn"), "expected": exp, "heard": alts, "why": a["why"].strip(),
                    "text": a["expected"], "used": 0})
    return out


def explain(e: list[str], h: list[str], artifacts: list[dict], turn: str) -> tuple[int, ...] | None:
    """Numbers of the entries that turn the expected run into the heard one, None if they cannot.

    Each entry is a substitution of its expected tokens by one of its heard forms, applied where the
    expected tokens occur in the run as a whole; every other word must still be the same speech. An
    entry with a turn applies only there."""
    usable = [a for a in artifacts if a["turn"] in (None, turn)]
    stack: list[tuple[int, list[str], tuple[int, ...]]] = [(0, [], ())]
    tried = 0
    while stack and tried < 512:
        i, acc, used = stack.pop()
        if i == len(e):
            tried += 1
            if used and same_spoken(acc, h):
                return used
            continue
        stack.append((i + 1, acc + [e[i]], used))
        for a in usable:
            k = len(a["expected"])
            if e[i:i + k] == a["expected"]:
                stack.extend((i + k, acc + alt, used + (a["n"],)) for alt in a["heard"])
    return None


def explain_near(expected: list[str], heard: list[str], hunk: dict, artifacts: list[dict],
                 turn: str) -> tuple[int, ...] | None:
    """explain() for one deviation, also with up to NEAR_WORDS words of context on either side that
    are the same speech in script and recognition, nearest first.

    A word the voice says but whisper drops leaves no recognised text to name ("r w dash is six" heard
    as "rw is 6": only "dash" is missing); an entry may then name the words around it. The context is
    the same on both sides, so the entry must still turn the script into exactly what was heard."""
    i1, i2, j1, j2 = hunk["i1"], hunk["i2"], hunk["j1"], hunk["j2"]
    for width in range(2 * NEAR_WORDS + 1):
        for left in range(max(0, width - NEAR_WORDS), min(width, NEAR_WORDS) + 1):
            right = width - left
            if i1 - left < 0 or j1 - left < 0 or i2 + right > len(expected) or j2 + right > len(heard):
                continue
            if not all(same_spoken([expected[i1 - k]], [heard[j1 - k]]) for k in range(1, left + 1)):
                continue
            if not all(same_spoken([expected[i2 + k]], [heard[j2 + k]]) for k in range(right)):
                continue
            used = explain(expected[i1 - left:i2 + right], heard[j1 - left:j2 + right], artifacts, turn)
            if used is not None:
                return used
    return None


# ---------------------------------------------------------------- audio helpers

def decode(path: Path, rate: int = RATE) -> np.ndarray:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(rate),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def transcribe(model, audio: np.ndarray, offset: float) -> list[dict]:
    segments, _ = model.transcribe(audio, language="en", word_timestamps=True, beam_size=5,
                                   condition_on_previous_text=False, vad_filter=False)
    out: list[dict] = []
    for s in segments:
        for w in s.words or []:
            if W.norm(w.word) or "%" in w.word:
                out.append({"w": w.word.strip(), "start": round(offset + w.start, 3), "end": round(offset + w.end, 3)})
            elif w.word.strip(" ,.;:") == "-" and out:
                out[-1]["w"] += " -"          # a lone hyphen (a spoken "dash"), kept on the word before it
    return out


def flat_heard(heard: list[dict]) -> tuple[list[str], list[float], list[float], set[int], dict[int, int]]:
    """Comparison tokens of the recognised words, with start and end time of each token, the tokens a
    minus sign stood in front of ("A -B": the token "b") and the tokens a hyphen that may be a spoken
    "dash" stood in front of (every minus sign, and any other hyphen except one right before the word
    dash; a hyphen at the end of a word marks the next token, at the very end len(tokens)), counted.

    Whisper sometimes splits a number into word pieces ("55" ".8", "94" "%"); they are joined first."""
    merged: list[dict] = []
    for h in heard:
        if merged and re.match(r"^\s*([.,]\d|%)", h["w"]) and re.search(r"\d$", merged[-1]["w"]):
            merged[-1] = {**merged[-1], "w": merged[-1]["w"] + h["w"].strip()}
        else:
            merged.append(h)
    toks, times, ends, minus_at, dash_at = [], [], [], set(), {}
    dash = 0
    for h in merged:
        sign = False
        text = DASH_SIGN.sub(f" {DASH_MARK} ", MINUS_SIGN.sub(f" {MINUS_MARK} ", h["w"]))
        for t in tokens(text):
            if t in (MINUS_MARK, DASH_MARK):
                sign = sign or t == MINUS_MARK
                dash += 1
                continue
            if sign:
                minus_at.add(len(toks))
                sign = False
            if dash:
                dash_at[len(toks)] = dash
                dash = 0
            toks.append(t)
            times.append(h["start"])
            ends.append(h["end"])
    if dash:
        dash_at[len(toks)] = dash
    return toks, times, ends, minus_at, dash_at


def silences(path: Path) -> list[tuple[float, float]]:
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af",
                        f"silencedetect=noise={SILENCE_DB}dB:d=0.5", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends))


def ebur128(path: Path) -> tuple[list[tuple[float, float]], float, float]:
    """Momentary loudness [(t, M)], integrated loudness and true peak of a file."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, check=True)
    moments = [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET.*?M:\s*(-?[\d.]+|-inf)", r.stderr)
               if m != "-inf"]
    summary = r.stderr[r.stderr.rfind("Summary:"):]
    integrated = float(re.search(r"I:\s*(-?[\d.]+) LUFS", summary).group(1))
    peak = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    return moments, integrated, float(peak.group(1)) if peak and peak.group(1) != "-inf" else -99.0


def gated_loudness(values: list[float]) -> float | None:
    vals = [v for v in values if v > -70]
    if not vals:
        return None
    mean = 10 * np.log10(np.mean([10 ** (v / 10) for v in vals]))
    vals = [v for v in vals if v > mean - 10]
    return round(float(10 * np.log10(np.mean([10 ** (v / 10) for v in vals]))), 2)


def envelope(x: np.ndarray, rate: int, hop_s: float = 0.01) -> np.ndarray:
    hop = int(rate * hop_s)
    n = len(x) // hop
    e = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-10)
    return np.log10(e)


def sync(episode: np.ndarray, video: np.ndarray, rate: int) -> list[dict]:
    """Offset (s, positive = video late) and correlation of the video's sound against the episode,
    in windows of SYNC_WINDOW_S over the whole episode."""
    a, b = envelope(episode, rate), envelope(video, rate)
    win = int(SYNC_WINDOW_S * 100)
    out = []
    for start in range(0, max(1, len(a) - win // 2), win):
        x0 = a[start:start + win]
        if len(x0) < 1000:                              # under 10 s of sound: too short to judge
            continue
        best, best_lag = -2.0, 0
        for lag in range(-200, 201):                    # ±2 s
            lo = start + lag
            if lo < 0 or lo + len(x0) > len(b):
                continue
            x, y = x0 - x0.mean(), b[lo:lo + len(x0)] - b[lo:lo + len(x0)].mean()
            c = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
            if c > best:
                best, best_lag = c, lag
        out.append({"t": start / 100, "offset_s": round(best_lag * 0.01, 2), "correlation": round(best, 3)})
    return out


def dropouts(audio: np.ndarray, spans: list[tuple[float, float, str]]) -> list[tuple[float, int, str]]:
    """Holes inside speech: [(start s, length ms, turn)].

    A pause of the voice decays into silence over more than DROPOUT_EDGE_MS; a dropout cuts speech
    off: within DROPOUT_EDGE_MS before and after the hole the level is still above DROPOUT_EDGE_DB."""
    hop = RATE // 200                                  # 5 ms windows
    n = len(audio) // hop
    db = 20 * np.log10(np.sqrt(np.mean(audio[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9)
    edge = DROPOUT_EDGE_MS // 5
    q = np.concatenate(([0], (db < DROPOUT_DB).astype(np.int8), [0]))
    marks = np.flatnonzero(np.diff(q))
    out = []
    for a, b in zip(marks[::2], marks[1::2]):
        ms = int((b - a) * 5)
        if not DROPOUT_MS <= ms <= DROPOUT_MAX_MS or a < edge or b + edge > n:
            continue
        if db[a - edge:a].max() < DROPOUT_EDGE_DB or db[b:b + edge].max() < DROPOUT_EDGE_DB:
            continue
        t0 = a / 200
        name = next((nm for s0, s1, nm in spans if s0 + 0.3 < t0 < s1 - 0.3), None)
        if name:
            out.append((t0, ms, name))
    return out


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", help="slug of the video (explainers/<key>/video/)")
    ap.add_argument("--fresh", action="store_true", help="transcribe again, ignore the kept recognition")
    ap.add_argument("--listen", type=int, default=LISTEN_DEFAULT, help="length of the listening list")
    args = ap.parse_args()

    folder = C.video_dir(args.key)
    ep_file, script_file, mp3 = folder / "episode.json", folder / "script.json", folder / "episode.mp3"
    for f in (ep_file, script_file, mp3):
        if not f.exists():
            sys.exit(f"{C.rel(f)} is missing; first voice it: voice.py video {args.key}")
    out_file = folder / "audiocheck.json"
    old = {} if args.fresh or not out_file.exists() else json.loads(out_file.read_text(encoding="utf-8"))
    if out_file.exists():  # a crash must not leave an older "ok" behind; the kept recognition is in `old`
        out_file.write_text(json.dumps({**old, "verdict": "running"}, ensure_ascii=False) + "\n", encoding="utf-8")
    episode = json.loads(ep_file.read_text(encoding="utf-8"))
    chapters = json.loads(script_file.read_text(encoding="utf-8"))["chapters"]
    hard: list[str] = []
    warn: list[str] = []

    # --- the script turns against the voiced turns
    cfg = {"model": episode["model"], "voice_settings": episode["voice_settings"]}
    spoken = V.spoken_turns(chapters, {"A": episode["voices"]["A"]}, cfg)
    by_turn = {(t["chapter"], t["turn"]): t for t in episode["turns"]}
    for s in spoken:
        t = by_turn.get((s.chapter, s.index))
        if t is None:
            hard.append(f"{s.chapter}#{s.index}: turn missing in episode.json (not voiced)")
        elif t["key"] != s.key:
            hard.append(f"{s.chapter}#{s.index}: script changed since the voice-over (cache key differs)")
    if len(episode["turns"]) != len(spoken):
        hard.append(f"episode.json has {len(episode['turns'])} turns, the script {len(spoken)}")
    text_of = {(s.chapter, s.index): s.text for s in spoken}
    original = {(c["id"], i): t["text"] for c in chapters for i, t in enumerate(c["turns"])}
    lexicon_names = {r["text"] for r in V.lexicon_rules()
                     if r["text"][:1].isupper() and not r["text"].isupper()}
    common = set(re.findall(r"\b[a-z][a-z']+\b", " ".join(original.values())))
    artifacts = load_artifacts(folder / OK_FILE)
    confirmed_all: list[dict] = []

    # --- lengths
    mp3_s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                  "default=nw=1:nk=1", str(mp3)], capture_output=True, text=True).stdout)
    if abs(mp3_s - episode["seconds"]) > 0.5:
        hard.append(f"episode.mp3 is {mp3_s:.2f} s long, episode.json says {episode['seconds']:.2f} s")
    timing_file = folder / "timing.json"
    if timing_file.exists():
        timing = json.loads(timing_file.read_text(encoding="utf-8"))
        last = episode["turns"][-1]
        if abs(timing["seconds"] - (last["start"] + last["seconds"])) > 0.1 or timing.get("source") != "episode":
            hard.append(f"timing.json ({timing['seconds']:.2f} s, source {timing.get('source')}) does not match "
                        f"the voice-over; rebuild it with build_timing.py <key> --voiced")

    # --- recognition
    stamp = hashlib.sha256(mp3.read_bytes()).hexdigest()[:16]
    kept = {t["key"]: t for t in old.get("turns", [])} if old.get("source_size") == stamp else {}
    audio = decode(mp3)
    models: dict[str, object] = {}

    def model(name: str):
        if name not in models:
            models[name] = W.load_model(name)
        return models[name]

    def heard_by(name: str, t: dict, cache: dict) -> list[dict]:
        if name in cache:
            return cache[name]
        a = max(0.0, t["start"] - 0.15)
        b = min(len(audio) / RATE, t["start"] + t["seconds"] + 0.15)
        cache[name] = transcribe(model(name), audio[int(a * RATE): int(b * RATE)], a)
        return cache[name]

    turns_out, listen, name_first = [], [], {}
    lps_all = sorted(len(letters(tokens(text_of[(t["chapter"], t["turn"])]))) / t["seconds"]
                     for t in episode["turns"] if (t["chapter"], t["turn"]) in text_of)
    median_lps = lps_all[len(lps_all) // 2] if lps_all else 0.0
    for n, t in enumerate(episode["turns"], 1):
        key = (t["chapter"], t["turn"])
        if key not in text_of:
            continue
        cache = dict(kept.get(t["key"], {}).get("heard", {}))
        expected = tokens(text_of[key])
        names = names_in(original[key], lexicon_names, common)
        names = {w for nm in names for w in tokens(nm)}
        h1 = heard_by(MODELS[0], t, cache)
        tok1, time1, end1, minus1, dash1 = flat_heard(h1)
        tok1, time1, end1, (minus1, dash1) = spell_out(expected, tok1, time1, end1, [minus1, dash1])
        hunks1, names1 = diff(expected, tok1, names, minus1, dash1)
        hunks, names2, tok2, hunks2 = [], [], [], []
        if hunks1 or names1:
            tok2, time2, end2, minus2, dash2 = flat_heard(heard_by(MODELS[1], t, cache))
            tok2, _, _, (minus2, dash2) = spell_out(expected, tok2, time2, end2, [minus2, dash2])
            hunks2, names2 = diff(expected, tok2, names, minus2, dash2)
            hunks = [h for h in hunks1 if confirmed(h, hunks2)]
        dismissed = []
        for h in list(hunks):
            if h["op"] != "insert":
                continue
            why = no_room(h, expected, tok1, time1, end1, t, audio, median_lps)
            if why:
                hunks.remove(h)
                dismissed.append({"heard": " ".join(tok1[h["j1"]:h["j2"]]), "t": round(time1[h["j1"]], 2), "why": why})
            names2_set = {x["name"] for x in names2}
            names1 = [x for x in names1 if x["name"] in names2_set]

        def issue_of(h: dict) -> dict:
            e, heard_run = expected[h["i1"]:h["i2"]], tok1[h["j1"]:h["j2"]]
            at = time1[h["j1"]] if h["j1"] < len(time1) else (time1[-1] if time1 else t["start"])
            if h["op"] == "delete" and h["j1"] > 0:
                at = time1[h["j1"] - 1]
            kind = {"delete": "missing", "insert": "extra", "replace": "changed"}[h["op"]]
            ctx = " ".join(expected[max(0, h["i1"] - 3):h["i1"]]) + " [" + " ".join(e) + "] " + \
                " ".join(expected[h["i2"]:h["i2"] + 3])
            return {"kind": kind, "t": round(at, 2), "expected": " ".join(e), "heard": " ".join(heard_run),
                    "context": ctx.strip(), "words": max(len(e), len(heard_run))}

        # A deviation counts as a confirmed artefact only if the entries explain it in both models: the
        # first model's run and every second-model deviation at the same place.
        turn_confirmed = []
        for h in list(hunks) if artifacts else []:
            runs = [(tok1, h)] + [(tok2, o) for o in hunks2 if confirmed(h, [o])]
            used = [explain_near(expected, r, o, artifacts, f"{t['chapter']}#{t['turn']}") for r, o in runs]
            if all(u is not None for u in used):
                hunks.remove(h)
                numbers = sorted({n for u in used for n in u})
                for a in artifacts:
                    a["used"] += a["n"] in numbers
                turn_confirmed.append({**issue_of(h), "entries": numbers,
                                       "why": "; ".join(a["why"] for a in artifacts if a["n"] in numbers)})
        issues = [issue_of(h) for h in hunks]
        for i in issues:
            touched = (i["expected"] + " " + i["heard"]).split()
            i["critical"] = any(w in NEGATIONS or re.search(r"\d", w) or w in NUMBER_WORDS for w in touched)
        wrong = sum(i["words"] for i in issues)
        wer = wrong / max(1, len(expected))
        turn_hard = []
        if wer > TURN_WER_HARD:
            turn_hard.append(f"{wer:.0%} of the words deviate")
        for i in issues:
            if i["words"] >= RUN_HARD:
                turn_hard.append(f"{i['words']} words in a row {i['kind']} at {mmss(i['t'])}")
            elif i["critical"] and not (i["kind"] == "extra" and i["words"] == 1):
                # A lone extra token is often whisper hearing the fading end of a word ("score. 4."):
                # always listed, not blocking. A number or negation missing or changed blocks.
                turn_hard.append(f"negation or number {i['kind']} at {mmss(i['t'])}: "
                                 f"\"{i['expected']}\" -> \"{i['heard']}\"")
        for th in turn_hard:
            hard.append(f"{t['chapter']}#{t['turn']}: {th}")
        for i in issues:
            listen.append({**i, "turn": f"{t['chapter']}#{t['turn']}",
                           "severity": 3 if i["critical"] else 2 if i["words"] >= 2 else 1})
        for x in names1:
            if x["name"] not in name_first:
                at = time1[x["j1"]] if x["j1"] < len(time1) else t["start"]
                name_first[x["name"]] = {"kind": "name", "t": round(at, 2), "turn": f"{t['chapter']}#{t['turn']}",
                                         "expected": " ".join(expected[x["i1"]:x["i2"]]),
                                         "heard": " ".join(tok1[x["j1"]:x["j2"]]), "severity": 0,
                                         "context": " ".join(expected[max(0, x["i1"] - 3):x["i2"] + 3])}
        words_n = len(original[key].split())
        letters_n = len(letters(expected))
        turns_out.append({"chapter": t["chapter"], "turn": t["turn"], "key": t["key"], "start": t["start"],
                          "seconds": t["seconds"], "words": words_n, "lps": round(letters_n / t["seconds"], 2),
                          "wer": round(wer, 3), "issues": issues, "dismissed": dismissed, "heard": cache})
        if turn_confirmed:
            turns_out[-1]["confirmed"] = turn_confirmed
            confirmed_all += [{**c, "turn": f"{t['chapter']}#{t['turn']}"} for c in turn_confirmed]
        print(f"[{n}/{len(episode['turns'])}] {t['chapter']}#{t['turn']}: "
              f"{len(issues)} deviation(s), {wer:.1%}"
              + (f", {len(turn_confirmed)} confirmed" if turn_confirmed else ""), flush=True)

    # --- signal
    turn_spans = [(t["start"], t["start"] + t["seconds"], f"{t['chapter']}#{t['turn']}") for t in episode["turns"]]
    signal: dict = {"silences": [], "dropouts": [], "loudness": {}}
    for s0, s1 in silences(mp3):
        for a, b, name in turn_spans:
            if s0 > a + 0.3 and s1 < b - 0.3:
                d = s1 - s0
                signal["silences"].append({"turn": name, "t": round(s0, 2), "seconds": round(d, 2)})
                if d >= SILENCE_HARD_S:
                    hard.append(f"{name}: {d:.1f} s of silence at {mmss(s0)}")
                elif d >= SILENCE_WARN_S:
                    warn.append(f"{name}: {d:.1f} s of silence at {mmss(s0)}")
                    listen.append({"kind": "silence", "t": round(s0, 2), "turn": name, "expected": "",
                                   "heard": f"{d:.1f} s pause", "context": "", "severity": 2})
    heard_of = {f"{x['chapter']}#{x['turn']}": x["heard"].get(MODELS[0], []) for x in turns_out}
    for t0, ms, name in dropouts(audio, turn_spans):
        # Where the hole lies in the recognised words: inside a word is a cut, between two words
        # (often a comma before a plosive) more likely a hard-edged pause.
        words = heard_of.get(name, [])
        inside = next((w for w in words if w["start"] < t0 and w["end"] > t0 + ms / 1000), None)
        before = next((w for w in reversed(words) if w["end"] <= t0 + 0.1), None)
        after = next((w for w in words if w["start"] >= t0 + ms / 1000 - 0.1), None)
        if inside or not (before and after):
            where, sev = f"inside \"{inside['w'].strip()}\"" if inside else "in the middle of speech", 2
        else:
            where, sev = f"between \"{before['w'].strip()}\" and \"{after['w'].strip()}\"", 1
        signal["dropouts"].append({"turn": name, "t": round(t0, 2), "ms": ms, "where": where})
        listen.append({"kind": "dropout", "t": round(t0, 2), "turn": name, "expected": "",
                       "heard": f"{ms} ms hole {where}", "context": "", "severity": sev})
    clipped = int(np.sum(np.abs(audio) >= CLIP_LEVEL))
    moments, integrated, true_peak = ebur128(mp3)
    signal["loudness"] = {"integrated_lufs": integrated, "true_peak_dbtp": true_peak, "clipped_samples": clipped}
    if clipped > 0:
        hard.append(f"{clipped} clipped samples (|x| >= {CLIP_LEVEL})")
    if true_peak > TRUE_PEAK_WARN:
        warn.append(f"true peak {true_peak:.1f} dBTP above {TRUE_PEAK_WARN} dBTP")
    if not LOUDNESS_RANGE[0] <= integrated <= LOUDNESS_RANGE[1]:
        warn.append(f"loudness {integrated:.1f} LUFS outside {LOUDNESS_RANGE}")
    prev = None
    rates = sorted(x["lps"] for x in turns_out)
    median_rate = rates[len(rates) // 2] if rates else 0
    for x in turns_out:
        lufs = gated_loudness([m for t, m in moments if x["start"] + 0.4 <= t <= x["start"] + x["seconds"]])
        x["lufs"] = lufs
        name = f"{x['chapter']}#{x['turn']}"
        if prev is not None and lufs is not None and abs(lufs - prev) > TURN_JUMP_WARN:
            warn.append(f"{name}: loudness jumps by {lufs - prev:+.1f} LU against the turn before")
            listen.append({"kind": "loudness", "t": x["start"], "turn": name, "expected": "",
                           "heard": f"{lufs - prev:+.1f} LU against the turn before", "context": "", "severity": 1})
        prev = lufs if lufs is not None else prev
        if median_rate and abs(x["lps"] / median_rate - 1) > RATE_DEVIATION_WARN:
            warn.append(f"{name}: speaking rate {x['lps']:.1f} letters/s, median {median_rate:.1f}")
            listen.append({"kind": "rate", "t": x["start"], "turn": name, "expected": "",
                           "heard": f"{x['lps']:.1f} instead of ~{median_rate:.1f} letters/s", "context": "", "severity": 1})

    # --- the packaged video, if it exists
    video_file = folder / "package" / "video.mp4"
    offset = 0.0
    pkg_info = None
    if video_file.exists():
        vaudio = decode(video_file)
        vdur = len(vaudio) / RATE
        rms = float(np.sqrt(np.mean(vaudio ** 2))) if len(vaudio) else 0.0
        pkg_info = {"seconds": round(vdur, 2), "rms": round(rms, 4)}
        if rms < 0.005:
            hard.append("package/video.mp4 is silent (was the link remotion/public/audio/<key> missing during the render?)")
        else:
            windows = sync(audio, vaudio, RATE)
            pkg_info["sync"] = windows
            offset = windows[0]["offset_s"] if windows else 0.0
            pkg_info.update({"offset_s": offset, "correlation": min((w["correlation"] for w in windows), default=0.0)})
            for w in windows:
                if w["correlation"] < SYNC_MIN_CORR:
                    hard.append(f"sound in package/video.mp4 from {mmss(w['t'])} does not match episode.mp3 "
                                f"(correlation {w['correlation']:.2f}); package with an old voice-over?")
                elif abs(w["offset_s"]) > SYNC_HARD_S:
                    hard.append(f"sound in package/video.mp4 from {mmss(w['t'])} is shifted by {w['offset_s']:+.2f} s")
        if mp3.stat().st_mtime > video_file.stat().st_mtime:
            hard.append("episode.mp3 is newer than package/video.mp4: package again first (package.py)")
        if vdur + 0.05 < mp3_s:
            hard.append(f"package/video.mp4 ({vdur:.2f} s) is shorter than the voice-over ({mp3_s:.2f} s)")
    else:
        pkg_info = {"pending": "package/video.mp4 does not exist yet; the sound in the package is checked after package.py"}

    # --- listening list
    names_sorted = sorted(name_first.values(), key=lambda x: x["t"])
    always = [x for x in listen if x["severity"] >= 3]
    rest = [x for x in listen if x["severity"] < 3]
    picked = always + sorted(rest, key=lambda x: (-x["severity"], x["t"]))[: max(0, args.listen - len(always))]
    picked = sorted(picked, key=lambda x: x["t"]) + names_sorted
    for x in picked:
        x["video"] = mmss(x["t"] + offset)
    result = {"key": args.key, "source_size": stamp, "models": list(MODELS),
              "verdict": "blocked" if hard else "ok", "hard": hard, "warnings": warn,
              "listen": picked, "listen_dropped": len(listen) - (len(picked) - len(names_sorted)),
              "signal": signal, "package": pkg_info, "turns": turns_out,
              "params": {"silence_warn_s": SILENCE_WARN_S, "silence_hard_s": SILENCE_HARD_S,
                         "turn_wer_hard": TURN_WER_HARD, "run_hard": RUN_HARD, "turn_jump_warn": TURN_JUMP_WARN}}
    unused = []
    if artifacts is not None:
        for c in confirmed_all:
            c["video"] = mmss(c["t"] + offset)
        unused = [f"{a['n']}: \"{a['text']}\"" + (f" ({a['turn']})" if a["turn"] else "") for a in artifacts if not a["used"]]
        result.update({"confirmed": confirmed_all, "artifacts_unused": unused})
    tmp = out_file.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(out_file)

    print(f"\n{args.key}: loudness {integrated:.1f} LUFS, true peak {true_peak:.1f} dBTP, "
          f"median speaking rate {median_rate:.1f} letters/s" +
          (f", package sound offset {offset:+.2f} s, correlation {pkg_info.get('correlation', 0):.2f}" if "correlation" in pkg_info
           else ", package check pending (no package/video.mp4 yet)" if "pending" in pkg_info else ""))
    print("\nListening list (time in the video, expected -> recognised):")
    if not picked:
        print("  nothing")
    for x in picked:
        if x["kind"] in ("silence", "dropout", "loudness", "rate"):
            print(f"  {x['video']}  {x['turn']:<16} {x['kind']}: {x['heard']}")
        else:
            print(f"  {x['video']}  {x['turn']:<16} {x['kind']}: \"{x['expected']}\" -> \"{x['heard']}\"   ({x['context']})")
    if result["listen_dropped"]:
        print(f"  (+{result['listen_dropped']} smaller places in {out_file.name})")
    for w in warn:
        print(f"  warning: {w}")
    if artifacts is not None:
        print(f"\nConfirmed ({OK_FILE}): {len(confirmed_all)} deviation(s) as recognition artefacts, "
              f"not counted as errors")
        for c in confirmed_all:
            print(f"  {c['video']}  {c['turn']:<16} \"{c['expected']}\" -> \"{c['heard']}\"   "
                  f"(entry {', '.join(map(str, c['entries']))})")
        for u in unused:
            print(f"  entry {u} matches nothing")
    print(f"\n{C.rel(out_file)}")
    if hard:
        for h in hard:
            print(f"  HARD: {h}")
        sys.exit(f"BLOCKED: {len(hard)} hard error(s) in the sound")
    print("Sound gate passed.")


if __name__ == "__main__":
    main()
