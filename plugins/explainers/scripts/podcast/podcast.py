#!/usr/bin/env python3
"""Paper -> podcast script pipeline (text stages; voice synthesis is a separate step, voice.py).

    python3 podcast.py <key> [--pdf FILE|FOLDER] [--minutes N] [--from STAGE] [--model opus]
                       [--context FILE]

<key> is a slug naming the source (e.g. lee2019sleep). The source is
<workspace>/explainers/<key>/source.pdf, prepared by source.py; --pdf prepares it on the fly
(same as `source.py <key> <pdf>`). Workspace = $EXPLAINERS_HOME or the current directory.

Stages, each writing to explainers/<key>/podcast/ (the text to explainers/<key>/). A stage runs when
its file is missing, when `--from` names it or an earlier stage, or when any earlier stage ran in
this invocation, so a downstream file never outlives the input it was built from.

  extract    text.txt, text.alt.txt   PDF text with "=== PDF PAGE n ===" markers (pdftotext; in
                                      explainers/<key>/, shared with the explainer video)
  dossier    dossier.json             neutral structured account of the paper, every point with
                                      quote and page; quote_status set by quotes.py (no model)
  script     script.draft.json        chapters orientation..assessment; sees NO listener context
  takeaways  takeaways.json           final chapter; the only writer that sees your context
                                      (context.md); without one it writes general takeaways
  refine     script.json, check.json  quote check + review, up to MAX_ROUNDS revisions while a
                                      `must` issue or a quote problem remains; then the final check
  (always)   script.md                readable rendering with status, quotes, open review points

Rules the code enforces:
- Separation of contexts. Your own context (--context, else explainers/<key>/context.md, else
  explainers/context.md) goes only into the takeaways calls. Chapters 1-6 are reviewed and revised
  in calls that never see the takeaways chapter, so nothing context-shaped can flow back into them.
  The listener profile (explainers/listener.md, else the plugin's listener.md) goes to the script
  writer; it sets depth, not selection.
- Verbatim quotes are marked «…» in the turn text. Every marked span is checked against the PDF by
  quotes.py; a span not in the paper blocks the script (check.json "blocked").
- Model calls go through Claude Code headless (`claude -p`) on your Claude subscription, never the
  paid API: API-billing variables (ANTHROPIC_API_KEY and friends) are removed from the child
  environment, CLAUDE.md files, auto-memory, user settings (hooks) and MCP servers are switched off,
  and the call runs in an empty temporary directory, so the prompt contains exactly what this
  script sends. Each call counts against your subscription's usage limits.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import common as C  # noqa: E402
import quotes as Q  # noqa: E402

PROMPTS = HERE / "prompts"

STAGES = ["extract", "dossier", "script", "takeaways", "refine"]
MAIN_CHAPTERS = ["orientation", "problem", "concepts", "method", "findings", "assessment"]
TAKE_CHAPTERS = ["takeaways"]
# Spoken English in a calm explanatory register runs at about 150 words per minute.
WORDS_PER_MINUTE = 150
# Revision rounds after the first review; the second runs only if a `must` issue or a quote
# problem survived the first.
MAX_ROUNDS = 2
CALL_TIMEOUT_S = 40 * 60
# Variables that would move billing away from the subscription or redirect the call.
BILLING_VARS = ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY"]
QUOTE_MARK = re.compile(r"«([^«»]*)»")

# ---------------------------------------------------------------- schemas

_item = {
    "type": "object",
    "required": ["point", "quote", "page"],
    "properties": {
        "point": {"type": "string"},
        "quote": {"type": "string"},
        "page": {"type": "integer"},
    },
}
DOSSIER_SCHEMA = {
    "type": "object",
    "required": [
        "bibliographic", "research_questions", "motivation", "concepts", "frameworks", "method",
        "findings", "contributions", "limitations", "future_research", "not_claimed", "key_quotes",
    ],
    "properties": {
        "bibliographic": {
            "type": "object",
            "required": ["authors", "year", "title", "venue", "paper_type"],
            "properties": {k: {"type": "string"} for k in
                           ["authors", "year", "title", "venue", "paper_type"]},
        },
        "research_questions": {"type": "array", "items": _item},
        "motivation": {"type": "array", "items": _item},
        "concepts": {"type": "array", "items": {
            "type": "object", "required": ["term", "definition", "origin", "quote", "page"],
            "properties": {"term": {"type": "string"}, "definition": {"type": "string"},
                           "origin": {"type": "string"},
                           "quote": {"type": "string"}, "page": {"type": "integer"}}}},
        "frameworks": {"type": "array", "items": {
            "type": "object",
            "required": ["name", "components", "explanation", "origin", "quote", "page"],
            "properties": {"name": {"type": "string"},
                           "components": {"type": "array", "items": {"type": "string"}},
                           "explanation": {"type": "string"}, "origin": {"type": "string"},
                           "quote": {"type": "string"}, "page": {"type": "integer"}}}},
        "method": {"type": "object", "required": ["summary", "details"], "properties": {
            "summary": {"type": "string"}, "details": {"type": "array", "items": _item}}},
        "findings": {"type": "array", "items": {
            "type": "object", "required": ["id", "claim", "support", "strength", "quote", "page"],
            "properties": {"id": {"type": "string"}, "claim": {"type": "string"},
                           "support": {"type": "string"}, "strength": {"type": "string"},
                           "quote": {"type": "string"}, "page": {"type": "integer"}}}},
        "contributions": {"type": "array", "items": _item},
        "limitations": {"type": "array", "items": {
            "type": "object", "required": ["point", "stated_by_authors", "quote", "page"],
            "properties": {"point": {"type": "string"}, "stated_by_authors": {"type": "boolean"},
                           "quote": {"type": "string"}, "page": {"type": "integer"}}}},
        "future_research": {"type": "array", "items": _item},
        "not_claimed": {"type": "array", "items": {"type": "string"}},
        "key_quotes": {"type": "array", "items": {
            "type": "object", "required": ["quote", "page", "why"],
            "properties": {"quote": {"type": "string"}, "page": {"type": "integer"},
                           "why": {"type": "string"}}}},
    },
}


def chapters_schema(ids: list[str]) -> dict:
    turn = {"type": "object", "required": ["speaker", "text"], "properties": {
        "speaker": {"type": "string", "enum": ["A", "B"]}, "text": {"type": "string"}}}
    return {
        "type": "object",
        "required": ["chapters"],
        "properties": {"chapters": {"type": "array", "minItems": len(ids), "maxItems": len(ids),
                                    "items": {
            "type": "object", "required": ["id", "title", "turns"],
            "properties": {"id": {"type": "string", "enum": ids}, "title": {"type": "string"},
                           "turns": {"type": "array", "minItems": 1, "items": turn}}}}},
    }


REVIEW_SCHEMA = {
    "type": "object",
    "required": ["issues", "overall"],
    "properties": {
        "overall": {"type": "string"},
        "issues": {"type": "array", "items": {
            "type": "object",
            "required": ["chapter", "turn", "type", "severity", "passage", "explanation", "fix"],
            "properties": {
                "chapter": {"type": "string"}, "turn": {"type": "integer"},
                "type": {"type": "string", "enum": [
                    "unsupported", "misrepresented", "hedge_lost", "terminology_drift",
                    "missing_key_point", "filler", "context_bias", "tts_problem"]},
                "severity": {"type": "string", "enum": ["must", "should"]},
                "passage": {"type": "string"}, "explanation": {"type": "string"},
                "fix": {"type": "string"}}}},
    },
}

# ---------------------------------------------------------------- helpers


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def write(p: Path, text: str) -> None:
    """Atomic write: an interrupted run never leaves a half-written file for the next run."""
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(p)


def dump(p: Path, data) -> None:
    write(p, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def load(p: Path):
    return json.loads(read(p))


def source_pdf(key: str) -> Path:
    pdf = C.item_dir(key) / "source.pdf"
    if not pdf.is_file():
        sys.exit(f"no source for '{key}' ({C.rel(pdf)} missing); run "
                 f"python3 \"${{CLAUDE_PLUGIN_ROOT}}/scripts/source.py\" {key} <paper.pdf>, or pass --pdf")
    return pdf


def load_source(key: str) -> Q.Source:
    """The two extractions of the key's source.pdf; extracted first if missing (no model involved)."""
    folder = C.item_dir(key)
    if not ((folder / "text.txt").exists() and (folder / "text.alt.txt").exists()):
        stage_extract(source_pdf(key), folder)
    return Q.Source(Q.load_pages(read(folder / "text.txt")), Q.load_pages(read(folder / "text.alt.txt")))


