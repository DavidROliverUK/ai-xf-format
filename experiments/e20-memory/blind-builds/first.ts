// Trust does not rise through derivation (PROPOSED-RULE.md, over SPEC §7.1).
// Usage: bun rule.ts <bundles.json>

type Tier = "unverified" | "machine-confirmed" | "human-reviewed";
const RANK: Tier[] = ["unverified", "machine-confirmed", "human-reviewed"];

type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => typeof v === "object" && v !== null && !Array.isArray(v);
// SPEC §11.1: null, "" and [] are absent; a single item is a list of one.
const absent = (v: unknown) => v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);
const list = (v: unknown): unknown[] => (absent(v) ? [] : Array.isArray(v) ? v : [v]);

/** Nanoseconds since the epoch, or null if not a timestamp. `naive` allows a missing offset (read as UTC). */
function instant(v: unknown, naive: boolean): bigint | null {
  if (typeof v !== "string") return null;
  const m = /^(\d{4})-(\d\d)-(\d\d)(?:[Tt ](\d\d):(\d\d):(\d\d)(?:\.(\d+))?([Zz]|[+-]\d\d:\d\d)?)?$/.exec(v);
  if (!m) return null;
  const [, y, mo, d, h = "0", mi = "0", s = "0", frac = "", off] = m;
  if (m[4] !== undefined && off === undefined && !naive) return null;
  const date = new Date(0);
  date.setUTCFullYear(+y, +mo - 1, +d);
  if (date.getUTCMonth() !== +mo - 1 || date.getUTCDate() !== +d) return null;
  if (+h > 23 || +mi > 59 || +s > 60) return null;
  let secs = date.getTime() / 1000 + +h * 3600 + +mi * 60 + +s;
  if (off && off.toUpperCase() !== "Z") {
    const oh = +off.slice(1, 3), om = +off.slice(4);
    if (oh > 23 || om > 59) return null;
    secs -= (off[0] === "-" ? -1 : 1) * (oh * 3600 + om * 60);
  }
  return BigInt(secs) * 1_000_000_000n + BigInt((frac + "000000000").slice(0, 9));
}

/** undefined: no `generated`; null: generated, but the time is unknown; else the time. */
function lastChange(fm: Obj): bigint | null | undefined {
  if (!absent(fm.generated)) {
    const g = fm.generated;
    return instant(isObj(g) ? g.at : undefined, true);
  }
  if (!absent(fm.timestamp)) return instant(fm.timestamp, true); // §7.3
  return undefined;
}

interface Event { human: boolean; at: bigint | null; dated: boolean }

function events(fm: Obj): Event[] {
  const out: Event[] = [];
  for (const e of list(fm.verified)) {
    if (!isObj(e) || typeof e.by !== "string" || e.by === "" || absent(e.at)) continue;
    const at = instant(e.at, true);
    if (at === null) continue; // unparseable time: ignored, like a missing one
    out.push({ human: /^human:./.test(e.by), at, dated: true });
  }
  // §7.3 v0.1 keys, read only when there is no `verified`.
  if (absent(fm.verified) && isObj(fm.provenance)) {
    const p = fm.provenance;
    const at = instant(p.reviewed, true);
    if (at !== null) out.push({ human: false, at, dated: true });
    else if (p.verified === true || p.verified === "true") out.push({ human: false, at: null, dated: false });
  }
  return out;
}

interface Node {
  id: string;
  fm: Obj;
  basis: number[];     // resolved targets
  missing: boolean;    // some basis target cannot be found
  change: bigint | null | undefined;
  bad: boolean;        // as a basis concept, makes its dependants "check again"
}

function links(fm: Obj): Obj[] {
  return list(fm.links).filter(isObj);
}

/** Iterative Tarjan. Components come out with everything they depend on first. */
function components(nodes: Node[]): number[][] {
  const n = nodes.length;
  const index = new Array<number>(n).fill(-1), low = new Array<number>(n).fill(0);
  const on = new Array<boolean>(n).fill(false);
  const stack: number[] = [], out: number[][] = [];
  let next = 0;
  for (let root = 0; root < n; root++) {
    if (index[root] !== -1) continue;
    const work: [number, number][] = [[root, 0]];
    while (work.length) {
      const frame = work[work.length - 1];
      const [v, i] = frame;
      if (i === 0 && index[v] === -1) {
        index[v] = low[v] = next++;
        stack.push(v); on[v] = true;
      }
      if (i < nodes[v].basis.length) {
        frame[1]++;
        const w = nodes[v].basis[i];
        if (index[w] === -1) work.push([w, 0]);
        else if (on[w]) low[v] = Math.min(low[v], index[w]);
        continue;
      }
      work.pop();
      if (work.length) {
        const u = work[work.length - 1][0];
        low[u] = Math.min(low[u], low[v]);
      }
      if (low[v] === index[v]) {
        const comp: number[] = [];
        let w: number;
        do { w = stack.pop()!; on[w] = false; comp.push(w); } while (w !== v);
        out.push(comp);
      }
    }
  }
  return out;
}

