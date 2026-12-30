"""The released tools/ai-xf-schema.py against E17b's 127 cases, and against its loader's warnings on the hand-written bundles.
Usage: uv run --with pyyaml python3 agree_schema.py
Needs bun, with `bun install` run in ../e17b-schema and ../e13-canonical. The loader also warns about `stale_after`, a standard
field that the validator covers and a schema does not, so that warning is left out."""
import importlib.util, json, re, subprocess, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parents[1] / "e17b-schema"; spec = importlib.util.spec_from_file_location("schema", HERE.parent.parent / "tools/ai-xf-schema.py")
s = importlib.util.module_from_spec(spec); sys.modules["schema"] = s; spec.loader.exec_module(s)
cases = json.loads((HERE / "cases.json").read_text()); bad = 0
for c in cases:
    r = s.split([*c["fields"], *c.get("shared", [])], s.canon.parse(f"---\n{c['yaml']}---\n")[0])
    got = dict(columns=r["columns"], overflow=s.overflow_text(r["overflow"]), units=r["units"], warning=bool(r["warnings"]))
    if json.dumps(got, sort_keys=True).replace(".0,", ",") != json.dumps(c["expected"], sort_keys=True).replace(".0,", ",") and got != c["expected"]: bad += 1; print(c["id"], got, c["expected"])
print(f"{len(cases) - bad} of {len(cases)} cases agree")
code = 'import {readTree,toStore} from "./src/bundle"; console.log(JSON.stringify(toStore(readTree(Bun.argv[1]!)).warnings))'
for d in ("holdout/a/v1", "holdout/a/v2", "holdout/d"):
    loader = json.loads(subprocess.run(["bun", "-e", code, d], cwd=HERE, check=True, capture_output=True, text=True).stdout)
    loader = [x for x in loader if ": stale_after is not" not in x]
    root = HERE / d; fed = root / "federation.ai-xf.yaml"; mine = []
    for m in root.rglob("manifest.ai-xf.yaml"):
        mine += [(m.parent.relative_to(root) / f, w) for f, w in s.check(m.parent, fed if fed.exists() else None) if "vocabulary" not in f]
    extra = [x for x in mine if re.search(r"starts at|ends at|links, and at most", x[1])]
    a = Counter((x.split(": ")[0].split(" links[")[0]) for x in loader); b = Counter(str(f) for f, w in mine if (f, w) not in extra)
    print(d, "loader", sum(a.values()), "tool", sum(b.values()), "same files and counts:", a == b, "| link rules, which the loader leaves out:", len(extra))
    if a != b: bad += 1; print("  only loader", a - b, "only tool", b - a)
sys.exit(bad > 0)
