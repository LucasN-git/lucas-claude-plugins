# Profile block

Every session loads the block, so it stays short and holds only the chosen budget level; the
other columns would cost context and invite Claude to pick a level per task.

## Markers

The block sits between these two lines. An existing block is found by the prefix
`<!-- dev:setup profile start`; a change replaces only what lies between the markers. Every
write sets the date anew.

```
<!-- dev:setup profile start, YYYY-MM-DD, change with /dev:setup -->
<!-- dev:setup profile end -->
```

## Shape

In this order, in the person's language, headings included:

1. **Heading** `# Arbeitsprofil`, first level, so the block never hangs under the heading before it; the parts below one level lower.
2. **Person**: one or two sentences in the third person from the free answer, covering background, what the person does themselves and what Claude takes off them. The name comes from that answer or the existing CLAUDE.md, else „Die Person"; never ask for it.
3. **Rollen je Ebene**: a table of level, role and what it means for Claude, worded from the role table in `SKILL.md` and sharpened by the person's words. Below it one line per free sentence, same content in the third person, then these two fixed sentences: „Ein freier Satz zu einer Ebene gilt vor ihrer Rolle. Fällt eine Frage auf eine Ebene, auf der die Person nicht entscheidet, beantwortet Claude sie selbst und notiert sie."
4. **Budget: <level>**: a table of moment and what runs, holding only the chosen column of `levels.md`. Below it the rows of "Same at every level" in two or three sentences, then the precedence lines.
5. **Stil und Freigaben**: at most three style lines (language, brevity, how Claude asks back) that only summarize; detailed style rules stay in their own section. Then per action what Claude does without being asked, and the most agents at the same time.

## Overlaps

An overlap is a section of the existing CLAUDE.md that says something a row of the block also
or differently says: model choice, final checks, style, approvals, browser use, a fixed
planning flow. A section that only says the same at more length is no overlap: it stays and
is not offered as a decision. A section between another tool's markers
(an HTML comment pair such as `<!-- name:block -->`) always stays and is never edited, since
that tool would write it back. When it is unclear whether a section overlaps or contradicts,
ask the person instead of deciding.

- **Giving way.** Remove a sentence only when the block carries all of it or it contradicts
  the rows the entry names; any other sentence stays; for one in doubt, ask the person. What remains
  reads on its own, so a list keeps its lead-in. A heading left empty goes too.
- **Precedence line.** A section that stays and contradicts the block gets one line naming
  every row it touches, of any part:
  `Abschnitt „<heading>" gilt vor den Zeilen „<row>", „<row>".` (one row: `vor der Zeile`).
  When it contradicts an answer from step 5, its preview entry says „widerspricht deiner
  Antwort von eben", and if it stays, that row takes the section's wording instead, with no
  precedence line. A contradiction the person already settled in step 5 is not asked again:
  its entry has no choice, says „in Schritt 5 entschieden" and names the sentences that go;
  objection runs through the overall question.
- **Deviation.** A budget row the person overrode in step 6 ends in
  „(abweichend von der Stufe)". A rerun keeps it; after a level change step 6 checks it again.
- **Effect of the level.** A row counts when the chosen column differs from at least one
  other. When precedence lines cover half or more of these rows, preview and report say so:
  „Die Stufe ändert wenig, solange diese Abschnitte stehen bleiben; sag ‚Überschneidungen neu
  entscheiden‘, um sie wieder zur Wahl zu stellen."
- **Change run.** List only overlaps with the parts that change, or all of them with a choice
  when the person wants to decide them anew. Drop an existing precedence line when the new
  block no longer contradicts it; the preview says so in one line. A section that already
  stays and contradicts a new row gets the new line without asking again; the preview shows
  it.

## Example

A made-up person on `standard`. The budget rows mirror `levels.md`; where the two differ,
`levels.md` wins.

```
<!-- dev:setup profile start, 2026-12-11, change with /dev:setup -->
# Arbeitsprofil

Mara Lind ist UX-Designerin und baut nebenher eigene Web-Apps. Sie hat Kommunikationsdesign studiert, schreibt keinen Code und will Abläufe und Oberfläche selbst bestimmen.

## Rollen je Ebene

| Ebene | Rolle | Heißt für Claude |
|---|---|---|
| Anforderungen | entscheiden | Optionen vorlegen und warten |
| Design | entscheiden | Optionen als Entwurf oder Screenshot zeigen und warten |
| Architektur | mitlesen und selbst prüfen | entscheiden, Entscheidung und Grund nachprüfbar zeigen, Einspruch annehmen |
| Code | abgeben | still entscheiden, nur Ergebnis und offene Probleme melden, in Worten der Architektur; nie eine Frage |

Architektur: Beim Datenmodell entscheidet Mara mit.
Ein freier Satz zu einer Ebene gilt vor ihrer Rolle. Fällt eine Frage auf eine Ebene, auf der die Person nicht entscheidet, beantwortet Claude sie selbst und notiert sie.

## Budget: standard

| Moment | Was läuft |
|---|---|
| Hauptmodell | Opus |
| Subagenten | Opus für Bau und Urteil, Sonnet fürs Finden und Lesen |
| Feature planen | Ausfragen als Artefakt-Seite mit Antwortfeldern, mehrere Runden wenn nötig, letzte Fragen im Chat; Optionen knapp |
| Neue Seite oder neues Feature mit Oberfläche | Ist-Stand und ein echt gebauter Vorschlag, sparsam |
| Bauen | ein Bau-Agent |
| Tests | Tests am Interface für jedes neue Verhalten |
| Review im Abschluss | kleines Review (`dev:wrap-up`) bei jeder Code-Änderung; tiefes Review (das des Projekts, sonst `starter:review`, wenn installiert, sonst ein zweiter `code-review`-Durchgang auf `high`) bei großem Umbau |
| Größe des Codes | zählen, bei Überschreitung der Projektgrenze schrumpfen |
| UX-Review | geänderte Seiten im Browser ansehen, Handy und Desktop |
| Architektur-Prüfung | Scan, wenn ein Modul dazukommt |
| Bericht | Artefakt bei Plan und Übergabe eines Features |

Maschinelle Prüfungen (Tests, die Regeln des Projekts erzwingen, Typprüfung, bestehende Tests, Größenzählung) laufen immer; eine rote behebt Claude selbst und meldet nur, was offen bleibt, und die Fertigmeldung trägt Befehl und Ausgabe oder ein Bild.
Die Prüftiefe folgt dem Risiko; Vorschlagsseiten für bloße Änderungen und ein tiefes UX-Review über alle Seiten laufen nur auf ausdrückliche Bitte, und „diesmal gründlich" oder „diesmal schnell" gilt für eine Aufgabe. Ein Projekt darf Budget und Rollen in seiner eigenen CLAUDE.md überschreiben.
Abschnitt „Browser-Tests" gilt vor der Zeile „UX-Review".

## Stil und Freigaben

Antworten auf Deutsch, knapp, in Stichpunkten; Rückfragen über das Fragen-Werkzeug.
Committen, lokal mergen, pushen und deployen erst auf ausdrückliche Bitte. Höchstens 3 Agenten gleichzeitig.
<!-- dev:setup profile end -->
```
