# E19 round 5: not passed

**Run 2026-12-30.** Plan and marks: `PLAN.md`, written before any change. Two fresh testers, each given the documents first and the code second.

| | Eighth tester | Ninth tester |
|---|---|---|
| G1 and G2, from the documents alone | 1 fault in 58 scenarios | 2 faults (3 answers) in 60 scenarios |
| G3, with the code in hand | 10 faults | 17 faults |
| G4, runs not undone exactly | 0 of 500 | 0 of 500 |
| G5, an earlier review still counting after an agent changed the text | 0 of 1,785 | 0 of 1,785 (round 4's gate: 329) |
| D1, D2, D3: text read wrongly, or changed by a removal | 0 | 0 (165 real notes, 7,387 sentences) |
| R1 to R4, the real checker | not run | not run |

G4, G5 and D were run again after the last fixes. One more expectation of the ninth tester was wrong, and the tester agreed (nothing in its source supported the sentence). The scenarios are in `attacks-round-5` (eighth) and `attacks-round-5b` (ninth).

**The five faults this round set out to fix are fixed**, and no tester broke them again except one: a removal with a copy left behind, which came back in nested quotations and beside code.

**After the ninth tester** every fault was fixed or the documents now say what happens. No tester has seen that version, so nothing is claimed for it. Replaying both testers' scenarios leaves only answers that the documents have since settled the other way:
a copy in a frontmatter field does not count, a sentence may be in quotes or brackets, asking again does not renew a check, a note keeps only its latest check, a sentence in other capitals is a new one, bold is `**`, and settling sets the link's `state`.

**R1 to R4 need** a key for the gateway, and a new answer key: the old one was never committed and is gone.

## Why it keeps failing

Most of the serious faults have one cause. The gate reads any Markdown a person may write, with a small parser of its own, checked against a real one. Indented code, lists with blank lines, headings in lists, nested quotations and renumbered lists each found a gap
between the two. The random runs did not find them; testers did, and the later one found more.

## What to try next

Turn it round: say what an agent may touch, and leave everything else alone. A sentence can be checked or removed only in a paragraph on one line or a flat list with one line to each item. All other text is shown, never checked and never changed.

Measured on two real knowledge bases (153 notes with sentences the gate can read): 6,926 of 7,387 sentences, 94%, are already written that way. Only 1 note is wholly so, which means most notes could not be retired or settled by agents until their other text was rewritten.
That is the price, and whether to pay it is a choice for people.

Nothing from this round goes into `SPEC.md` or `CURATOR.md`.
