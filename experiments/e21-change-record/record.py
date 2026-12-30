"""E21: reads change records from a log.md, checks them and traces a cause."""
import json, re, sys
from datetime import datetime
KEYS, HOW = ("id", "at", "by", "how", "why", "before", "after"), ("typed", "copied", "computed", "written", "merged")

def instant(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)", s): return None
    try: return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError: return None

def valid(r):
    text = lambda x: isinstance(x, str) and x != ""
    return (isinstance(r, dict) and all(k in r for k in KEYS) and text(r["id"]) and text(r["by"]) and instant(r["at"]) and r["how"] in HOW
            and isinstance(r["why"], list) and all(map(text, r["why"])) and all(r[k] is None or text(r[k]) for k in ("before", "after")))

def read(log):
    """Records, oldest first."""
    out = []
    for n, line in enumerate(log.splitlines()):
        m = re.fullmatch(r"\s*[-*] .*?`(\{.*\})`\s*", line)
        if not m: continue
        try: r = json.loads(m[1])
        except ValueError: continue
        if valid(r): out.append((instant(r["at"]), -n, r))
    return [r for _, _, r in sorted(out, key=lambda x: x[:2])]

def check(records, now):
    out = {}
    for i in {*now, *(r["id"] for r in records)}:
        rs = [r for r in records if r["id"] == i]
        out[i] = ("none" if not rs else "late" if rs[0]["before"] is not None else "gap" if any(b["before"] != a["after"] for a, b in zip(rs, rs[1:]))
                  else "stale" if rs[-1]["after"] != now.get(i) else "ok")
    return out

def trace(records, cause):
    touched, clean, caused = {}, {}, []                 # concept -> is its latest version touched; concept -> hashes of its untouched versions
    for r in records:
        clean.setdefault(r["id"], {r["before"]})             # what it said, or that it did not exist, before its first record
        i = r["id"]; hit = cause in r["why"] or any(touched.get(w) for w in r["why"])
        if hit: caused.append(r)
        touched[i] = (hit or touched.get(i, False)) and r["after"] not in clean[i]
        if not touched[i]: clean[i].add(r["after"])
    return caused, sorted(i for i, t in touched.items() if t)

if __name__ == "__main__":
    res = []
    for c in json.load(open(sys.argv[1])):
        rs = read(c["log"]); caused, touched = trace(rs, c["cause"])
        res.append(dict(records=len(rs), check=check(rs, c["now"]), caused=[[r["id"], r["at"]] for r in caused], touched=touched))
    json.dump(res, sys.stdout)
