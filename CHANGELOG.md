# Changelog

## starter 0.4.1, dev 0.19.0, explainers 0.1.0 — 2026-12-14

- dev: `ux-craft`, new. What a screen shows at first glance and what waits one level down, filter and settings panels as rows, the working surface first, a control that says what it opens, a layout that holds still on a click; references on tables, interactions, standard screens, AI features, a glossary and where to find inspiration. Progressive disclosure moved here from `good-ux`.
- dev: `mobile-edge-cases`, new. Phone flows that survive a call, an app switch, a screen lock, a killed tab or days away: work on disk first, one idempotency key per submission, honest copy, restore on return.
- dev: `wrap-up`, new. A fixed closing sequence of built-in checks (`simplify`, `code-review`, `security-review`, `run` with a close browser check) before a change is reported as done, with evidence and what cannot be undone in the report.
- dev: `find-the-bug`, new. For a bug that resists: red first, a minimal case, refutable hypotheses, one variable per probe, a test at a real seam, clean-up.
- dev: `setup`, new. Writes a working profile once per machine into `~/.claude/CLAUDE.md`: role per level, a token-budget plan, style and approvals, with a preview page for overlaps and a backup.
- dev: every rule has one home across the skills; deleting, undo and the list row are owned by one skill each, the others point there. Typed-name confirmation only when a delete takes invisible rows along or affects other people.
- dev: filter panels as rows, the working surface first, layout that holds still, a trigger that shows its target, a visual check in the browser.
- dev: `chart-design` adds Sankey and what to show with fewer than two points.
- dev: completion reports carry evidence and what cannot be undone; acceptance criteria per step; builds in vertical slices.
- starter: `quick-review` also reviews against the request the change answers and reads untracked files.
- starter: `remove-ai-tells` and `writing-skills` refined.

## 2026-11-18 — explainers 0.1.0

- explainers: new plugin. `explainers-setup` (requirements check, Remotion workspace, Python venv with local Whisper, ElevenLabs key stored outside the chat), `podcast` (two-voice episode close to the paper's wording, quotes checked against the PDF, chapters, takeaways related to your own project), `explainer-video` (animated explainer in a 3Blue1Brown-like style built with Remotion, for a paper or a lecture topic from several slide PDFs, with adversarial fact check, local sound and picture gates and an upload package).
- explainers: every paid ElevenLabs run shows the character count and remaining quota first and runs only after explicit confirmation of that number.
- Marketplace 0.2.0 lists the third plugin.

## 2026-10-14 — starter 0.3.0

- starter: `playwright-cli`, the official skill shipped in the `@playwright/cli` package (Microsoft, Apache-2.0), vendored with its references and a sync script; `setup-claude` lists the CLI for the web presets.

## 2026-10-14 — starter 0.2.0, dev 0.10.0

First public release.

- starter: `setup-claude`, `quick-review`, `review` (diff-sized multi-agent review with four agents), `html-output`, `writing-skills` (with `size-budget.sh` and references on subagents, CLAUDE.md and testing), `remove-ai-tells`.
- dev: `app-blueprint`, `data-app-ui`, `desktop-shell` (framed canvas, three widths, data-and-speed chapter, surfaces), `mobile-shell` (full-width tab bar, level-before-area swipe, sheets that follow the finger), `good-ux`, `chart-design`, `data-storytelling`.
