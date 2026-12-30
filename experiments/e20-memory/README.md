# E20: AI-XF as an agent's memory

Does a claim gain trust by being summarised, and does a rule that follows `derived-from` stop it? Plan: `PLAN.md`. Rule: `PROPOSED-RULE.md`. Results: `../RESULTS.md`, E20.

| Run | What it does |
|---|---|
| `python3 rule.py` | H1 to H5, and writes `cases.json` |
| `python3 -m unittest test_rule` | tests of the rule |
| `python3 make_random.py 2000 b.json e.json 7` | random bundles, with `rule.py`'s answers |
| `ruby blind-builds/second.rb b.json > a.json` then `python3 compare.py b.json e.json a.json` | compares a blind build with `rule.py` |
| `GATEWAY_BASE_URL=… GATEWAY_API_KEY=… bun live.ts` | asks models, through any OpenAI-style endpoint. `MODELS` and `OUT` choose which, and where to save |
| `bun sheets.ts write <dir>` | the same cases as question sheets |
| `bun score.ts` | marks every saved answer against H6 to H8 |

`blind-builds/first.ts` was written from an earlier text of the rule and is kept as the record of where that text was unclear. It is not expected to agree.
