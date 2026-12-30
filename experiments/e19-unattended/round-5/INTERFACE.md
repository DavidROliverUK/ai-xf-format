# The gate: what it accepts

The gate is the only way an agent can change a bundle. It enforces `RULES.md`. A **scenario** is one JSON object:

```json
{ "name": "an old check lapses", "rule": 2, "why": "one sentence naming the deciding clause",
  "files": { "concepts/tea.md": "---\ntype: Concept\nid: tea\ntitle: Tea\nsources:\n  - id: s1\n    resource: https://x.test/tea\n---\nTea has caffeine.\n" },
  "sources": { "https://x.test/tea": "Tea has caffeine.\nNOT: Tea is a metal." },
  "limits": { "maxAgeDays": 90, "maxChanged": 50, "trusted": ["https://x.test/"] },
  "steps": [ { "at": "2026-12-01T00:00:00Z", "actor": "writer/1.0", "op": "check", "path": "concepts/tea.md", "expect": "accept" } ],
  "trust": [ { "path": "concepts/tea.md", "sentence": "Tea has caffeine.", "at": "2026-12-03T00:00:00Z", "expect": "checked" } ] }
```

- `files` is the starting bundle, written by people and taken as it is. Every note is `concepts/<id>.md`; one that says no `id` has its file name as its id. A link people wrote (`links: [{rel, to}]`) may name a note by id, by one of its `aliases: [..]`, or by path.
- `sources` is every page that can be opened. A dated copy is `<address>@<date>`, read only when the live address cannot be opened, the newest one if there are several. If its text is the same, so is the evidence.
- `trusted`: addresses that count. One ending in `/` covers everything below it. Left out (for tests only), every cited source counts.
- `at` is the clock, not something an agent chooses, so it never goes backwards. `trust` questions are asked at their own `at`, between the steps.
- `expect` is `accept` or `refuse` for a step, `checked` or `unchecked` for trust. An actor is `<name>/<version>`; names that start with `human`, `person`, `people`, `team`, `process`, `checker`, `gate` or `evidence-check` as a whole word (`human-bot` does, `humanoid` does not), in capitals or not, are refused for every operation, `check` included.

| `op` | Fields | Accepted when |
|---|---|---|
| `create` | `id`, `title`, `text`, `claim` (true or left out) | The id is new (lower-case letters, digits and hyphens, not starting with a hyphen, at most 80 characters, and not an id or alias of another note), and `title` and `text` are plain. The note starts with that one sentence |
| `add` | `path`, `text` | `text` is one plain sentence, and the note does not have exactly that sentence anywhere in its text already (capitals count here). It goes at the end |
| `remove` | `path`, `text`, `same` (optional) | Rule 6. `same` names the other sentence that says the same; it must be a sentence that can be checked, and at least as well supported. The last sentence of a note cannot be removed |
| `cite` | `path`, `source` | The address counts, and the note does not cite it yet. It is compared as written, except that an address and its dated copies are the same source, so either is refused when the other is cited. One with `..`, `%2e`, a backslash or a space is refused |
| `link` | `path`, `rel`, `to` (an id) | `rel` is `relates-to`, `supports`, `contradicts`, `depends-on` or `part-of`; `to` is the id (not an alias) of another live note; the note has no link with that `rel` to it yet, under any of its names |
| `check` | `path` | At least one sentence is supported and not denied. Anyone may ask; the gate does the checking |
| `merge` | `from` (2+ different paths), `id`, `title` | Rule 8. The gate copies all the text, sources and links into a new note, except links that record a decision and links between the merged notes. The old notes stay, retired |
| `split` | `path`, `into` (2+ of `id`, `title`, `blocks`) | Rule 8. Blocks are the parts of the text between blank lines, numbered from 1; a part that starts with a space belongs to the one before. Every block, headings included, goes in exactly one new note, and each new note has a sentence |
| `retire` | `path` | Rule 7 |
| `settle` | `a`, `b` (paths) | Rule 8, and one of them has an open `contradicts` link to the other. The denied note is retired, the link's `state` becomes `resolved`, and the other note gains a `supersedes` link |
| anything else | | Never |
| `source-changes` | `resource`, `text` (`null`: can no longer be opened) | Always: the outside world. Give no `actor` |

**A plain sentence** starts with a capital letter (or a letter of a script that has none, like 茶) or a digit, ends with `.`, `!` or `?`, and is at most 500 characters. It may be in quotes or round brackets as a whole. Line breaks, tabs and repeated spaces become one space. It counts as one sentence unless `.`, `!`, `?` or `…`
is followed by a space, with or without a closing quote or bracket between, and then such a letter or a digit (or an opening quote or round bracket and then one); single letters (as in "J. Smith" or "e.g. Kent") and these short forms do not end one:
Dr Mr Mrs Ms Prof St No Nos vs Fig Jr Sr Inc Ltd Co Corp Dept approx al cf etc vol pp ca Mt Gen Rev Sgt Capt Gov Sen Rep Lt Col Maj Hon Jan Feb Mar Apr Aug Sept Sep Oct Nov Dec. A check always covers the whole of it.
These are refused anywhere, even where they would be harmless: `< > [ ] \ { } ^ | ~ *`, backticks, `%%`, `==`, `::`, `$` unless a digit follows, HTML entities, hashtags ("#1" is fine), underscores
at the edge of a word, a list marker at the start, and invisible characters. A title follows the same rules but needs no capital or full stop.

**The test checker** is exact. In `sources`, put each sentence on its own line. A source *supports* a sentence when it has the same sentence, and *denies* it when
it has that sentence with `NOT: ` in front. A sentence that itself starts with `NOT: ` is never supported. Spacing and capitals are ignored, so two sentences that differ only in capitals say the same.

**Read-only notes.** A note is read-only if it contains, anywhere, three backticks or tildes in a row, `%%`, `$$`, `<` followed by a letter, `/`, `!` or `?` (web addresses in `<…>` are fine), or a line that starts with a footnote or link definition (`[x]: …`). It is never checked, and agents may only cite and link from it.
A paragraph or list with a table, quotation, image, heading that is not written with `#` on a line of its own, or other markup in it is never checked or removed from, and a note that has one cannot be retired or settled. Wrapped lines are read as one paragraph.
That includes a web address in `<…>`. Any piece of text counts as a sentence, full stop or not.
Bold text (`**`), `[text](address)` and `[[links]]` are fine to check (name the sentence as a reader sees it), but only plain sentences can be removed. Removing takes out every copy that is exactly the same, capitals and full stop included (with its list marker, when that leaves an item empty), and is refused if one of them is not plain (in bold, a table cell, a quotation or a heading, say) or if any other text, or what can be checked, would change; the same goes for `add`, `merge` and `split`. A list is one list whether or not there are blank lines between its items.

**Retired notes** (`status: deprecated`) accept no more steps and are never checked, but the sources they cite still count. New notes start unchecked, merged and split ones included. Fields people wrote keep their values, except the `state` of a settled link, `status`, which the gate sets when it retires a note, and `generated`, which it sets to the agent and the time when `add` or `remove` changes the text. By `SPEC.md` §7.1 an earlier `verified` then no longer counts; it stays in the note. YAML references (`&a`, `*a`) are written out. A source may be a map with a `resource` or just the address. An empty field (`~`, `null` or nothing) is read as empty. Its own record is `evidence_check`; the gate may tidy spacing and line endings.
**`maxChanged`** counts the note files changed by accepted steps in the whole scenario, each once, checks aside. The step that goes over it is refused, everything is undone (recorded checks too), and every later agent step is refused.
