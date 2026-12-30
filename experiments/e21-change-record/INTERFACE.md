# Interface for an independent implementation

Read `CHANGE-RECORD.md`. Do not read `record.py` or `make_random.py`.

**Input**, a JSON file: a list of cases, each `{"log": <the text of a log.md>, "now": {<concept id>: <its text hash now>}, "cause": <S>}`.

**Output**, JSON on standard output, one item per case:
`{"records": <how many records could be read>, "check": {<concept id>: "ok" | "none" | "late" | "gap" | "stale"}, "caused": [[<id>, <at>], …], "touched": [<id>, …]}`.
`check` covers every concept in `now` and every concept that has a record. `caused` is in the order of the records, and `touched` is sorted by code point.
