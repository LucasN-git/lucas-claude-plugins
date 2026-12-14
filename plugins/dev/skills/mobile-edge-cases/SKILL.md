---
name: mobile-edge-cases
description: Use when building or auditing a phone flow that a call, app switch, screen lock or a few days away can cut off - upload, recording, payment, long form, sign-in with a code
---

# Mobile edge cases

A web app on a phone is interrupted all the time: a call during checkout, a switch to Messages for a code, the screen locking mid-recording, the system killing the tab in the background, the user returning three days later. A native app gets lifecycle callbacks for each; a web app sees far less, and on iOS almost nothing runs once it is hidden. This skill covers what the flow must survive. The chrome around it belongs to `dev:mobile-shell` (safe areas, prompts, service worker in `references/pwa.md`), how an error or success reads on screen to `dev:good-ux`.

**Build mode**: the model and the six rules below while writing the flow. **Audit mode**: walk `references/interruptions.md` for the flow, one entry per interruption, and report per entry what the user would find afterwards. Read that file in both modes once the flow uploads, records, pays or signs in.

## What the web sees

| Moment | What a page gets |
|---|---|
| Leaves the screen (app switch, lock, call screen, home) | `visibilitychange` to hidden. The last event that reliably arrives; `pagehide`, `unload`, `beforeunload` often do not on phones |
| While hidden | WebKit mutes microphone capture; iOS suspends the page soon after (how soon is a device check). Chrome may freeze the page, later discard it |
| Killed in the background, battery dead | Nothing. The next start is a cold load; only what was already in IndexedDB survives |
| Comes back | `visibilitychange` to visible; `pageshow` with `persisted` when the old page came back from the back-forward cache; a full load after a kill |
| Days later | Same events, but the session may be expired and every shown number stale |

No Background Sync on Safari, no Battery Status API on Safari, `fetch` with `keepalive` capped at 64 KiB of body: nothing hands an upload over to run without the page. Low Power Mode and a notification banner send no signal a page can read.

## The rules

1. **The user's work is on disk before it is sent and while it grows.** A recording writes its chunks to IndexedDB as they arrive (every few seconds), not only once it stops; a submission goes into the outbox with its payload before the first request, not after the request failed. A crash, a kill or a dead battery then costs seconds, not the take. Holding chunks in a JS array and calling that "not lost" is the failure this rule exists for.
2. **Hidden means write now.** On `visibilitychange` to hidden, cancel any debounce and write the draft at once; stop or pause what records. Anything that needs a chain of async steps after hidden (recorder `stop` → `onstop` → `arrayBuffer` → IndexedDB) may never finish on iOS, so it must not be the only copy.
3. **One submission, one key, until the server confirms.** The client id or idempotency key is created at the first tap and stored with the outbox entry; every retry, the queue and a restore after a kill send the same key. A new key per attempt turns "the page died mid-upload, I tapped again" into a double payment or a double claim.
4. **Copy states only what has happened and what the platform will do.** "Saved" appears after the local write resolved, "sent" after the server answered; after an interruption too, the message waits until the last chunk is written and until then says what is safe ("up to a few seconds ago"). A queued item on iOS goes out only while the app is open, so the copy says "sends when you open the app with a connection", never "sends automatically in the background", unless the page registers Background Sync where it exists and words the fallback for the rest.
5. **A system mute is an interruption, not silence.** When the capture track fires `mute` during a recording (call, alarm, Siri, page hidden), the flow pauses the recorder and the elapsed time, shows that it was interrupted, and offers to continue on `unmute`. Recording through the mute leaves a silent gap and a running clock that lies about the length. The interruption does not change the interface to the server: one recording stays one file, by pausing and resuming the same recorder where the platform allows it, otherwise by joining the pieces on the device before sending. The simplest solution that loses nothing wins.
6. **Coming back restores the work and says what happened.** On start, a restored draft, recording or queued item is announced with its age ("Unsent receipt from Tuesday restored"), not silently refilled. A 401 or 403, on a fresh request or in the queue, keeps the work, shows a sign-in action that returns to this screen, and labels the queued item "needs sign-in" instead of "waiting for connection". After a long hidden spell (`pageshow` persisted, or visible after minutes) the screen refetches what it shows before the user acts on it.

What capable agents do unprompted (draft in IndexedDB, retry on `online`, wake lock) is only a checklist in `references/interruptions.md`.

## Not possible from the web

Say so in the flow and in the audit rather than faking it: on iOS the page cannot keep recording while hidden, cannot finish an upload after it was killed, and cannot see the signals listed above. What it can do is lose nothing that was already written and pick up cleanly on return.

## Report (audit)

Per interruption that applies to the flow: what the user finds afterwards today, and the fix, numbered by the rule it breaks. Interruptions the flow cannot meet are listed under "Not possible from the web" with what the page does instead. Platform behaviour marked as a check in `references/interruptions.md` is tested on a device, not asserted.
