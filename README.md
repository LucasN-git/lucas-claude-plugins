# lucas-claude-plugins

A Claude Code marketplace with three plugins. `starter` carries a way of working: how a machine
is set up, which model reviews what, when a change counts as done, how instructions for the
agent are written. `dev` carries the standards for the apps built with it: shells for data
apps and consumer apps, interface states, charts. `explainers` turns papers and lecture slides
into study media: a two-voice podcast episode and an animated explainer video.

## Install

```bash
claude plugin marketplace add LucasN-git/lucas-claude-plugins
claude plugin install starter@lucas-claude-plugins
claude plugin install dev@lucas-claude-plugins   # only if you build app UIs
claude plugin install explainers@lucas-claude-plugins   # only if you want podcasts and explainer videos
```

Then, inside Claude Code, run `/starter:setup-claude` once. It interviews you (language, stack,
production branch), installs the missing CLIs and MCP servers, writes the framework blocks into
`~/.claude/CLAUDE.md` and adds a permissions allowlist plus a git guard hook.

For `explainers`, run `/explainers:explainers-setup` once inside the folder you want as your
workspace. It checks the requirements, installs the Remotion project and a Python venv with local
Whisper, and walks you through storing your ElevenLabs API key.

## Plugins

| Plugin | Skills |
|---|---|
| `starter` | `setup-claude`, `quick-review`, `review` (with four reviewer and fixer agents), `html-output`, `playwright-cli` (the official Microsoft skill, vendored), `writing-skills`, `remove-ai-tells` |
| `dev` | `app-blueprint`, `data-app-ui`, `desktop-shell`, `mobile-shell`, `ux-craft`, `good-ux`, `mobile-edge-cases`, `chart-design`, `data-storytelling`, `wrap-up`, `find-the-bug`, `setup` |
| `explainers` | `explainers-setup`, `podcast`, `explainer-video` |

`dev` relies on `starter:remove-ai-tells`; install both from this marketplace. If you already
have a `starter` plugin from another marketplace, keep one of the two, not both, or the same
trigger fires two skills.

### explainers

`explainers` writes a two-voice podcast episode that stays close to a paper's wording (every
verbatim quote is checked against the PDF) and builds an animated explainer video in a
3Blue1Brown-like style with Remotion, for a paper or a lecture topic made of several slide PDFs.
It needs an ElevenLabs API key for the voices (a paid plan is recommended: one video is about
12,000 to 13,000 characters, more than the free monthly quota) and a Claude subscription (Pro or
Max) for the writing and building; it never uses the paid Anthropic API. Every paid voice run first
shows the character count and your remaining ElevenLabs quota and runs only after you approve that
exact number. It also needs ffmpeg, poppler, Python 3.10+ and Node.js 20+; the setup skill checks
all of it. To watch, track and share the results with chapters on every device, upload them to a
self-hosted [LucasN-git/larvis-oss](https://github.com/LucasN-git/larvis-oss) and its Podcasts tab;
without it, the MP3 and MP4 play in any player.

Each plugin has its own `README.md` with the skills explained.

## Updating

```bash
claude plugin marketplace update lucas-claude-plugins
claude plugin update starter@lucas-claude-plugins
claude plugin update dev@lucas-claude-plugins
claude plugin update explainers@lucas-claude-plugins
```

Changes are listed in `CHANGELOG.md`.

## License

MIT, see `LICENSE`.
