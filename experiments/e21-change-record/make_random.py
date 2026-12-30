"""Random logs for comparing two implementations: python3 make_random.py <count> <cases.json> <expected.json> [seed]"""
import json, random, sys
from record import check, read, trace
R = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 21); h = lambda: "sha256:" + R.choice("abcdefgh") * 4
def case():
    ids = [f"n{k}" for k in range(R.randint(2, 6))]; last, past, lines = {}, {i: [] for i in ids}, []
    day = 1
    for _ in range(R.randint(1, 14)):
        i = R.choice(ids); day += R.choice([0, 0, 1, 2]); hour = R.choice(["09:00:00Z", "09:00:00Z", "10:00:00+01:00", "12:30:00Z", "07:00Z", "23:59:59.5Z"])
        after = R.choice(past[i]) if past[i] and R.random() < .25 else None if R.random() < .04 else f"sha256:{R.randrange(10**6):06}"
        r = dict(id=i, at=f"2026-12-{day:02}T{hour}", by=R.choice(["human:ann", "bot/1"]), how=R.choice(["typed", "copied", "computed", "written", "merged"]),
                 why=[R.choice(ids + ["mail/1", "mail/1", "call/2"]) for _ in range(R.choice([0, 1, 1, 1, 2]))], before=last.get(i), after=after)
        x = R.random()
        if x < .03: r.pop(R.choice(list(r)))
        elif x < .05: r["how"] = "guessed"
        elif x < .07: r["at"] = R.choice(["2026-12-05", "soon", "2026-12-05T09:00:00"])
        elif x < .09: r["before"] = h()
        elif x < .10: r["why"] = "mail/1"
        elif x < .11: r["note"] = "more"
        s = json.dumps(r, separators=(",", ":")) if x < .97 else json.dumps(r)[:-3] + "}"
        if x < .93 or R.random() < .5: lines.append(f"- **Update** — `{i}`: changed. `{s}`"); last[i] = after; past[i].append(after)
        else: last[i] = after; past[i].append(after); lines.append(f"- **Update** — `{i}`: changed, see `n0`.")
    now = {i: (last.get(i) or h()) if R.random() < .9 else h() for i in ids if R.random() < .95}
    if R.random() < .15: R.shuffle(lines)
    return dict(log="# Changelog\n\n## 2026-12-30\n\n" + "\n".join(reversed(lines)) + "\n", now=now, cause=R.choice(["mail/1", "mail/1", "call/2", "n0"]))
cs, ex = [case() for _ in range(int(sys.argv[1]))], []
for c in cs:
    rs = read(c["log"]); ca, to = trace(rs, c["cause"]); ex.append(dict(records=len(rs), check=check(rs, c["now"]), caused=[[r["id"], r["at"]] for r in ca], touched=to))
json.dump(cs, open(sys.argv[2], "w")); json.dump(ex, open(sys.argv[3], "w"))
from collections import Counter; print(Counter(v for e in ex for v in e["check"].values()), "with a touched concept:", sum(bool(e["touched"]) for e in ex))
