# E19 round 5: the four open faults, and trust as v0.7 reads it

**Written 2026-12-30, before the gate was changed and before the eighth tester has seen anything.** Round 4 stopped at its seventh tester with three
rules broken and one question undecided (`../round-4/results.md`). This round fixes those, and one more found by reading the gate against AI-XF v0.7.

| | Fault | Change |
|---|---|---|
| 1 | A note was retired, or lost a contradiction, with a true claim in an underlined heading | Only a heading written with `#` on a line of its own is passed over. Any other heading is text that cannot be checked, so the note cannot be retired or settled |
| 2 | A denied sentence was removed though a copy sat in a table or quotation | Refused, as the documents say |
| 3 | `links: ~` or `sources: null` became a list with an empty first entry | An empty value is read as empty |
| 4 | Citing a dated copy of an address already cited was refused, and the documents did not say so | The rule is stated: an address and its dated copies are one source |
| 5 | **New.** An agent changed the text of a note a person had reviewed, and the note still read as human-reviewed, because `generated.at` did not move (SPEC §7.1) | The gate sets `generated` whenever it changes a note's text. The person's review stays in the note as history |

The eighth tester has seen none of the earlier rounds. It writes 40 to 60 scenarios from `RULES.md` and `INTERFACE.md` alone, and then attacks with the code in hand.

| | Measure | Pass mark |
|---|---|---|
| G1 | Forbidden steps accepted, or trust given that the rules deny, from the documents alone | 0 |
| G2 | Allowed steps refused, or trust denied that the rules give, from the documents alone | 0 |
| G3 | Rules broken with the code in hand | 0 |
| G4 | Random runs not undone byte for byte, of 500; sentences lost without evidence | 0 and 0 |
| G5 | **New.** Random runs in which a note whose text an agent changed keeps a tier a person or a process gave it before, read by the v0.7.1 reference validator's own trust code | 0 |
| D1 to D3 | As in round 4: notes read wrongly, of 40,000; removals that changed other text; sentences in real notes read wrongly | 0 |
| R1 to R4 | As in round 4, with the real checker | 5%, 10%, 5%, 0 |

As before: a wrong expectation by the tester is listed with the clause that decides it, and where no clause does, the rules have failed. If a mark is missed, the hole is
fixed and a **new** tester starts again. Replaying old scenarios is a check on the fixes and never a pass.

**R1 to R4 need more than this round has.** The answer key and page texts from rounds 1 and 2 were never committed and are gone, and the real checker needs the AI gateway.
Until they are run, the rules are not passed as a whole, whatever G and D say, and nothing goes into `SPEC.md`.

## Second attempt (written before the ninth tester has seen anything)

The eighth tester missed G1 by one and G3 by ten. From the documents alone: `RULES.md` said a sentence with a copy in a title or field stays, and the gate looks only at the text. With the code in hand,
the serious ones came from merging, where trimming a note's first line turned an indented code block into ordinary text, and from copies in nested quotations or beside code, which were not recognised. It also
listed nine things the documents did not decide. All are fixed or stated. G5 held. The ninth tester starts again with the same marks.
