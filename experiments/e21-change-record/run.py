"""E21, the parts that need no model: uv run --with pyyaml python3 run.py   Writes results.json, questions.json and sheets for models.ts."""
import json, os, pathlib, random, re, subprocess, tempfile
from record import check, read, trace
from world import MINE, world
here = pathlib.Path(__file__).parent; W = world(); MY = {m[0] for m in MINE}; J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
rec = lambda c: {k: c[k] for k in ("id", "at", "by", "how", "why", "before", "after")}
word = lambda c: "Creation" if c["before"] is None else "Update"
A = lambda c: f"- **{word(c)}** — `{c['id']}`: {c['sentence']}." + (f" Source: {', '.join(c['why'])}." if c["why"] else "")
B = lambda c: A(c) + f" `{J(rec(c))}`"
def C(c):
    n = f"{c['at'][:19].replace(':', '')}-{c['id']}"
    return n, f"---\ntype: Change\nid: {n.lower()}\nconcept: {c['id']}\nat: \"{c['at']}\"\nby: {c['by']}\nhow: {c['how']}\nwhy: {J(c['why'])}\nbefore: {c['before'] or 'null'}\nafter: {c['after']}\n---\n\n{c['sentence']}.\n"
def log(cs, entry):
    out, day = ["# Changelog"], None
    for c in reversed(cs):
        if c["at"][:10] != day: day = c["at"][:10]; out += ["", f"## {day}", ""]
        out.append(entry(c))
    return "\n".join(out) + "\n"
def git(d, *a, **env): return subprocess.run(["git", "-c", "commit.gpgsign=false", *a], cwd=d, capture_output=True, text=True, env={**os.environ, "GIT_AUTHOR_NAME": "x", "GIT_AUTHOR_EMAIL": "x@example.com", "GIT_COMMITTER_NAME": "x", "GIT_COMMITTER_EMAIL": "x@example.com", **env})
now = {c["id"]: c["after"] for c in W}; res = {}

# Readers for A: what a program can get from the prose, then the same with Git's authors
def read_a(text):
    out, day = [], None
    for l in text.splitlines():
        if m := re.fullmatch(r"## (\S+)", l): day = m[1]
        elif m := re.fullmatch(r"- \*\*\w+\*\* — `([^`]+)`: (.*?)\.(?: Source: (.*)\.)?", l): out.append(dict(id=m[1], when=day, what=m[2], why=m[3].split(", ") if m[3] else [], who=None, how=None))
    return out
logA, logB = log(W, A), log(W, B); a = read_a(logA)
with tempfile.TemporaryDirectory() as d:
    git(d, "init", "-q", "-b", "main")
    for n, c in enumerate(W):
        pathlib.Path(d, c["id"] + ".md").write_text(c["file"]); pathlib.Path(d, "log.md").write_text(log(W[:n + 1], A)); git(d, "add", "-A"); git(d, "commit", "-qm", c["sentence"], GIT_AUTHOR_NAME=c["by"], GIT_AUTHOR_DATE=c["at"])
    who = {(i, l.split("\t")[1][:10]): l.split("\t")[0] for i in now for l in git(d, "log", "--format=%an\t%aI", "--", i + ".md").stdout.splitlines()}
ag = [{**e, "who": who.get((e["id"], e["when"]))} for e in a]
rb = read(logB); what = {(e["id"], e["when"]): e["what"] for e in a}
b = [dict(id=r["id"], when=r["at"][:10], what=what[r["id"], r["at"][:10]], who=r["by"], why=r["why"], how=r["how"]) for r in rb]
def read_c(t): f = dict(l.split(": ", 1) for l in t.split("---")[1].strip().splitlines()); return dict(id=f["concept"], when=f["at"][1:11], what=t.split("---\n\n")[1].strip().rstrip("."), who=f["by"], why=json.loads(f["why"]), how=f["how"])
cc = [read_c(C(c)[1]) for c in W]

# H1: 20 questions
R = random.Random(21); Q = []
ASK = dict(who="Who or what made the change to `{i}` on {d}?", what="What changed in `{i}` on {d}?", when="On what date was this change made to `{i}`: \"{s}\"?", why="What caused the change to `{i}` on {d}?", how="How did the new words of `{i}` arrive on {d}: typed, copied, computed, written or merged?")
once = [c for c in W if sum(x["id"] == c["id"] and x["at"][:10] == c["at"][:10] for x in W) == 1 and sum(x["id"] == c["id"] and x["sentence"] == c["sentence"] for x in W) == 1]
for t in ASK:
    for mine in (True, False):
        for c in R.sample([c for c in once if (c["id"] in MY) == mine], 2):
            Q.append(dict(type=t, id=c["id"], day=c["at"][:10], ask=ASK[t].format(i=c["id"], d=c["at"][:10], s=c["sentence"]), answer=dict(who=c["by"], what=c["sentence"], when=c["at"][:10], why=c["why"], how=c["how"])[t], shared={c["at"][:10]}.pop()))
def right(es, q):
    e = [e for e in es if e["id"] == q["id"] and (e["what"] == next(c["sentence"] for c in W if c["id"] == q["id"] and c["at"][:10] == q["day"]) if q["type"] == "when" else e["when"] == q["day"])]
    return len(e) == 1 and e[0][q["type"]] == q["answer"]
