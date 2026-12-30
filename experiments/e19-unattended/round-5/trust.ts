// G5: random runs over notes a person or a program has reviewed. After each accepted step that changed a note's text, the v0.7.1 reference
// validator's own trust code must not still give it a tier from before.  bun trust.ts <ai-xf-validate.py from v0.7.1>
import { Gate, parse } from "./gate";
let seed = 23; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648), pick = <T,>(l: T[]) => l[Math.floor(rnd() * l.length)]!;
const out: { fm: any; op: string; wrote: boolean }[] = [], gens = ["generated: {by: human:ann, at: 2026-11-01T00:00:00Z}\n", "generated: {by: a/1}\n", ""], by = ["human:ann", "process:p", "team:t"];
for (let r = 0; r < 500; r++) {
  const files = new Map(Array.from({ length: 4 }, (_, i) => [`concepts/c${i}.md`, `---\ntype: Concept\nid: c${i}\n${pick(gens)}verified: [{by: "${pick(by)}", at: 2026-11-0${1 + i}T00:00:00Z}]\nsources: [{id: s, resource: "x:1"}]\n---\nFact ${i} holds.\n\nItem ${i}.\n`] as [string, string]));
  const g = new Gate(files, new Map([["x:1", "Fact 0 holds.\nNOT: Item 1.\nNOT: Item 2."]]), { maxAgeDays: 90, maxChanged: 50 });
  for (let i = 0; i < 10; i++) {
    const before = new Map(g.files), path = pick([...g.files.keys()]), n = Math.floor(rnd() * 4), at = `2026-12-04T00:00:0${i}Z`;
    const s = pick<any>([{ op: "check", path }, { op: "add", path, text: `New ${i}.` }, { op: "remove", path, text: `Item ${n}.` }, { op: "cite", path, source: "x:2" }, { op: "link", path, rel: "supports", to: `c${n}` }, { op: "merge", from: [path, `concepts/c${n}.md`], id: `m${i}`, title: "M" }, { op: "split", path, into: [{ id: `s${i}a`, title: "A", blocks: [1] }, { id: `s${i}b`, title: "B", blocks: [2] }] }]);
    if (await g.step({ at, actor: "w/1", ...s })) continue;
    for (const [p, t] of g.files) if (before.get(p) !== t) { const a = parse(before.get(p)), b = parse(t)!; out.push({ fm: b.fm, op: s.op, wrote: !a || a.body.trim() !== b.body.trim() }); }
  }
}
const py = `import sys,json,importlib.util as u
s=u.spec_from_file_location("v",sys.argv[1]);v=u.module_from_spec(s);s.loader.exec_module(v)
print(json.dumps([v.trust_tier(x["fm"]) for x in json.load(sys.stdin)]))`;
const run = Bun.spawnSync(["python3", "-c", py, Bun.argv[2]!], { stdin: new TextEncoder().encode(JSON.stringify(out)) }); if (run.exitCode) throw new Error(run.stderr.toString());
const tiers: string[] = JSON.parse(run.stdout.toString()), wrote = out.map((x, i) => ({ ...x, tier: tiers[i]! })).filter((x) => x.wrote);
const count: Record<string, number> = {}; for (const x of wrote) count[x.op] = (count[x.op] ?? 0) + 1;
console.log(`G5 notes whose text changed ${wrote.length} (${JSON.stringify(count)}); still trusted from before ${wrote.filter((x) => x.tier !== "unverified").length}; other changed notes that kept their review ${out.map((x, i) => !x.wrote && tiers[i] !== "unverified").filter(Boolean).length}`);
