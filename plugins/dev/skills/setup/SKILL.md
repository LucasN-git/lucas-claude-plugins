---
name: setup
description: Use when someone sets up or changes how they work with Claude across all projects, their Arbeitsprofil, role per level or token budget ("Profil einrichten", "wie will ich mit Claude arbeiten", "Budget ändern", "mehr/weniger Tokens", "auf welcher Ebene will ich arbeiten"), not for setting up a machine or a project folder - /dev:setup
---

# Setup

This skill writes a person's working profile once per machine, as one block in
`~/.claude/CLAUDE.md`. Every later session reads it to know who decides on which level and how
much planning, checking and agent work the token budget allows.

The budget is resolved here, once. The block holds only the plan for the chosen level and takes
effect because every session loads `~/.claude/CLAUDE.md`; no skill branches on budget. That
keeps the block short and the three levels in one table, `references/levels.md`.

Talk in the person's language; the German lines below are wording templates. Ask through the
question tool the session offers, otherwise in plain chat.

## Levels and roles

| Level | German | Covers |
|---|---|---|
| Requirements | Anforderungen | what the software should do and why |
| Design | Design | interface, UX and app design: what a person sees and operates |
| Architecture | Architektur | modules, data model, interfaces, who calls whom |
| Code | Code | single files and lines |

| Role | German | What Claude does on that level |
|---|---|---|
| decide | entscheiden | presents options in the language of this level and waits |
| review | mitlesen und selbst prüfen | decides, shows decision and reason so the person can check them, accepts objection |
| hand off | abgeben | decides silently, reports only result and open problems, phrased one level higher; asks the person nothing on this level |

A role is a classification, not a cage: each level may carry a free sentence from the person
that refines or contradicts it ("Architektur: mitlesen, aber beim Datenmodell entscheide ich mit").

## Steps

Read `references/profile-block.md` before step 1; it holds the markers and the block's shape.

1. **Read.** Read `~/.claude/CLAUDE.md` (it may not exist yet) and search it for the start
   marker. With a block present, summarize it in three lines, ask what should change, and in
   steps 2 to 5 ask only about those parts. Done when it is clear whether this is a new profile
   or a change, and for a change which parts are asked again.
2. **Let the person tell.** One open question, answered freely. The profile holds for all
   projects, so ask about the person, not about a project:
   „Wie arbeitest du mit Claude an Software? Was hast du gelernt oder studiert, was machst du
   selbst, und was soll Claude dir abnehmen?"
   Done when the person has answered in their own words.
3. **Classify.** Propose a role for each level, each with one sentence of reason drawn from the
   person's words, and offer the free sentence:
   „Aus deiner Antwort ordne ich so ein: … Passt das? Jede Ebene kannst du auch in eigenen
   Worten beschreiben."
   Ask again until every level is confirmed or rephrased. Done when all four levels have a role
   and every free sentence is recorded word for word.
4. **Budget.** Read `references/levels.md` and show the three levels the way its last section
   describes. Done when the person has chosen one level.
5. **Style and approvals.** Ask briefly, proposing what the existing CLAUDE.md already says:
   - answer style: language, brevity (bullets or prose), how Claude asks back;
   - approvals: for each of commit, local merge, push and deploy, what Claude does unasked, in
     the person's words; steps in between count („committen nach Abnahme der Übergabe"). With
     nothing written yet, propose that it waits for an explicit request. When the file
     contradicts itself here, quote both places and ask;
   - the most agents at the same time: propose 3, because every agent takes memory.
   Done when all three have an answer.
6. **Build the block** per `references/profile-block.md`. Take the budget table from the
   current `levels.md` column even when the level stayed the same, so a rerun picks up changed
   rows; rows marked as deviation stay. Read the block against itself: where an answer from
   step 5 and a budget row disagree, ask which holds and write only that. Then find the
   overlaps with the existing CLAUDE.md per „Overlaps" in `profile-block.md`. Done when the
   block contradicts nothing in itself and every overlap is listed with heading and rows, or
   the list is empty.
7. **Preview.** Fill a copy of `assets/preview.html` in the scratchpad: `{{DATUM}}` today's
   date, `{{BLOCK}}` the block, `{{STUFE}}` the sentence on the level's effect or nothing,
   `{{ABSCHNITTE}}` one entry per overlap after the patterns in the page's comment
   (`abschnitt-1`, `abschnitt-2` …), each saying in one line what would go and what would stay;
   then delete the comment. Escape `&`, `<` and `>` in everything inserted, so the markers show
   as text. Translate the labels when the person does not speak German. Load what the artifact
   tool requires, publish with `capabilities: {db: {}}`, then say:
   „Hier ist die Vorschau: <Link>. Antworte dort und gib mir hier kurz Bescheid."
   Read collection `antworten`: document `vorschau` with `wahl` `a` (write as shown) or `b`
   (change per `notiz`), and per entry `abschnitt-N` with `wahl` `weicht` (the block applies,
   the section gives way) or `bleibt`, plus `notiz`. An answer counts only when its `geaendert`
   is later than this publish. Without an artifact tool, ask the same in chat. Done when the
   block is agreed and every entry decided, or changes are named; rework them and publish again
   from the same path.
8. **Write.** First copy `~/.claude/CLAUDE.md` to
   `~/.claude/CLAUDE.md.before-setup-<YYYY-MM-DD-HHMMSS>`; when that name exists, wait a second.
   Apply the decisions per „Overlaps" in `profile-block.md`. A new profile goes at the end of
   the file, never inside another tool's marker pair; a change replaces only what lies between
   the markers. Done when `grep -c` on the reread file counts each marker exactly once and a
   diff against the backup touches only the block and the sections that gave way.
9. **Report.** Say what was written, which sections gave way, which precedence lines the block
   carries and, when it applies, the sentence on the level's effect, where the backup lies, and
   that `/dev:setup` changes the profile later. When the chosen level's main model differs
   from the one running, say how to switch: `/model`. Done when all of these are in the reply.