res["H1"] = {n: {"of 20": sum(right(es, q) for q in Q), **{t: sum(right(es, q) for q in Q if q["type"] == t) for t in ASK}} for n, es in [("A, no Git", a), ("A, with Git", ag), ("B", b), ("C", cc)]}

# H2: tracing. The right answers were written by hand from the story, not from the code.
TRUE = {"mail/311": ([("refund-window", "2026-12-12"), ("gold-plan-faq", "2026-12-13"), ("december-offers", "2026-12-15")], ["december-offers"]), "campaign/9": ([("december-offers", "2026-12-12")], ["december-offers"])}
res["H2"] = {}
for s, (want, still) in TRUE.items():
    ca, to = trace(rb, s); got = [(r["id"], r["at"][:10]) for r in ca]
    res["H2"][s] = dict(right=got == want, missed=[x for x in want if x not in got], extra=[x for x in got if x not in want], touched=to, false_alarms=[x for x in to if x not in still])
noput = [{**r, "before": "not known", "after": f"{n}"} for n, r in enumerate({"why": e["why"], "id": e["id"], "at": e["when"]} for e in reversed(a))]
ca, to = trace(noput, "mail/311"); res["H2"]["A, mail/311"] = dict(caused=[(r["id"], r["at"]) for r in ca], extra=[(r["id"], r["at"]) for r in ca if (r["id"], r["at"]) not in TRUE["mail/311"][0]], touched=to)

# H3 and altered records
bad = lambda rs: [i for i, v in check(rs, now).items() if v != "ok"]
res["H3"] = dict(untouched_log_all_ok=not bad(rb), removed_noticed=sum(bool(bad(rb[:n] + rb[n + 1:])) for n in range(len(rb))), of=len(rb), altered_noticed={k: sum(bool(bad(rb[:n] + [{**r, k: x}] + rb[n + 1:])) for n, r in enumerate(rb)) for k, x in [("by", "human:someone.else"), ("how", "typed"), ("why", ["policy/99"])]})

# H4: two writers
res["H4"] = {}
def two(kind, union, days):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d); git(d, "init", "-q", "-b", "main"); base, x, y = W[:-2], {**W[-2]}, {**W[-1]}
        x["at"], y["at"] = f"2026-12-29T09:00:00Z", f"2026-12-{29 if days == 'same day' else 30}T10:00:00Z"
        def save(cs):
            if kind == "C": (p / "changes").mkdir(exist_ok=True); [(p / "changes" / (C(c)[0] + ".md")).write_text(C(c)[1]) for c in cs]
            else: (p / "log.md").write_text(log(cs, dict(A=A, B=B)[kind]))
        save(base); (p / ".gitattributes").write_text("log.md merge=union\n" if union else ""); git(d, "add", "-A"); git(d, "commit", "-qm", "base")
        for br, c in (("one", x), ("two", y)): git(d, "checkout", "-q", "-b", br, "main"); save(base + [c]); git(d, "add", "-A"); git(d, "commit", "-qm", br)
        ok = git(d, "merge", "-q", "--no-edit", "one").returncode == 0
        if kind == "C": kept = len(list((p / "changes").glob("*.md")))
        else: t = (p / "log.md").read_text(); kept = len(read(t)) if kind == "B" else len(read_a(t))
        return dict(clean=ok, kept=kept, of=len(W))
for kind, union in (("A", False), ("B", False), ("B", True), ("C", False)):
    for days in ("same day", "different days"): res["H4"][f"{kind}{', union' if union else ''}, {days}"] = two(kind, union, days)

n = len(W); size = lambda s: len(s.encode()); res["bytes a change"] = {"A": round(size(logA) / n), "B": round(size(logB) / n), "C": round(sum(size(C(c)[1]) for c in W) / n), "average note": round(sum(size(c["file"]) for c in W) / n)}
(here / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n"); print(json.dumps(res, indent=1, ensure_ascii=False))
ent = lambda i, f: "\n".join(f(c) for c in reversed(W) if c["id"] == i)
def dated(i): return "\n".join(f"## {c['at'][:10]}\n{A(c)}" for c in reversed(W) if c["id"] == i)
def datedb(i): return "\n".join(f"## {c['at'][:10]}\n{B(c)}" for c in reversed(W) if c["id"] == i)
(here / "questions.json").write_text(json.dumps([dict(type=q["type"], id=q["id"], day=q["day"], ask=q["ask"], answer=q["answer"], A=dated(q["id"]), B=datedb(q["id"]), C=ent(q["id"], lambda c: C(c)[1])) for q in Q], indent=1, ensure_ascii=False) + "\n")
pick = [c for c in W if c["before"]]; R.shuffle(pick)
(here / "writing.json").write_text(json.dumps([dict(id=c["id"], at=c["at"], by=c["by"], how=c["how"], why=c["why"], old=next(p["text"] for p in W if p["after"] == c["before"] and p["id"] == c["id"]), new=c["text"]) for c in pick[:16]], indent=1, ensure_ascii=False) + "\n")
