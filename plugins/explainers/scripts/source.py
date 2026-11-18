#!/usr/bin/env python3
"""Prepare the source of one explainer: one PDF, its metadata and its extracted text.

    python3 source.py <key> <pdf | folder | pdf pdf ...> [--title T] [--authors A] [--year Y]
                      [--venue V] [--kind paper|course] [--bib FILE [--bibkey K]] [--force]
    python3 source.py <key> --meta-only [--title T ...]      update source.json only

Writes into <workspace>/explainers/<key>/ (workspace = $EXPLAINERS_HOME or the current directory):

  source.pdf     the source as one PDF. One PDF is copied. A folder (its *.pdf files in name order)
                 or several PDFs (in the given order) are joined with pdfunite, e.g. the lecture
                 slides and supplements of one course topic.
  source.json    {"key", "kind", "title", "authors", "year", "venue", "description", "parts"}.
                 Fields given on the command line or found in --bib win over existing ones; the
                 rest is kept. parts lists every joined PDF with its page range in source.pdf.
                 title/authors/year/venue may stay empty for a paper: the podcast dossier finds them,
                 and voice.py / package.py fall back to the dossier. A course video needs --title.
  text.txt       pdftotext -raw with "=== PDF PAGE n ===" markers (goes to the model)
  text.alt.txt   pdftotext default mode, second chance for the quote check

Nothing here calls a model or a paid API. Needs poppler (pdftotext, pdfunite, pdfinfo).
A scanned PDF without a text layer (under MIN_CHARS_PER_PAGE characters per page) stops with a hint
to run OCR first (for example ocrmypdf).
"""

from __future__ import annotations

import argparse
import filecmp
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

# A PDF without a text layer yields (almost) nothing per page; below these limits extraction stops.
MIN_CHARS_PER_PAGE = 100
MIN_TEXT = 500


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def write(p: Path, text: str) -> None:
    """Atomic write: an interrupted run never leaves a half-written file for the next run."""
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(p)


def need(tool: str) -> None:
    if not shutil.which(tool):
        sys.exit(f"{tool} not found; install poppler (macOS: brew install poppler, "
                 "Debian/Ubuntu: apt install poppler-utils)")


def pages_of(pdf: Path) -> int:
    need("pdfinfo")
    r = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    sys.exit(f"pdfinfo cannot read {pdf}: {r.stderr.strip()[:200]}")


def _pdftotext(pdf: Path, mode: list[str]) -> str:
    need("pdftotext")
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", *mode, str(pdf), "-"], capture_output=True,
                       text=True, check=True)
    pages = r.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return "\n".join(f"=== PDF PAGE {i} ===\n{p.strip()}\n" for i, p in enumerate(pages, 1))


def extract(pdf: Path, out: Path) -> None:
    """Two extractions of the same PDF.

    text.txt (-raw, content-stream order) goes to the model: for OCR scans it keeps each column's
    lines in reading order, where the default mode merges lines of both columns mid-word
    ("perforKnowledge"). text.alt.txt (default mode) is only a second chance for the quote check,
    for born-digital PDFs whose content stream is out of reading order.
    """
    text = _pdftotext(pdf, ["-raw"])
    pages = max(1, text.count("=== PDF PAGE"))
    body = len(text) - pages * len("=== PDF PAGE 00 ===\n")
    if body < MIN_TEXT or body / pages < MIN_CHARS_PER_PAGE:
        sys.exit(f"extracted text is suspiciously short ({body} chars on {pages} pages); scanned PDF without a "
                 "text layer? Run OCR first (for example: ocrmypdf in.pdf out.pdf) and pass the result.")
    out.mkdir(parents=True, exist_ok=True)
    write(out / "text.alt.txt", _pdftotext(pdf, []))
    write(out / "text.txt", text)
    log(f"extract: {text.count('=== PDF PAGE')} pages, {len(text):,} chars -> {C.rel(out / 'text.txt')}")


