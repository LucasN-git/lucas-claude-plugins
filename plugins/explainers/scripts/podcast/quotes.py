"""Deterministic check that a quote really stands in the paper.

The language model writes quotes from the text it was given. This module decides, without any
model, whether each quote occurs in the extracted PDF text, so a paraphrase or an altered
sentence that pretends to be a quote cannot reach the podcast.

The paper is extracted twice (see podcast.py): `pdftotext -raw` (reading order of the content
stream, clean for OCR scans) and the default mode (better for some born-digital layouts). A quote
counts if either extraction contains it.

Results:
  exact   — the quote's words stand contiguously in the paper (after normalising whitespace,
            ligatures, punctuation, hyphenation at line ends and case)
  layout  — the quote's words stand in the paper in the same order, but split into pieces
            between which whole lines of another column were interleaved by the extraction
  missing — anything else; the pipeline refuses to voice a script that contains it

What "layout" tolerates, and why it cannot hide an edit: a piece may only end at the end of a
line and the next piece may only start at the beginning of a line, at most MAX_GAP words further
on, and no word of the quote may be skipped. A changed, inserted, dropped or reordered word
inside a line therefore always fails. The one edit it cannot see is the silent omission of whole
printed lines; such quotes are rare and shown as `layout` in the rendered script.

An ellipsis ("..." or "…") marks an omission the listener is told about. Each fragment around it
must itself be at least MIN_FRAGMENT words long and the fragments must follow each other in the
paper within MAX_SPAN words, so an ellipsis cannot stitch a sentence together from words found
anywhere in the paper.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Interleaved text between two pieces of one quote: a few lines of the other column.
MAX_GAP = 60
# Fragments around an ellipsis must follow each other within this many words.
MAX_SPAN = 400
# Below these lengths a "quote" is too unspecific to verify; it fails.
MIN_QUOTE = 5
MIN_FRAGMENT = 4

_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st"}
_ELLIPSIS = re.compile(r"\s*(?:\.\s*\.\s*\.|…)\s*")
# Digits are split from letters so footnote markers glued to a word ("2MISQ") become own tokens.
_TOKEN = re.compile(r"[a-z]+|[0-9]+")


def _clean(text: str) -> str:
    for k, v in _LIGATURES.items():
        text = text.replace(k, v)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("­", "")  # soft hyphen
    # Re-join words hyphenated across a line break: "knowl-\nedge" -> "knowledge".
    return re.sub(r"(\w)-[ \t]*\n\s*(\w)", r"\1\2", text)


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(_clean(text).lower())


@dataclass
class Page:
    number: int  # 1-based index of the page in the PDF file, not the printed journal page
    tokens: list[str]
    line_start: list[bool]  # token begins a printed line


@dataclass
class Source:
    """Two extractions of one PDF; a quote counts if either contains it."""
    primary: list[Page]
    alternative: list[Page]


@dataclass
class Match:
    status: str  # exact | layout | missing
    page: int | None
    detail: str = ""


def load_pages(text_with_markers: str) -> list[Page]:
    """Split the extracted text at the page markers written by podcast.py."""
    parts = re.split(r"^=== PDF PAGE (\d+) ===$", text_with_markers, flags=re.M)
    pages = []
    for i in range(1, len(parts) - 1, 2):
        toks: list[str] = []
        starts: list[bool] = []
        for line in _clean(parts[i + 1]).lower().split("\n"):
            lt = _TOKEN.findall(line)
            toks += lt
            starts += [True] + [False] * (len(lt) - 1) if lt else []
        pages.append(Page(int(parts[i]), toks, starts))
    return pages


class _Doc:
    def __init__(self, pages: list[Page]):
        self.toks: list[str] = []
        self.start: list[bool] = []
        self.page: list[int] = []
        for p in pages:
            self.toks += p.tokens
            self.start += p.line_start
            self.page += [p.number] * len(p.tokens)
        self.index: dict[str, list[int]] = {}
        for n, t in enumerate(self.toks):
            self.index.setdefault(t, []).append(n)

    def line_end(self, pos: int) -> bool:
        """True if pos is just past the last token of a line."""
        return pos >= len(self.toks) or self.start[pos]


def _run(doc: _Doc, p: int, q: list[str], i: int) -> tuple[int, int]:
    """Length of the stretch where the paper from p reads exactly like the quote from i.

    Returns (quote tokens consumed, paper tokens consumed). Besides equal tokens it accepts the
    two extraction defects that keep every word: a word split across a line break without
    hyphen ("trans" "mitting") and two quote words glued together in the paper ("newtraining").
    """
    d = doc.toks
    qi, dj = i, p
    while qi < len(q) and dj < len(d):
        if d[dj] == q[qi]:
            qi, dj = qi + 1, dj + 1
        elif dj + 1 < len(d) and d[dj] + d[dj + 1] == q[qi]:
            qi, dj = qi + 1, dj + 2
        elif qi + 1 < len(q) and d[dj] == q[qi] + q[qi + 1]:
            qi, dj = qi + 2, dj + 1
        else:
            break
    return qi - i, dj - p


def _locate(doc: _Doc, q: list[str], lo: int, hi: int) -> tuple[int, int, str] | None:
    """Find q starting in [lo, hi). Returns (start, end, status) of the first match."""
    for p in doc.index.get(q[0], ()):
        if p < lo or p >= hi:
            continue
        lq, ld = _run(doc, p, q, 0)
        if lq == len(q):
            return p, p + ld, "exact"
        # Continue as pieces only where the first piece ends exactly at a line end.
        i, end = lq, p + ld
        while lq and i < len(q) and doc.line_end(end):
            nxt = None
            for s in doc.index.get(q[i], ()):
                if end < s <= end + MAX_GAP and doc.start[s]:
                    lq, ld = _run(doc, s, q, i)
                    if lq and (i + lq == len(q) or doc.line_end(s + ld)):
                        nxt = (s, lq, ld)
                        break
            if nxt is None:
                break
            s, lq, ld = nxt
            i, end = i + lq, s + ld
        if i == len(q):
            return p, end, "layout"
    return None


def _find(fragments: list[list[str]], pages: list[Page]) -> Match:
    doc = _Doc(pages)
    statuses: list[str] = []
    first_page = None
    lo, hi = 0, len(doc.toks)
    for frag in fragments:
        hit = _locate(doc, frag, lo, hi)
        if hit is None:
            return Match("missing", None, f"not in the paper: '{' '.join(frag[:10])}…'")
        start, end, status = hit
        statuses.append(status)
        if first_page is None:
            first_page = doc.page[start]
        lo, hi = end, end + MAX_SPAN
    return Match("layout" if "layout" in statuses else "exact", first_page)


def find(quote: str, source: Source) -> Match:
    fragments = [tokens(f) for f in _ELLIPSIS.split(quote)]
    fragments = [f for f in fragments if f]
    if sum(map(len, fragments)) < MIN_QUOTE:
        return Match("missing", None, f"too short to verify (under {MIN_QUOTE} words)")
    if len(fragments) > 1 and min(map(len, fragments)) < MIN_FRAGMENT:
        return Match("missing", None,
                     f"a fragment around an ellipsis is under {MIN_FRAGMENT} words")
    first = _find(fragments, source.primary)
    if first.status == "exact":
        return first
    second = _find(fragments, source.alternative)
    rank = {"exact": 0, "layout": 1, "missing": 2}
    return min(first, second, key=lambda m: rank[m.status])
