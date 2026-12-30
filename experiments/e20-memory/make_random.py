"""Random bundles for comparing two implementations: python3 make_random.py <count> <bundles.json> <expected.json> [seed]"""
import json, random, sys
from rule import Bundle, NOW
R = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 20261230); day = lambda: f"2026-{R.randint(1, 12):02}-{R.randint(1, 28):02}T{R.randint(0, 23):02}:00:00Z"
def note(i, ids):
    fm = dict(type="Claim", id=i)
    if R.random() < .9: fm["generated"] = dict(by="a/1", **({} if (x := R.random()) < .06 else {"at": "not a date"} if x < .1 else {"at": day()}))
    if R.random() < .85: fm["verified"] = [dict(by=R.choice(["process:p", "human:ann", "team:t", "b/2"]), **({"at": day()} if R.random() < .95 else {})) for _ in range(R.randint(1, 3))]
    if R.random() < .12: fm["status"] = "deprecated"
    if R.random() < .15: fm["stale_after"] = R.choice([day(), "2027-06-01T00:00:00Z", "2027-06-01", "soon"])
    if R.random() < .2: fm["aliases"] = [i + "-old"]
    ln = []
    for t in R.sample(ids, R.randint(0, min(3, len(ids)))): ln.append(dict(rel=R.choice(["derived-from"] * 6 + ["imported", "relates-to", "supports"]), to=t))
    if R.random() < .06: ln.append(dict(rel="derived-from", to="nowhere"))
    if R.random() < .1: ln.append(dict(rel="contradicts", to=R.choice(ids), **R.choice([{}, {"state": "open"}, {"state": "resolved", "resolved": {"by": "human:ann", "at": day()}}])))
    if fm.get("status") and R.random() < .5: ln.append(dict(rel="merged-into", to=R.choice(ids)))
    if ln: fm["links"] = ln
    return fm
out, exp = [], []
for _ in range(int(sys.argv[1])):
    ids = [f"n{k}" for k in range(R.randint(2, 9))]; notes = {i: note(i, [x for x in ids if x != i]) for i in ids}
    for fm in notes.values():
        for l in fm.get("links", []):
            if (t := notes.get(l["to"])) and t.get("aliases") and R.random() < .4: l["to"] = t["aliases"][0]
    B = Bundle(notes); out.append(dict(now=NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), notes=notes)); exp.append({i: dict(tier=B.tier(i), again=bool(B.again(i))) for i in notes})
json.dump(out, open(sys.argv[2], "w")); json.dump(exp, open(sys.argv[3], "w"))
from collections import Counter; print(Counter(v["tier"] for e in exp for v in e.values()), Counter(v["again"] for e in exp for v in e.values()))
