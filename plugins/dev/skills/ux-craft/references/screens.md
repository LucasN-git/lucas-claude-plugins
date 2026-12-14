# Standard screens of a consumer app

A new consumer app decides each screen below at kickoff, even when the answer is "not needed".

| Screen | Decide |
|---|---|
| Intro / splash | What shows while the installed app starts (`dev:mobile-shell` `references/pwa.md`) |
| Welcome | The first screen of a stranger: what the app is in one sentence, and the way in |
| Sign-in and sign-up | Methods, invitation flow (`dev:desktop-shell` `references/entrance.md`) |
| Onboarding | The first-run tour through the real app (`entrance.md`); which first action makes the app useful |
| Home | The question the user opens the app with, answered on the first view (`SKILL.md`, progressive disclosure) |
| Profile | What the user sees and edits about themselves; what others see of them |
| Settings | Notifications, language, appearance, privacy; grouped, with the rare ones one level down |
| Subscription or payment | Plans, current plan, cancel as easy to find as subscribe |

Every app also decides:

| Screen | Decide |
|---|---|
| Empty states | First run of each area (`dev:good-ux` `references/empty-states.md`) |
| Error and offline | What the app shows without network and after a failed load (`dev:good-ux` `references/error-states.md`) |
| Notification permission | When the app asks, after showing why it helps; never on first paint |
| Account deletion | Reachable from settings, says what is deleted, type-to-confirm (`dev:good-ux` `references/actions.md`) |

An internal data app takes its screen set from `dev:app-blueprint` and `dev:data-app-ui` instead.
