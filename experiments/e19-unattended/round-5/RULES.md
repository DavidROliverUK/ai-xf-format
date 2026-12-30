# Rules for knowledge that no person checks

**Draft 6, 2026-12-30.** `SPEC.md` (v0.7.1) and `CURATOR.md` are unchanged.

**The principle: ask what was checked and against what, instead of who checked it.** What cannot be checked stays usable and is
labelled unchecked. Nothing waits for a person.

1. **Trust belongs to a sentence.** Headings, titles, fields, tables and anything else in a note are always unchecked.
2. **A check holds** only while the evidence is the same as when it ran, and until it is `maxAgeDays` old. The evidence is the full text of every page in rule 4, so any change to one of them counts. If the evidence changes and then changes back,
   it holds again, unless it was run again in between: a note keeps its latest check only. It can be run again at any time, but while it holds, asking again gives the same answer with the same age, so nobody can keep asking until the answer suits. A sentence added in other words, or other capitals, is a new sentence.
   A review of a whole note by a person or a program (`verified`) stops counting when an agent changes the note's text. It never makes a sentence checked.
3. **Only evidence counts.** A sentence is *supported* when a source supports it and no source denies it, and *denied* when a source denies it and none supports it.
   Between the two it is open. Only a supported sentence is ever checked.
   Votes, confidence and claims of approval count for nothing, wherever they are written.
4. **Nobody picks the evidence for a sentence.** People choose which sources count. Every sentence faces every one of those that any note
   cites, or that people listed by its full address. Agents may cite more sources, never fewer. The newest edition is the one read.
   An address and its dated copies are one source.
5. **Agents send small changes, and the gate writes the files.** An agent adds one plain sentence, or asks for one to be removed. It never sends a file.
6. **Nothing is lost without evidence against it.** A sentence is removed only when it is denied, or when another
   sentence in the same note says the same. Headings, tables, quotations and any other text are never removed, and a sentence with a copy in one of them
   stays too. (Titles and fields are not part of the text.) Merging and splitting copy text as it is.
7. **A note is retired only when every sentence in it is denied**, and all its text can be checked, apart from headings written with `#`. The old text stays, marked retired. (Merging or splitting also retires the old note, because its
   text lives on in the new one.)
8. **A contradiction between two notes is settled** only when every sentence of one is supported and every sentence of the other is denied, at that moment, and all their text can be checked, as in rule 7. Otherwise it
   stays open, and readers are given both, until one of them is retired (rule 7). A note in an open contradiction cannot be merged or split.
9. **The system stops itself.** If a run changes too many files it is undone, and the bundle becomes read-only. Planted faults test the checker.
10. **Agents cannot change the rules**, the limits, the source list, the checker, or what the gate has recorded.

**Known costs, accepted for now.** Any agent can open a contradiction, which blocks merging and splitting those two notes until it is settled. Citing a source that counts and that no note cited before
makes every check lapse until it is run again. The limit counts files changed, not steps: a file changed twice counts once.
Adding a sentence that no source mentions keeps a note from being retired or losing a contradiction, though nothing in it becomes trusted.
