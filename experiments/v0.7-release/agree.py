"""Do the released tools still give the answers that E20 and E21 were tested with?
Usage: python3 agree.py [count] [seed]     (4,000 cases of each kind by default; needs PyYAML for the text hash)"""
import importlib.util, json, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; TOOLS = EXP.parent / "tools"
count, seed = (sys.argv[1:] + ["4000", "70"][len(sys.argv) - 1:])[:2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
val, log = load("val", TOOLS / "ai-xf-validate.py"), load("log", TOOLS / "ai-xf-log.py")
work = Path(tempfile.mkdtemp())
def cases(exp):
    a, b = work / f"{exp}-in.json", work / f"{exp}-out.json"
    subprocess.run([sys.executable, "make_random.py", count, str(a), str(b), seed], cwd=EXP / exp, check=True, stdout=subprocess.DEVNULL)
    return a, json.loads(a.read_text()), json.loads(b.read_text())

path, bundles, want = cases("e20-memory"); got = []
for b in bundles:
    n = b["notes"]; alias = {str(a): i for i, fm in n.items() for a in fm.get("aliases", [])}
    rep = val.basis_report(n, lambda k, to: to if to in n else alias.get(to), datetime.fromisoformat(b["now"].replace("Z", "+00:00")))
    got.append({i: dict(tier=r["tier"], again=bool(r["again"])) for i, r in rep.items()})
blind = json.loads(subprocess.run(["ruby", str(EXP / "e20-memory/blind-builds/second.rb"), str(path)], check=True, capture_output=True, text=True).stdout)
print("trust with basis: differs from E20's code in", sum(a != b for a, b in zip(want, got)), "and from the blind build in", sum(a != b for a, b in zip(blind, got)), "of", len(want))

path, logs, want = cases("e21-change-record"); got = []
for c in logs:
    rs, _ = log.read(c["log"]); caused, touched = log.trace(rs, c["cause"])
    got.append(dict(records=len(rs), check=log.check(rs, c["now"]), caused=[[r["id"], r["at"]] for r in caused], touched=touched))
blind = json.loads(subprocess.run(["bun", str(EXP / "e21-change-record/blind-builds/second.ts"), str(path)], check=True, capture_output=True, text=True).stdout)
print("change records:   differs from E21's code in", sum(a != b for a, b in zip(want, got)), "and from the blind build in", sum(a != b for a, b in zip(blind, got)), "of", len(want))

canon = log.tool("ai-xf-canon"); sys.path.insert(0, str(EXP / "e21-change-record")); import world
w = world.world(); print("text hash:        differs from E21's in", sum(canon.text_hash(c["file"]) != c["after"] for c in w), "of", len(w))
