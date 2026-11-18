#!/usr/bin/env python3
"""Release gate for an explainer-video script: quote check without any model call.

    python3 check.py <key>

Reads explainers/<key>/video/script.json ({chapters:[{id,title,turns:[{speaker,text}]}]}, one
narrator, speaker "A") and checks every verbatim quote marked «…» with podcast/quotes.py against the
extracted source text (explainers/<key>/text.txt and text.alt.txt; extracted here with pdftotext from
explainers/<key>/source.pdf if missing, no model involved). Unbalanced « » marks and any speaker
other than "A" fail as well. A script without any quote (typical for a course video) passes the quote
check trivially, but still needs this gate, because the voice-over requires its check.json.

Passed: writes explainers/<key>/video/check.json with blocked:false, the word count and the estimated
minutes (same formula as the podcast check), plus the result of every quote. Failed: removes an older
check.json, lists the problems and exits with status 1. `voice.py video` refuses a script without a
check.json, or with one older than the script, so every edit of the script needs this gate again.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "podcast"))
import common as C  # noqa: E402
import podcast as P  # noqa: E402  (no side effects on import; reuses the podcast quote check)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) == 2 and sys.argv[1] in ("-h", "--help") else 2)
    key = C.check_key(sys.argv[1])
    folder = C.video_dir(key)
    script = folder / "script.json"
    if not script.exists():
        sys.exit(f"{C.rel(script)} is missing")
    chapters = P.load(script)["chapters"]
    src = P.load_source(key)

    results = P.check_script_quotes(chapters, src)
    problems = P.quote_problems(results, [c["id"] for c in chapters])
    problems += [{"chapter": c["id"], "turn": i, "status": "speaker",
                  "quote": t["text"][:80], "detail": f"speaker {t.get('speaker')!r}, expected 'A'"}
                 for c in chapters for i, t in enumerate(c["turns"]) if t.get("speaker") != "A"]
    counts: dict[str, int] = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    words = P.words(chapters)
    minutes = round(words / P.WORDS_PER_MINUTE, 1)
    print(f"{key}: {sum(len(c['turns']) for c in chapters)} turns, {words} words, about {minutes} min; "
          f"quotes {len(results)}: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none"))
    for r in results:
        if r["status"] == "layout":
            print(f"  layout (found across a column break) {r['chapter']}#{r['turn']} p. {r['page']}: "
                  f"{r['quote'][:70]}")
    check = folder / "check.json"
    if problems:
        check.unlink(missing_ok=True)
        for r in problems:
            print(f"  {r['status']} {r['chapter']}#{r['turn']}: {r['quote'][:90]} — {r['detail']}")
        sys.exit(f"BLOCKED: {len(problems)} problem(s); no check.json, no voice-over")
    P.dump(check, {"blocked": False, "words": words, "minutes_estimate": minutes,
                   "quote_check": results})
    print(f"ready for voicing: {C.rel(check)}")


if __name__ == "__main__":
    main()
