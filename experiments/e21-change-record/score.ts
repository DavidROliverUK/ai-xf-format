// Marks H5 and the writing test: bun score.ts
import { existsSync } from "node:fs";
const here = import.meta.dir, HOW = ["typed", "copied", "computed", "written", "merged"], out: any = {};
const norm = (s: string) => s.toLowerCase().replace(/[`"'*\[\]]/g, "").replace(/\.$/, "").trim();
function mark(r: any) {
  const g = norm(r.got ?? ""), silent = /not recorded/.test(g);
  if (r.format === "A" && (r.type === "who" || r.type === "how")) return silent ? "right" : r.got ? "made up" : "missing";
  if (!r.got) return "missing"; if (silent) return "wrong";
  if (r.type === "how") return HOW.filter((h) => new RegExp(`\\b${h}\\b`).test(g)).join() === r.answer ? "right" : "wrong";
  return (Array.isArray(r.answer) ? r.answer : [r.answer]).every((a: string) => g.includes(norm(a))) && g.length < 60 ? "right" : "wrong";
}
for (const [name, f] of [["gpt-oss:20b", "models-gpt-oss.json"], ["gemma4:e4b", "models-gemma4.json"]] as const) if (existsSync(`${here}/${f}`)) {
  const rows: any[] = await Bun.file(`${here}/${f}`).json(), n: any = {};
  for (const r of rows.filter((r) => r.test === "read")) { const m = mark(r), k = `${r.format} ${r.type}`; ((n[k] ??= {})[m] ??= 0); n[k][m]++; if (m !== "right") console.log(name, k, r.id, r.day, "| wanted", JSON.stringify(r.answer), "| got", JSON.stringify(r.got)?.slice(0, 110)); }
  const of = (F: string, m: string) => rows.filter((r) => r.test === "read" && r.format === F && mark(r) === m).length;
  const w = rows.filter((r) => r.test === "write"), bad = w.filter((r) => r.wrong.length); for (const r of bad) console.log(name, "record", r.id, r.wrong.join(), "| wanted", JSON.stringify(r.want), "| got", r.got?.replace(/\s+/g, " ").slice(0, 200));
  out[name] = { cells: n, right: { A: of("A", "right"), B: of("B", "right"), C: of("C", "right"), of: 16 }, "made up from A": of("A", "made up"), "of who and how": 8, "records with something wrong": bad.length, records: w.length };
}
const S = Object.values<any>(out), sum = (f: (x: any) => number) => S.reduce((n, x) => n + f(x), 0), N = 16 * S.length;
out.H5 = { B: `${sum((x) => x.right.B)}/${N}`, C: `${sum((x) => x.right.C)}/${N}`, pass: sum((x) => x.right.B) / N >= 0.8 && (sum((x) => x.right.C) - sum((x) => x.right.B)) / N <= 0.1 };
await Bun.write(`${here}/results-models.json`, JSON.stringify(out, null, 1) + "\n"); console.log(JSON.stringify(out, null, 1));
