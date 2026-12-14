# Interruptions, one by one

Each entry: what a web app sees, what the user must find afterwards, how to spot it in code, how to test it by hand. "Check:" marks platform behaviour not settled by documentation; test it on a device before relying on it. Rule numbers refer to SKILL.md.

Hand testing needs a real phone. iOS: Safari and the installed app, inspected from a Mac with Safari's Web Inspector. Android: Chrome with remote debugging; `chrome://discards` discards a tab on demand.

Contents: base checklist · 1 call · 2 battery · 3 app switch mid-upload · 4 code from another app · 5 screen lock · 6 Face ID · 7 Low Power Mode · 8 alarm · 9 Control Center · 10 banner · 11 headphones · 12 killed in background · 13 back after days

## Base checklist

Capable agents meet these unprompted; tick them, do not expand them.

- [ ] Draft (fields and files) in IndexedDB, restored on load
- [ ] Failed or offline send lands in an outbox; it retries on `online` and on visible
- [ ] Send control locked while a request is in flight
- [ ] Durations measured from the clock, not from counted timer ticks
- [ ] Wake lock requested while recording or playing, failure caught, re-requested on visible
- [ ] Mic tracks stopped after recording; permission denial explained with the way to the settings
- [ ] Inputs at 16 px (`dev:mobile-shell` `references/pwa.md`)

## 1. Call during checkout or payment

- **Sees**: hidden when the call takes the screen. Check: whether a call banner leaves the page visible, and whether a request in flight fails or stalls.
- **Must find**: the order once, with a status read from the server, not guessed; the cart intact if nothing was sent.
- **In code**: idempotency key created at the tap and stored before `fetch` (rule 3); on visible, an outstanding submission is resolved by asking the server with that key.
- **By hand**: call the phone while the request runs (throttle the network so it lasts), take the call, return.

## 2. Battery dies mid-save

- **Sees**: nothing.
- **Must find**: on next start, the draft or outbox entry, and the item sent once.
- **In code**: outbox write before the request (rule 1); queue flush at start; same key on resend (rule 3).
- **By hand**: force-quit the app during the request (stands in for a dead battery), reopen.

## 3. App switch mid-upload

- **Sees**: hidden. `keepalive` cannot carry a body over 64 KiB, Safari has no Background Sync. Check: how long iOS lets the request run before suspending the page.
- **Must find**: the upload finished, or queued with an honest line about when it goes out (rule 4).
- **In code**: on visible, retry what is outstanding with its key; status copy free of "automatically in the background".
- **By hand**: start a large upload on a slow network, switch apps for 30 s, return; repeat with a 5 min absence.

## 4. Switch to Messages or Mail to copy a code

- **Sees**: hidden, possibly a discard, then a reload.
- **Must find**: the code step, not step one; the email or number still there; no new code sent by the reload, which would invalidate the one being copied.
- **In code**: the step in the URL or storage, not only in memory; the code request is fired by a tap, never on load; the field has `autocomplete="one-time-code"` so Safari offers the code from SMS without a switch; pasted codes with spaces accepted.
- **By hand**: request a code, switch to the inbox, wait, discard the tab on Android, return.

## 5. Screen locks during video or recording

- **Sees**: hidden. Wake lock (Safari 16.4+, in installed apps on iOS only from 18.4) is released on hidden and may be refused in power-saving.
- **Must find**: the recording up to the lock, kept; playback paused where it was.
- **In code**: chunks persisted while recording (rule 1); hidden handler writes and pauses (rule 2); wake lock re-requested on visible.
- **By hand**: record two minutes, press the side button, unlock, check the take and the shown duration.

## 6. Face ID fails

- **Sees**: a WebAuthn `navigator.credentials.get` rejection; a user cancel is `NotAllowedError`. Check: what a failed scan with passcode fallback returns on the device.
- **Must find**: the form as left, and a visible other way to sign in or confirm.
- **In code**: the rejection caught by name, no generic error, no reset of the form; the alternative path on screen, not behind a retry loop.
- **By hand**: cover the camera or cancel the prompt.

## 7. Low Power Mode turns on

- **Sees**: nothing directly; no Battery Status API on Safari. A wake lock request may be refused, timers run less often.
- **Must find**: the flow works, only slower; a wake lock refusal leads to a short line ("Screen may lock, recording stops then"), not a crash.
- **In code**: `wakeLock.request` in try/catch with a user-facing fallback; nothing depends on a timer firing on time.
- **By hand**: switch Low Power Mode on, repeat 5.

## 8. Alarm or timer goes off while recording

- **Sees**: Check: whether the capture track fires `mute` or `ended` on the device. WebKit mutes capture when the page is hidden; an alarm or call that takes the audio session likely does the same.
- **Must find**: the take up to the alarm, a visible interrupted state, a way to continue (rule 5).
- **In code**: `mute`, `unmute` and `ended` handlers on the track that pause the recorder and the clock.
- **By hand**: set a one-minute timer, start recording, let it ring.

## 9. Control Center pulled down

- **Sees**: Check: whether `visibilitychange` fires; treat it as a short interruption either way.
- **Must find**: nothing changed.
- **In code**: hidden handling idempotent, so a short hidden/visible pair neither stops a running flow destructively nor duplicates a send.
- **By hand**: open and close Control Center during a recording and during an upload.

## 10. A notification banner covers a button

- **Sees**: nothing; a tap on the banner turns into hidden.
- **Must find**: no action fired under the banner; after the banner, the screen as before.
- **In code**: the primary action not alone in the top strip where banners land; destructive actions confirm.
- **By hand**: send yourself a message while the finger approaches a top-placed button.

## 11. Headphones in or out mid-video or recording

- **Sees**: `devicechange` on `navigator.mediaDevices`. Check: whether Safari pauses playback on unplugging and whether a running capture switches microphone or mutes.
- **Must find**: playback paused, not suddenly loud through the speaker; a recording continuing or visibly interrupted (rule 5).
- **In code**: a `devicechange` listener where audio plays or records; the capture track's `mute`/`ended` handled.
- **By hand**: plug and unplug wired or Bluetooth headphones during playback and during a recording.

## 12. The system kills the app in the background

- **Sees**: nothing; the next visit is a cold load. Chrome sets `document.wasDiscarded`; Safari has no equivalent.
- **Must find**: everything that was on screen and unsent, restored and announced with its age (rule 6).
- **In code**: start-up reads draft, recording chunks and outbox from IndexedDB before rendering the empty state; `navigator.storage.persist()` requested when unsent work lives locally (granted on Safari 17+ by heuristics such as an installed app).
- **By hand**: Android `chrome://discards`; iOS open several heavy apps, return. Both: force-quit and reopen.

## 13. Back after three days on the same screen

- **Sees**: `pageshow` with `persisted` (old page from the back-forward cache) or a fresh load. Session possibly expired. In a Safari tab, script-writable storage is deleted after seven days of Safari use without interaction with the site; an installed app keeps its own day counter.
- **Must find**: a restored draft announced with its age; current data, not three-day-old numbers; on an expired session a sign-in that comes back here with the work intact (rule 6).
- **In code**: refetch on `pageshow` persisted and on visible after a long hidden spell; 401/403 branch separate from the generic error, in the send path and in the queue.
- **By hand**: expire the session cookie or token in the inspector with the page open, then act; reopen a draft saved the day before.
