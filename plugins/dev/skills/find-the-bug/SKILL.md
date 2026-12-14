---
name: find-the-bug
description: Use when a bug resists - a short look did not find the cause, or a fix did not hold ("still broken", "broken again", "now wrong for someone else")
---

# Find the bug

Most bugs show their cause after a short look and get fixed on the spot. This skill starts
only when that look failed, or when a fix did not hold: the bug came back, or moved to someone
else. It finds the cause and locks it with a test.

The person who reported the bug is the human in the loop. Ask them through the question tool,
at most three questions at a time, each saying what the answer changes. Never start a script
that waits for typed input: the Bash tool has no keyboard and the run hangs. When only a person
can click, say what to click and collect the result through the question tool.

## Steps

1. **Red first.** Before any theory about the cause, run one command that shows the bug
   failing, and show the command and its output. Reading code before that only decides where
   to aim the command. Read `references/getting-it-red.md` when no command for this kind of bug
   comes to mind within a minute. Done when the output shows the reported symptom, not a
   nearby failure, and a second run shows it again. No red after real attempts: say so, list
   what was tried, ask for the exact steps, the account or role, the time or a screenshot. No
   hypotheses until it is red.
2. **Make it small.** Remove inputs, steps and data one at a time, re-running after each. Done
   when removing any remaining part turns it green.
3. **Hypotheses.** Three to five, ranked, each with the prediction that would prove it wrong:
   "If X is the cause, the bug disappears as soon as Y." Phrase them for the person: in what
   they see on screen if they do not read code, in modules and data flow if they do. Ask
   whether they know something that rules one out. Done when every hypothesis has its
   prediction and the question was asked.
4. **Probe one variable at a time.** Each probe tests one prediction. Every debug line carries
   one tag for this run, such as `[BUG-7f3a]`. Done when one hypothesis held its prediction and
   each other one is refuted or named as untested.
5. **Lock it.** A previous fix that did not hold comes out first; it is often what moved the
   bug. Then turn the small red case into a test at a seam where the bug really happens, watch
   it fail, fix, watch it pass, re-run the command from step 1. Where no seam reaches the real
   pattern (pure layout, a chain only the browser runs), the result is the finding "no seam
   for a test" with one sentence why; the step 1 command, red before and green after, is the
   evidence. Never a shallow test that passes either way. Done when the step 1 command is
   green and the test, or the named missing seam, is in place.
6. **Clean up.** Done when `git grep -n "BUG-7f3a"` prints nothing, throwaway scripts are
   deleted and `git status --short` lists only the fix and the test. Show the empty grep.
7. **Hand in** through `dev:wrap-up`. Done when the report names the confirmed cause, one line
   per refuted hypothesis, and the step 1 command with its output before and after as the
   evidence.

## Redact

Before any output reaches the person, the chat or a commit: keys, tokens, cookies and
`Authorization` headers become `<removed>`, and so do names, mails and phone numbers of real
people. Commands read secrets from the environment instead of quoting them. A bug report can
carry live data; a test or fixture gets invented values in its place, never the real ones.

| Thought | Reality |
|---|---|
| "I can already see the cause in the code" | Then the red command takes a minute and proves it. A fix without it is a guess, and a guessed fix is how the bug moved to someone else |
| "One explanation is obvious" | The first plausible idea anchors. Write the others, then rank |
| "I remove the debug lines later" | Untagged lines survive into the commit. Tag now, grep at the end |
| "They can run this script and type y" | The Bash tool has no keyboard. Ask through the question tool |
| "Close enough to what was reported" | A nearby failure is another bug. The output shows their symptom |
| "A real test needs too much setup" | Then name the missing seam. A test that cannot fail on this bug is worse than none |
