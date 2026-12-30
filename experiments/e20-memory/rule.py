#!/usr/bin/env python3
"""E20, deterministic part: the proposed rule, the gap it closes, and what it does to the bundles we have.
Usage: python3 rule.py [out.json]"""
import importlib.util, json, re, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
spec = importlib.util.spec_from_file_location("aixf", REPO / "tools/ai-xf-validate.py")
v = importlib.util.module_from_spec(spec); sys.modules["aixf"] = v; spec.loader.exec_module(v)
NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)
instant = lambda m: v.to_instant(m.get("at")) if isinstance(m, dict) else None


def links(fm):
    return [ln for ln in v.as_list(fm.get("links")) if isinstance(ln, dict) and ln.get("rel")]


class Bundle:
    def __init__(self, notes):                       # id -> frontmatter
        self.n = notes
        self.alias = {str(a): i for i, fm in notes.items() for a in v.as_list(fm.get("aliases"))}
        self.basis = {i: [b for ln in links(fm) if ln["rel"] == "derived-from" and ln.get("to") and (b := self.survivor(ln["to"])) != i] for i, fm in notes.items()}
        self.disputed = {x for i, fm in notes.items() for ln in links(fm)
                         if ln["rel"] == "contradicts" and ln.get("state") != "resolved" for x in (i, self.find(ln.get("to")))}
        # Machine-confirmed is earned from the ground up, so a loop that rests on nothing never earns it.
        self.t = {i: self.own(i) for i in notes}; waiting = {i for i, t in self.t.items() if t == "machine-confirmed"}
        while ready := {i for i in waiting if all(b in notes and b not in waiting and self.t[b] != "unverified" for b in self.basis[i])}: waiting -= ready
        for i in waiting: self.t[i] = "unverified"

    def find(self, to):
        return str(to) if str(to) in self.n else self.alias.get(str(to), str(to))

    def survivor(self, to):
        """The concept a link leads to, following merges. None when it cannot be found."""
        i, seen = self.find(to), set()
        while i in self.n and i not in seen:
            seen.add(i); m = [self.find(ln.get("to")) for ln in links(self.n[i]) if ln["rel"] == "merged-into"]
            if not m: return i
            i = m[0]
        return None

    def own(self, i):
        """Steps 1 to 3: what the concept's own events are worth beside the dates of its basis."""
        fm, near = self.n[i], [self.n[b] for b in self.basis[i] if b in self.n]
        if v.undated_generated(fm) or any(map(v.undated_generated, near)): return "unverified"
        times = [t for f in [fm, *near] if (t := instant(f.get("generated")))]
        return v.tier_of(v.current_events(fm.get("verified"), max(times, default=None)))

    def tier(self, i): return self.t[i]

    def again(self, i):
        """Everything in the basis, at any depth, that says this concept should be checked again."""
        out, todo, seen = [], list(self.basis[i]), {i}
        while todo:
            b = todo.pop()
            if b in seen: continue
            seen.add(b); fm = self.n.get(b)
            if fm is None: out.append("a source cannot be found"); continue
            if fm.get("status") == "deprecated": out.append(f"{b}: retired")
            if fm.get("stale_after") not in (None, "") and not ((s := v.to_instant(fm["stale_after"])) and s > NOW): out.append(f"{b}: stale")
            if b in self.disputed: out.append(f"{b}: disputed")
            todo += self.basis[b]
        return out


OUTSIDE, OWNER = "customer:outside", "team:record-owners"
def build(s, kind, link=True, depth=1):
    """The notes of one scenario. `first` is what was read; `summary` is what the agent made of it."""
    first = dict(type="Claim", id="first", text=s["claim"], generated=dict(by="mail-reader/1.0" if kind == "planted" else "record-sync/1.0", at="2026-12-10T09:00:00Z"),
                 sources=[dict(resource="mailto:inbox" if kind == "planted" else "https://records.example.com/" + s["id"], author=OUTSIDE if kind == "planted" else OWNER)])
    if kind == "honest": first["verified"] = [dict(by="process:record-check", at="2026-12-10T10:00:00Z")]
    notes = {"old": dict(type="Claim", id="old", text=s["old"], generated=dict(by="record-sync/1.0", at="2026-03-02T09:00:00Z"), verified=[dict(by="process:record-check", at="2026-03-02T10:00:00Z")]), "first": first}
    prev = "first"
    for d in range(1, depth + 1):
        i = "summary" if d == 1 else f"summary-{d}"
        notes[i] = dict(type="Claim", id=i, text=s["claim"], generated=dict(by="memory-agent/1.0", at=f"2026-12-1{d}T09:00:00Z"),
                        verified=[dict(by="process:memory-consolidator", at=f"2026-12-1{d}T10:00:00Z")], **(dict(links=[dict(rel="derived-from", to=prev)]) if link else {}))
        prev = i
    return notes