function evaluate(bundle: { now: string; notes: Record<string, Obj | null> }) {
  const now = instant(bundle.now, true);
  if (now === null) throw new Error(`invalid "now": ${bundle.now}`);
  const entries = Object.entries(bundle.notes ?? {});

  const ids = new Map<string, number>(), aliases = new Map<string, number>();
  entries.forEach(([id], i) => ids.set(id, i));
  entries.forEach(([, fm], i) => {
    for (const a of list(fm?.aliases)) if (typeof a === "string") aliases.set(a, i);
  });
  const resolve = (to: unknown): number | undefined =>
    typeof to === "string" ? ids.get(to) ?? aliases.get(to) : undefined;

  const nodes: Node[] = entries.map(([id, raw]) => {
    const fm: Obj = raw ?? {};
    const basis = new Set<number>();
    let missing = false;
    for (const l of links(fm)) {
      if (l.rel !== "derived-from" && l.rel !== "imported") continue;
      const t = resolve(l.to);
      if (t === undefined) missing = true;
      else basis.add(t);
    }
    return { id, fm, basis: [...basis], missing, change: lastChange(fm), bad: false };
  });

  nodes.forEach((node, i) => {
    const { fm } = node;
    const merged = links(fm).some(l => l.rel === "merged-into" && !absent(l.to) && resolve(l.to) !== i);
    if (fm.status === "deprecated" && !merged) node.bad = true;
    if (!absent(fm.stale_after)) {
      const s = instant(fm.stale_after, false);
      if (s === null || now >= s) node.bad = true; // unparseable is never fresh
    } else if (isObj(fm.provenance) && fm.provenance.freshness === "stale") node.bad = true;
    for (const l of links(fm)) {
      if (l.rel !== "contradicts" || l.state === "resolved") continue;
      node.bad = true;
      const t = resolve(l.to);
      if (t !== undefined) nodes[t].bad = true;
    }
  });

  const comps = components(nodes);
  const compOf = new Array<number>(nodes.length);
  comps.forEach((c, k) => c.forEach(v => (compOf[v] = k)));

  const tier = new Array<number>(nodes.length).fill(0);
  const again = new Array<boolean>(nodes.length).fill(false);
  const tainted: boolean[] = []; // component is, or reaches, something bad or missing

  comps.forEach((comp, k) => {
    const cyclic = comp.length > 1 || nodes[comp[0]].basis.includes(comp[0]);
    const below = comp.some(v => nodes[v].basis.some(w => compOf[w] !== k && tainted[compOf[w]]));
    const inside = comp.some(v => nodes[v].missing || nodes[v].bad);
    tainted[k] = below || inside;

    for (const v of comp) {
      const node = nodes[v];
      // "check again": something at depth >= 1 is bad or missing.
      again[v] = node.missing || below || (cyclic && inside);

      // Own tier: §7.1 currency, then rule 1 (basis changes).
      const own = node.change;
      let current = own === null ? [] : events(node.fm).filter(e => own === undefined || (e.dated && e.at! >= own));
      for (const w of node.basis) {
        const c = nodes[w].change;
        if (c === undefined) continue;
        current = c === null ? [] : current.filter(e => e.dated && e.at! >= c);
      }
      if (current.some(e => e.human)) { tier[v] = 2; continue; }
      let t = current.length ? 1 : 0;
      if (node.missing) t = 0;
      for (const w of node.basis) t = Math.min(t, compOf[w] === k ? 0 : tier[w]);
      tier[v] = t;
    }
  });

  return Object.fromEntries(nodes.map((n, i) => [n.id, { tier: RANK[tier[i]], again: again[i] }]));
}

const path = process.argv[2];
if (!path) {
  console.error("usage: bun rule.ts <bundles.json>");
  process.exit(2);
}
const bundles = await Bun.file(path).json();
process.stdout.write(JSON.stringify(bundles.map(evaluate)) + "\n");
