# Interface for an independent implementation of the proposed rule

Read `PROPOSED-RULE.md` and SPEC §5.6, §6.2, §6.5, §6.6 and §7.1. Do not read `rule.py`, `test_rule.py` or `make_random.py`.

**Input**, a JSON file: a list of bundles, each `{"now": <RFC 3339 instant>, "notes": {<id>: <frontmatter as JSON>}}`. Every `to` is an `id` or an alias. Ids win over aliases. No alias is shared.

**Output**, JSON on standard output: a list with one entry per bundle, `{<id>: {"tier": "unverified" | "machine-confirmed" | "human-reviewed", "again": true | false}}`, for every note.

If the text can be read two ways, choose one, and list the question in your report.
