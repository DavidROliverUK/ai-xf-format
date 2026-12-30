# E19: can knowledge be kept without a person in the loop?

**Not passed. The rules in this folder are not part of AI-XF: do not adopt them.** `SPEC.md` and `CURATOR.md` do not use them. They are kept here because a failed
experiment is evidence too.

Two parts were tested. A **checker** compares one sentence with its source. A **gate** decides what an agent may change on the strength of that check.
The checker passed every mark. The gate has not passed in any round.

| Round | What changed | Result | Read |
|---|---|---|---|
| 1 to 3 | Rules drafted, then moved to trust in single sentences | 13, 3, then 6 exploits with the code in hand | [`e19-results.md`](./e19-results.md) |
| 4 | Agents send steps, and the gate writes the files | Four testers in turn found 5, 2, 5 and 3 broken rules | [`round-4/results.md`](./round-4/results.md) |
| 5, the latest | Round 4's open faults fixed; an agent's edit ends an earlier review | Two testers found 11 and 19 faults | [`round-5/results.md`](./round-5/results.md) |

The latest rules are [`round-5/RULES.md`](./round-5/RULES.md). Each round's plan was committed before it ran; the results pages cite commits, which are in this
repository's history.

**Not tested:** the real checker inside the gate (R1 to R4), and round 5's gate as it stands after the last fixes, which no tester has seen.

The title of `round-4/results.md` says "not committed". That was true when it was written; the page is left as it was.

## Re-running round 5

```sh
bun install
bun round-5/smoke.ts
bun round-5/score.ts                                # G4
bun round-5/trust.ts ../../tools/ai-xf-validate.py  # G5
bun round-5/differ.ts                               # D1 and D2; add folders of notes for D3
bun round-5/scenarios.ts attacks-round-5/*.json attacks-round-5b/*.json
```

The last command reports 12 differences in 150 scenarios. `round-5/results.md` explains them: answers that the documents have since settled the other way, and one
expectation that its tester agreed was wrong.
