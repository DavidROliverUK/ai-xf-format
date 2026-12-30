# E21: who changed what, when, why and how

Is a small change record worth adding to AI-XF, and where should it live? Plan: `PLAN.md`. Proposed text: `CHANGE-RECORD.md`. Results: `../RESULTS.md`, E21.

| Run | What it does |
|---|---|
| `uv run --with pyyaml python3 run.py` | H1 to H4, and writes the questions for the models |
| `bun models.ts <model> <out.json>` | H5 and the writing test, with `GATEWAY_BASE_URL` and `GATEWAY_API_KEY` set to any OpenAI-style endpoint |
| `bun score.ts` | marks the saved answers |
| `python3 make_random.py 2000 c.json e.json 31`, `bun blind-builds/second.ts c.json > a.json`, `python3 compare.py e.json a.json` | compares a blind build with `record.py` |

`blind-builds/first.rb` was built from an earlier text and is expected to differ in some cases.