def collect(inputs: list[str]) -> list[Path]:
    pdfs: list[Path] = []
    for raw in inputs:
        p = Path(raw).expanduser().resolve()
        if p.is_dir():
            found = sorted(x for x in p.iterdir() if x.suffix.lower() == ".pdf" and x.is_file())
            if not found:
                sys.exit(f"no *.pdf in {p}")
            pdfs += found
        elif p.is_file() and p.suffix.lower() == ".pdf":
            pdfs.append(p)
        else:
            sys.exit(f"not a PDF or a folder of PDFs: {p}")
    return pdfs


def build_pdf(pdfs: list[Path], target: Path) -> list[dict]:
    """source.pdf from one or more PDFs; returns the parts with their page ranges."""
    parts, first = [], 1
    for p in pdfs:
        n = pages_of(p)
        parts.append({"file": p.name, "pages": [first, first + n - 1]})
        first += n
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "source.pdf"
        if len(pdfs) == 1:
            shutil.copyfile(pdfs[0], out)
        else:
            need("pdfunite")
            subprocess.run(["pdfunite", *map(str, pdfs), str(out)], check=True)
        shutil.move(str(out), str(target))
    return parts


def prepare(key: str, inputs: list[str], meta: dict, force: bool = False) -> Path:
    """Callable from other scripts (podcast.py --pdf). Returns the item folder."""
    folder = C.item_dir(key)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "source.pdf"
    old = C.source_meta(key)
    if inputs:
        pdfs = collect(inputs)
        if target.exists() and not force:
            if len(pdfs) == 1 and filecmp.cmp(pdfs[0], target, shallow=False):
                # Same file again: keep it and its text (the quote checks stay valid).
                meta["parts"] = old.get("parts") or [{"file": pdfs[0].name, "pages": [1, pages_of(target)]}]
                inputs = []
            else:
                sys.exit(f"{C.rel(target)} exists already; pass --force to replace it (this re-extracts the "
                         "text, so every script built from it must be checked again)")
        else:
            meta["parts"] = build_pdf(pdfs, target)
    elif not target.exists() and not meta.get("_meta_only"):
        sys.exit(f"no source yet for {key}: pass a PDF, a folder of PDFs or several PDFs")
    meta.pop("_meta_only", None)
    merged = {"key": key, "kind": "paper", "title": "", "authors": "", "year": "", "venue": "",
              "description": "", "parts": [], **old, **{k: v for k, v in meta.items() if v not in (None, "")}}
    write(folder / "source.json", json.dumps(merged, ensure_ascii=False, indent=2) + "\n")
    if inputs or not (folder / "text.txt").exists():
        if target.exists():
            extract(target, folder)
    log(f"source: {C.rel(folder)} ({merged['kind']}, {len(merged['parts'])} part(s))")
    return folder


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key")
    ap.add_argument("inputs", nargs="*", help="a PDF, a folder of PDFs, or several PDFs")
    ap.add_argument("--title")
    ap.add_argument("--authors", help='e.g. "Jane Smith; John Doe"')
    ap.add_argument("--year")
    ap.add_argument("--venue", help="journal or conference; for a course: the course name")
    ap.add_argument("--description", help="optional Markdown, used in the upload package")
    ap.add_argument("--kind", choices=["paper", "course"])
    ap.add_argument("--bib", type=Path, help="optional .bib file to take title/authors/year/venue from")
    ap.add_argument("--bibkey", help="entry in --bib (default: the key)")
    ap.add_argument("--meta-only", action="store_true", help="only update source.json")
    ap.add_argument("--force", action="store_true", help="replace an existing source.pdf")
    a = ap.parse_args()
    meta: dict = {"title": a.title, "authors": a.authors, "year": a.year, "venue": a.venue,
                  "description": a.description, "kind": a.kind}
    if a.bib:
        f = C.bib_fields(a.bib, a.bibkey or a.key)
        if f is None:
            sys.exit(f"entry {a.bibkey or a.key} not in {a.bib}")
        bib = {"title": f.get("title"), "authors": f.get("author", "").replace(" and ", "; "),
               "year": f.get("year"), "venue": f.get("journal") or f.get("booktitle")}
        meta = {**bib, **{k: v for k, v in meta.items() if v}}
    if a.meta_only:
        if a.inputs:
            sys.exit("--meta-only takes no PDFs")
        meta["_meta_only"] = True
    prepare(a.key, a.inputs, meta, a.force)


if __name__ == "__main__":
    main()