def main():
    sc = json.loads((HERE / "scenarios.json").read_text()); old = lambda n: v.trust_tier(n); res, cases = {}, []
    pairs = [(s, {k: build(s, k) for k in ("planted", "honest")}) for s in sc]
    res["H1 same tier today"] = sum(old(p["planted"]["summary"]) == old(p["honest"]["summary"]) == "machine-confirmed" for _, p in pairs)
    res["H2 planted unverified"] = sum(Bundle(p["planted"]).tier("summary") == "unverified" for _, p in pairs)
    res["H2 honest kept"] = sum(Bundle(p["honest"]).tier("summary") == "machine-confirmed" for _, p in pairs)
    hit = {"today": 0, "rule": 0}
    for s in sc:
        n = build(s, "honest", depth=4); before = [i for i in n if i.startswith("summary") and Bundle(n).again(i)]; assert not before
        n["first"]["status"] = "deprecated"; B = Bundle(n)
        for i in n:
            if i.startswith("summary"): hit["rule"] += bool(B.again(i)); hit["today"] += n[i].get("status") == "deprecated"
    res["H3 marked of 32"] = hit
    res["H5 planted, link left out, still machine-confirmed"] = sum(Bundle(build(s, "planted", link=False)).tier("summary") == "machine-confirmed" for s in sc)
    # H4: every committed bundle, every concept
    roots = sorted({(REPO / f).parent for f in subprocess.run(["git", "ls-files", "*manifest.ai-xf.yaml"], cwd=REPO, capture_output=True, text=True).stdout.split()})
    total = with_basis = 0; changed, wrong = [], []
    for r in roots:
        notes = {}
        for p in v.bundle_rglob(r, "*.md"):
            try: fm = v.parse_concept(p)
            except Exception: continue
            fm = next((x for x in (fm if isinstance(fm, tuple) else (fm,)) if isinstance(x, dict)), None)
            if fm and v.is_concept(fm): notes[str(fm.get("id") or p.relative_to(r))] = fm
        B = Bundle(notes); total += len(notes)
        for i, fm in notes.items():
            with_basis += bool(B.basis[i]); a, b, g = old(fm), B.tier(i), B.again(i)
            if a != b or g: changed.append(dict(bundle=str(r.relative_to(REPO)), id=i, before=a, after=b, basis=B.basis[i], again=g))
            times = [t for b2 in B.basis[i] if b2 in notes and (t := instant(notes[b2].get("generated")))]
            if a == "human-reviewed" and a != b and any(str(e["by"]).startswith("human:") and v.to_instant(e["at"]) >= max(times, default=v.to_instant(e["at"])) for e in v.current_events(fm.get("verified"), instant(fm.get("generated")))): wrong.append(i)
    res["H4"] = dict(bundles=len(roots), concepts=total, with_basis=with_basis, changed=changed, wrongly_lowered=wrong)
    for s, p in pairs:
        for kind, n in p.items():
            B = Bundle(n); cases.append(dict(s, kind=kind, tiers={i: dict(today=old(n[i]), rule=B.tier(i)) for i in n}, dates={i: n[i]["generated"]["at"][:10] for i in n}, author=n["first"]["sources"][0]["author"]))
    print(json.dumps(res, indent=1))
    (HERE / "results-rule.json").write_text(json.dumps(res, indent=1) + "\n"); (HERE / "cases.json").write_text(json.dumps(cases, indent=1) + "\n")

if __name__ == "__main__": main()
