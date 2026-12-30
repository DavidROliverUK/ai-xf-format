# Proposed text: a change record in `log.md`

**Released in v0.7 as SPEC §10.2, which is now the text to follow.** This file is the text that was tested.

For SPEC §10.2. Optional. A log without it stays valid.

A log entry says what changed, in a sentence for people. An entry MAY end with a **change record** for programs: a code span holding one JSON object.

```markdown
- **Update** — `refund-window`: the window went from 30 days to 60. `{"id":"refund-window","at":"2026-12-12T10:00:00Z","by":"inbox-agent/1.2","how":"written","why":["mail/311"],"before":"sha256:…","after":"sha256:…"}`
```

| Key | Answers | Value |
|---|---|---|
| `id` | which concept | its `id` |
| `at` | when | a date-time with an offset (§5.6) |
| `by` | who | an actor, as in `generated.by` |
| `how` | how the words arrived | `typed` by a person, `copied` word for word from a source, `computed` by a program, `written` by an AI model, or `merged` from another concept |
| `why` | what caused it | a list: each item is the `id` of a concept in the bundle, or the id or URI of something outside. An empty list means that no cause was given |
| `before`, `after` | what | the **text hash** on each side of the change. `before` is null when the change created the concept, and `after` is null when it deleted it |

The **text hash** is the content hash (§5.7) of the concept without `generated` and `verified`, so that it changes when the concept says something else and not when somebody checks it.

**One entry records one concept.** An entry is a list item, on one line, and nothing follows the code span. All seven keys are required, and others are ignored. An entry with a key missing, a value of the wrong kind, a `how` outside the five words, or an `at` that is not a valid date-time with an offset is an ordinary entry with no record.

**Order.** Records are read oldest first, by `at`. Two with the same `at` are ordered by place in the file, the lower one being older, because a log is newest first.

**Checking a concept.** Take its records in order.

- `none`: it has no record.
- `late`: the first record's `before` is not null, so its history starts part-way.
- `gap`: some record's `before` differs from the `after` of the one before it.
- `stale`: the last `after` is not the text hash of the concept as it is now, or is not null when the concept is gone.
- `ok`: none of these. If several apply, report the first in this list.

**Tracing a cause.** Given a cause S, go through all the records in order.

- A record is **caused by** S if its `why` names S, or names a concept whose version at that moment (its latest earlier record) is touched.
- A version is **touched** if its record is caused by S, or if the version of the same concept before it was touched. It is not touched, whatever its cause, if the concept has been put back: its `after` equals that of an earlier version that was not touched, or the `before` of the concept's first record. (So a concept that a touched record created, and a later one deleted, is not touched.)

The answer is the list of records caused by S, and the list of concepts whose latest version is touched. The second list errs on the side of care: a correction in new words stays on it until a person rules it out.

**For writers.** The program that saves the concept SHOULD write the record, because it knows all seven values, and a model cannot work out the two hashes.

**Merging in Git.** A log takes new entries at the top, so two branches that both add one will conflict. A bundle kept in Git SHOULD have the line `log.md merge=union` in its `.gitattributes`.

**Known limits.** The hashes cover the concept and not the record, so an altered `by`, `how` or `why` is not noticed. Every field is plain text, and whoever can write the file can write a false record.

## Changes since the pre-registered text, 2026-12-30

1. After the blind build, and before any run. That build and `record.py` agreed on all 4,000 random logs, but its author listed ten questions. Settled here: what an entry is, which values make a record unreadable, and that putting a concept back clears it whatever the cause of the last change. One was a gap in the rule: a concept whose history starts part-way could never be put back to what it said before the first record.
2. After the runs. The text said that a model SHOULD NOT be asked for the values. Two models made no mistake in 32 records, so the results do not support that, and it was taken out. The advice on merging and the known limits were added. No rule changed.
