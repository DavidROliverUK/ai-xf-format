# E21 plan: who changed what, when, why and how

**Written 2026-12-30, before any run.** The marks and the decision rule are fixed by the commit that adds this file.

## The question

AI-XF 0.6.2 says who changed a concept last and when. What changed is left to Git, why is optional prose in `log.md`, and how is mostly missing. Is a small record worth adding, and where should it live?

## What is compared

- **A, today.** `log.md` as §10.2 asks, at its best: one entry a concept, a sentence saying what changed, and the source named. Tried with and without the bundle's Git history.
- **B, a record in the log.** `CHANGE-RECORD.md`: A's entry, with one JSON object at its end.
- **C, a file for each change**, holding the same seven values, under `changes/`.

B and C hold the same facts. They can only differ in cost, in how well a model reads them, and when two writers work at once.

## The bundle

`world.py`: 40 changes to 10 concepts. The author wrote 20, with six bad ones among them: a planted claim, a stale copy, a change with no cause given, a typing mistake, a rewording that changed the meaning, and a wrong merge. gpt-oss:20b wrote the other 20, used as it gave them.

## Tests

| | Test | Pass mark |
|---|---|---|
| H1 | 20 questions, four each of who, what, when, why and how, half from each half of the bundle, answered by a program without Git | B or C gets at least 18, and at least 5 more than A |
| H2 | Trace `mail/311` and `campaign/9` | every record they caused, and no other |
| H3 | Take out each of the 40 records in turn | all 40 noticed |
| H4 | Two writers add an entry on separate Git branches, on the same day and on different days | B merges with every record intact, given `log.md merge=union` in `.gitattributes`. A plain merge is reported beside it |
| H5 | gemma4:e4b and gpt-oss:20b answer the who, when, why and how questions from the entries for that concept, one question a call | right from B at least 80 % of the time, and no more than 10 points behind C |

**Much of H1 is true by construction**: a record that holds a value can be asked for it. It is there to show what A lacks, and A is given its best case. H2 to H5 can fail.

Recorded, with no pass mark:

- **How often a model makes up an answer that A does not hold**, for who and how. Expected: more than 10 %.
- **Whether a model can write the record.** The same two models are told what an agent did, 16 times each, and asked for `at`, `by`, `how` and `why`. Expected: more than 10 % of records have something wrong, which is the reason for leaving it to the program.
- **Altered records.** Change `by`, `how` or `why` in each record. Expected: none noticed, because the hashes cover the concept and not the record.
- **A correction in new words.** `gold-plan-faq` was put right on 22 December with a different sentence. Expected: it stays on the touched list, a false alarm.
- **Cost** in bytes a change.
- **Logs as they are**: how many entries in this repository's own bundles name a cause, an actor or a method.

## Before the runs

A blind build: an agent that has not seen `record.py` implements `CHANGE-RECORD.md` from its text, and the two are compared on 2,000 random logs. If they differ, the text is settled first, and the change is listed.

## Decision rule

- **B goes forward as a proposal** if H1, H2, H3, H4 and H5 all pass.
- **C goes forward** if B fails H4 or H5 and C passes everything.
- **Neither** if H1, H2 or H3 fails.

A proposal is not a release. It needs review, as E20 does.

## Not tested

Who may read a record, keeping records against a person's right to have their data erased, and forged records: every field is plain text. Claude models are not used, because the gateway returns nothing for them today.