def context_file(key: str, override: Path | None) -> Path | None:
    """Your own context for the takeaways chapter: --context, else per key, else workspace-wide."""
    if override:
        if not override.is_file():
            sys.exit(f"--context {override} does not exist")
        return override
    for p in (C.item_dir(key) / "context.md", C.explainers_dir() / "context.md"):
        if p.is_file() and p.read_text(encoding="utf-8").strip():
            return p
    return None


def chapters_ok(data: dict, ids: list[str]) -> bool:
    ch = data.get("chapters", [])
    return [c.get("id") for c in ch] == ids and all(c.get("turns") for c in ch)


def claude(prompt_file: str, payload: str, schema: dict, model: str, label: str, out: Path,
           ids: list[str] | None = None) -> dict:
    """One headless `claude -p` call on the subscription; retried once on failure, timeout or a
    wrong chapter list. The child environment carries no API-billing variables (BILLING_VARS)."""
    system = read(PROMPTS / "system.md")
    prompt = read(PROMPTS / prompt_file) + "\n\n" + payload
    env = {k: v for k, v in os.environ.items() if k not in BILLING_VARS}
    env.update(CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    cmd = [
        "claude", "-p", "--model", model, "--setting-sources", "", "--tools", "",
        "--strict-mcp-config", "--no-session-persistence", "--output-format", "json",
        "--json-schema", json.dumps(schema), "--system-prompt", system,
    ]
    logs = out / "logs"
    logs.mkdir(exist_ok=True)
    for attempt in (1, 2):
        log(f"{label}: claude -p ({model}), attempt {attempt}, prompt {len(prompt):,} chars …")
        t0 = time.time()
        try:
            with tempfile.TemporaryDirectory() as cwd:
                r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd,
                                   env=env, timeout=CALL_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            log(f"{label}: timed out after {CALL_TIMEOUT_S}s")
            continue
        except FileNotFoundError:
            sys.exit(f"the claude CLI is not on PATH; {C.SETUP_HINT}")
        write(logs / f"{label}.{attempt}.stdout.json", r.stdout)
        if r.stderr:
            write(logs / f"{label}.{attempt}.stderr.txt", r.stderr)
        try:
            res = json.loads(r.stdout)
            data = res.get("structured_output")
            if res.get("is_error") or not isinstance(data, dict):
                raise ValueError(res.get("subtype") or "no structured_output")
            if ids and not chapters_ok(data, ids):
                raise ValueError(f"chapters are not exactly {ids} with turns")
            log(f"{label}: done in {time.time() - t0:.0f}s")
            return data
        except (ValueError, json.JSONDecodeError) as e:
            log(f"{label}: failed ({e}); see {C.rel(logs)}")
    sys.exit(f"{label}: model call failed twice")


def words(chapters: list[dict]) -> int:
    return sum(len(QUOTE_MARK.sub(r"\1", t["text"]).split()) for c in chapters for t in c["turns"])


def as_json(tag: str, data) -> str:
    return f"<{tag}>\n{json.dumps(data, ensure_ascii=False, indent=1)}\n</{tag}>"

# ---------------------------------------------------------------- quote checks


def check_dossier_quotes(dossier: dict, src: Q.Source) -> dict:
    stats: dict[str, int] = {}

    def walk(node):
        if isinstance(node, dict):
            q = node.get("quote")
            if isinstance(q, str) and q.strip():
                m = Q.find(q, src)
                node["quote_status"] = m.status
                if m.page is not None:
                    node["page"] = m.page  # the checker's page wins over the model's
                stats[m.status] = stats.get(m.status, 0) + 1
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(dossier)
    dossier["_quote_stats"] = stats
    return dossier


def check_script_quotes(chapters: list[dict], src: Q.Source) -> list[dict]:
    """Every «…» span must stand in the paper; unbalanced marks are a problem of their own."""
    results = []
    for c in chapters:
        for i, t in enumerate(c["turns"]):
            text = t["text"]
            if text.count("«") != text.count("»") or QUOTE_MARK.sub("", text).count("«"):
                results.append({"chapter": c["id"], "turn": i, "quote": text[:120],
                                "status": "unbalanced_marks", "page": None,
                                "detail": "« and » do not pair up"})
            for span in QUOTE_MARK.findall(text):
                m = Q.find(span, src)
                results.append({"chapter": c["id"], "turn": i, "quote": span,
                                "status": m.status, "page": m.page, "detail": m.detail})
    return results


def quote_problems(results: list[dict], chapter_ids: list[str]) -> list[dict]:
    return [r for r in results if r["status"] not in ("exact", "layout")
            and r["chapter"] in chapter_ids]

# ---------------------------------------------------------------- stages


def stage_extract(pdf: Path, folder: Path) -> None:
    """Text extraction lives in source.py (shared with the explainer video)."""
    import source as S  # noqa: E402  (scripts/source.py, on sys.path)
    S.extract(pdf, folder)


def target_minutes(pages: int, override: int | None) -> int:
    if override:
        return override
    # Short papers get a short episode; long reviews are capped so an episode stays listenable.
    return 15 if pages <= 12 else 22 if pages <= 25 else 28


def run(key: str, minutes: int | None, start: str | None, model: str, context: Path | None) -> None:
    item = C.item_dir(key)
    pdf = source_pdf(key)
    out = C.podcast_dir(key)
    out.mkdir(parents=True, exist_ok=True)
    from_idx = STAGES.index(start) if start is not None else len(STAGES)
    ran = False  # once a stage ran, every later stage runs too

    def due(stage: str, *files: Path) -> bool:
        nonlocal ran
        if ran or STAGES.index(stage) >= from_idx or not all(f.exists() for f in files):
            ran = True
        return ran

    if due("extract", item / "text.txt", item / "text.alt.txt"):
        stage_extract(pdf, item)
    text = read(item / "text.txt")
    src = Q.Source(Q.load_pages(text), Q.load_pages(read(item / "text.alt.txt")))
    mins = target_minutes(len(src.primary), minutes)
    main_words = round(mins * WORDS_PER_MINUTE * 0.9)
    take_words = round(mins * WORDS_PER_MINUTE * 0.1)
    paper_block = f"<paper_text>\n{text}\n</paper_text>"

    if due("dossier", out / "dossier.json"):
        d = claude("dossier.md", paper_block, DOSSIER_SCHEMA, model, "dossier", out)
        d = check_dossier_quotes(d, src)
        dump(out / "dossier.json", d)
        log(f"dossier: quotes {d['_quote_stats']}")
    dossier = load(out / "dossier.json")
    dossier_block = as_json("dossier", dossier)

    listener = C.config_file("listener.md")
    script_payload = "\n\n".join([
        f"<listener_profile>\n{read(listener)}\n</listener_profile>",
        f"<target_length_words>{main_words}</target_length_words>",
        dossier_block, paper_block])

    if due("script", out / "script.draft.json"):
        s = claude("script.md", script_payload, chapters_schema(MAIN_CHAPTERS), model, "script",
                   out, MAIN_CHAPTERS)
        dump(out / "script.draft.json", s)
        log(f"script: {words(s['chapters'])} words")
    main = load(out / "script.draft.json")["chapters"]

    ctx = context_file(key, context)

    def takeaways(label: str, previous: list[dict] | None = None, issues=None) -> list[dict]:
        titles = "\n".join(f"- {c['id']}: {c['title']}" for c in main)
        parts = [f"<target_length_words>{take_words}</target_length_words>",
                 dossier_block, f"<episode_chapters>\n{titles}\n</episode_chapters>"]
        if ctx:
            parts.insert(0, f"<listener_context>\n{read(ctx)}\n</listener_context>")
        if previous is not None:
            parts.append(as_json("fix_these_issues_in_your_previous_draft",
                                 {"previous": previous, "issues": issues}))
        prompt = "takeaways.md" if ctx else "takeaways-general.md"
        return claude(prompt, "\n\n".join(parts), chapters_schema(TAKE_CHAPTERS), model,
                      label, out, TAKE_CHAPTERS)["chapters"]

    if due("takeaways", out / "takeaways.json"):
        log(f"takeaways: context {C.rel(ctx) if ctx else 'none (general takeaways)'}")
        dump(out / "takeaways.json", {"chapters": takeaways("takeaways")})
    take = load(out / "takeaways.json")["chapters"]

    def review(chapters: list[dict], label: str) -> dict:
        # Chapters 1-6 and the takeaways are reviewed in separate calls, so a reviewer of the
        # neutral chapters never reads context-shaped text.
        payload = "\n\n".join([as_json("script", {"chapters": chapters}), dossier_block,
                               paper_block])
        return claude("review.md", payload, REVIEW_SCHEMA, model, label, out)

    if due("refine", out / "script.json", out / "check.json"):
        (out / "check.json").unlink(missing_ok=True)
        rounds = []
        for rnd in range(1, MAX_ROUNDS + 2):
            qres = check_script_quotes(main + take, src)
            rv_main = review(main, f"review{rnd}-main")
            rv_take = review(take, f"review{rnd}-takeaways")
            issues = rv_main["issues"] + rv_take["issues"]
            rounds.append({"round": rnd, "quote_check": qres, "issues": issues,
                           "overall": [rv_main["overall"], rv_take["overall"]]})
            log(f"review {rnd}: {len(issues)} issues "
                f"({sum(i['severity'] == 'must' for i in issues)} must), "
                f"{len(quote_problems(qres, MAIN_CHAPTERS + TAKE_CHAPTERS))} quote problems")
            if rnd > MAX_ROUNDS:
                break
            revised = False
            for part, ids, rv in (("main", MAIN_CHAPTERS, rv_main), ("take", TAKE_CHAPTERS, rv_take)):
                qp = quote_problems(qres, ids)
                must = any(i["severity"] == "must" for i in rv["issues"])
                # Round 1 acts on every finding; later rounds only on what still blocks.
                if not (qp or must or (rnd == 1 and rv["issues"])):
                    continue
                revised = True
                if part == "main":
                    payload = "\n\n".join([
                        read(PROMPTS / "script.md"), script_payload,
                        as_json("script", {"chapters": main}),
                        as_json("review_issues", rv["issues"]),
                        as_json("quote_check_failures", qp)])
                    main = claude("revise.md", payload, chapters_schema(MAIN_CHAPTERS), model,
                                  f"revise{rnd}-main", out, MAIN_CHAPTERS)["chapters"]
                else:
                    take = takeaways(f"revise{rnd}-takeaways", take, rv["issues"] + qp)
            if not revised:
                break
        final = rounds[-1]
        blocked = bool(quote_problems(final["quote_check"], MAIN_CHAPTERS + TAKE_CHAPTERS)) or any(
            i["severity"] == "must" for i in final["issues"])
        dump(out / "script.json", {"chapters": main + take})
        dump(out / "check.json", {"rounds": rounds, "blocked": blocked,
                                  "words": words(main + take),
                                  "minutes_estimate": round(words(main + take) / WORDS_PER_MINUTE, 1)})
    render(key, dossier, load(out / "script.json")["chapters"], load(out / "check.json"), out)

# ---------------------------------------------------------------- rendering


def render(key: str, dossier: dict, chapters: list[dict], check: dict, out: Path) -> None:
    b = dossier["bibliographic"]
    final = check["rounds"][-1]
    qc = final["quote_check"]
    counts: dict[str, int] = {}
    for r in qc:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    issues = final["issues"]
    status = {(r["chapter"], r["turn"], r["quote"]): r for r in qc}
    lines = [
        f"# Podcast script: {b['authors']} ({b['year']})",
        "",
        f"*{b['title']}* — {b['venue']} · {b['paper_type']}",
        "",
        f"- Key: `{key}`",
        f"- Length: {check['words']} words, about {check['minutes_estimate']} minutes",
        f"- Quotes: {len(qc)} total · " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())),
        f"- Review rounds: {len(check['rounds'])} · open review points: "
        f"{sum(i['severity'] == 'must' for i in issues)} must, "
        f"{sum(i['severity'] == 'should' for i in issues)} should",
        f"- Status: **{'BLOCKED — resolve before voicing' if check['blocked'] else 'ready for voicing'}**",
        "",
        "Verbatim quotes appear as »…« with their PDF page; `layout` = found across a column break of "
        "the text extraction, `missing` = not in the paper.",
        "",
    ]
    names = {"A": "A (presents)", "B": "B (examines)"}
    for c in chapters:
        lines += [f"## {c['title']}  `{c['id']}`", ""]
        for i, t in enumerate(c["turns"]):
            def mark(m: re.Match, cid=c["id"], ti=i) -> str:
                r = status.get((cid, ti, m.group(1)), {})
                tag = "" if r.get("status") == "exact" else f", {r.get('status', '?')}"
                return f"»{m.group(1)}« [p. {r.get('page')}{tag}]"
            lines += [f"**{names[t['speaker']]}:** {QUOTE_MARK.sub(mark, t['text'])}", ""]
    if issues:
        lines += ["## Open points from the final review", ""]
        for i in issues:
            lines.append(f"- **{i['severity']}** · {i['type']} · `{i['chapter']}` #{i['turn']}: "
                         f"{i['explanation']} — suggestion: {i['fix']}")
        lines.append("")
    bad = quote_problems(qc, MAIN_CHAPTERS + TAKE_CHAPTERS)
    if bad:
        lines += ["## Quotes not found in the paper", ""]
        lines += [f"- `{r['chapter']}` #{r['turn']} ({r['status']}): {r['quote']} — {r['detail']}"
                  for r in bad]
        lines.append("")
    lines += ["## Reviewers' overall verdict", ""] + [o for o in final["overall"] if o] + [""]
    write(out / "script.md", "\n".join(lines))
    log(f"rendered {C.rel(out / 'script.md')} — {'BLOCKED' if check['blocked'] else 'ready'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("key", help="slug naming the source, e.g. lee2019sleep")
    ap.add_argument("--pdf", nargs="+", metavar="PDF", help="prepare explainers/<key>/source.pdf from this PDF "
                    "(or folder / several PDFs) first, like source.py")
    ap.add_argument("--minutes", type=int, help="target episode length (default: by page count)")
    ap.add_argument("--from", dest="start", choices=STAGES,
                    help="re-run this stage and all after it, even if their files exist")
    ap.add_argument("--model", default="opus", help="opus (default) or sonnet")
    ap.add_argument("--context", type=Path, help="your own context for the takeaways chapter "
                    "(default: explainers/<key>/context.md, else explainers/context.md)")
    a = ap.parse_args()
    if a.model not in ("opus", "sonnet"):
        sys.exit("model must be opus or sonnet")
    C.check_key(a.key)
    if a.pdf:
        import source as S  # noqa: E402
        S.prepare(a.key, a.pdf, {})
    run(a.key, a.minutes, a.start, a.model, a.context)


if __name__ == "__main__":
    main()
