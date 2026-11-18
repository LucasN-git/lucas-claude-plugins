# Changelog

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
