# Getting a bug red

Pick the first row that reaches the symptom. A command higher up is faster and runs again
unchanged after the fix; go lower only when the higher one cannot show the reported symptom.
The commands are the project's own: its test runner, its dev server, its seed accounts.

| Kind of bug | Red command | Note |
|---|---|---|
| Wrong result of a calculation, a parser, a formatter | A new case in the unit test next to the module, run on that one file | Most projects already have a test file beside the module; add to it |
| Wrong data after saving, reading or a rights check | A case in the integration test next to the service, against the local database with the project's migrations applied | Never the shared or the live database |
| A command-line tool prints or does the wrong thing | The tool with the reported arguments against local data, output piped through `grep` for the wrong value | The same line runs again after the fix |
| An API route or endpoint answers wrong | The local dev server, then `curl -s -i` against the route | A signed-in route needs the session of a test account; keep the cookie or token in a shell variable, never in the chat |
| A server-side action without its own address (form action, RPC handler) | Test the function it calls; if the fault sits in the action itself, walk it with browser automation | Such an action has no address to call by hand |
| Something looks or moves wrong on a screen | Browser automation against the local app, signed in as the role that sees the bug, looking as in `dev:wrap-up` `references/browser-check.md` | Red is a value read from the page (a box, `scrollWidth`, a text) or a snapshot line, not the impression of a screenshot |
| Old content after saving until a reload | Browser automation: save, then read the list without a reload and check the network requests | Tells "the server sends the old value" apart from "the client keeps the old value" |
| One person sees it, another does not | The same step as two test accounts with the roles of the two people | Ask through the question tool which role the other person has |
| A date or time is a day off, or wrong near midnight | A test that pins the clock and runs once more with another `TZ=` in front of the command | The fix belongs where the app keeps its time zone rules; a fix elsewhere is usually the fix that did not hold |
| A mail or push is wrong or missing | Trigger it in the local app and read it in a local mail catcher or the push provider's test mode | Never send to a real inbox or device |
| It happens only sometimes | The red command in a loop, counting failures: `for i in $(seq 20); do <command> >/dev/null 2>&1 \|\| echo red; done \| wc -l` | Raise the rate (more runs, a pinned clock, fixed seed data) until a probe can tell a change apart |
| It happens only on the live app | Ask for the exact steps, the role and the time, then rebuild the case locally with invented data | Never production access, never the live database, never real data in a fixture |
