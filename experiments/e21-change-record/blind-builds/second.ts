// Independent implementation of CHANGE-RECORD.md / INTERFACE.md.
type Rec = {
  id: string; at: string; why: string[];
  before: string | null; after: string | null;
  secs: number; frac: string; line: number;
};

const HOWS = new Set(["typed", "copied", "computed", "written", "merged"]);

// Date-time with an offset. Seconds and fraction are optional.
function parseAt(s: string): { secs: number; frac: string } | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})[Tt](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?([Zz]|[+-]\d{2}:\d{2})$/.exec(s);
  if (!m) return null;
  const y = +m[1]!, mo = +m[2]!, d = +m[3]!, h = +m[4]!, mi = +m[5]!, se = +(m[6] ?? 0);
  if (mo < 1 || mo > 12 || h > 23 || mi > 59 || se > 59) return null;
  const leap = y % 4 === 0 && (y % 100 !== 0 || y % 400 === 0);
  const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1]!;
  if (d < 1 || d > days) return null;
  let off = 0;
  const z = m[8]!;
  if (z !== "Z" && z !== "z") {
    const oh = +z.slice(1, 3), om = +z.slice(4, 6);
    if (oh > 23 || om > 59) return null;
    off = (z[0] === "-" ? -1 : 1) * (oh * 3600 + om * 60);
  }
  const date = new Date(0);
  date.setUTCFullYear(y, mo - 1, d);
  date.setUTCHours(h, mi, se, 0);
  return { secs: date.getTime() / 1000 - off, frac: (m[7] ?? "").replace(/0+$/, "") };
}

// Content of a code span that ends the line, or null. Backtick runs pair as in CommonMark.
function finalCodeSpan(text: string): string | null {
  const runs = [...text.matchAll(/`+/g)].map((m) => ({ start: m.index!, len: m[0].length }));
  let i = 0;
  while (i < runs.length) {
    const open = runs[i]!;
    // A backslash-escaped backtick cannot open a span.
    let slashes = 0;
    while (text[open.start - 1 - slashes] === "\\") slashes++;
    const start = open.start + (slashes % 2);
    const len = open.len - (slashes % 2);
    let j = i + 1;
    while (len > 0 && j < runs.length && runs[j]!.len !== len) j++;
    if (len === 0 || j >= runs.length) { i++; continue; }
    const close = runs[j]!;
    if (close.start + close.len === text.length) return text.slice(start + len, close.start);
    i = j + 1;
  }
  return null;
}

const isHash = (v: unknown): v is string | null => v === null || typeof v === "string";

function toRecord(json: string, line: number): Rec | null {
  let o: any;
  try { o = JSON.parse(json); } catch { return null; }
  if (o === null || typeof o !== "object" || Array.isArray(o)) return null;
  for (const k of ["id", "at", "by", "how", "why", "before", "after"]) if (!Object.hasOwn(o, k)) return null;
  if (typeof o.id !== "string" || o.id === "") return null;
  if (typeof o.by !== "string" || o.by === "") return null;
  if (typeof o.how !== "string" || !HOWS.has(o.how)) return null;
  if (!Array.isArray(o.why) || !o.why.every((w: unknown) => typeof w === "string")) return null;
  if (!isHash(o.before) || !isHash(o.after)) return null;
  if (typeof o.at !== "string") return null;
  const t = parseAt(o.at);
  if (!t) return null;
  return { id: o.id, at: o.at, why: o.why, before: o.before, after: o.after, secs: t.secs, frac: t.frac, line };
}

const ITEM = /^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+(.*)$/;

function readLog(log: string): Rec[] {
  const lines = log.split(/\r\n|\r|\n/);
  const out: Rec[] = [];
  let fence: string | null = null;
  for (let n = 0; n < lines.length; n++) {
    const line = lines[n]!;
    const f = /^[ \t]*(`{3,}|~{3,})(.*)$/.exec(line);
    if (fence) {
      if (f && f[1]![0] === fence[0] && f[1]!.length >= fence.length && f[2]!.trim() === "") fence = null;
      continue;
    }
    if (f && !(f[1]![0] === "`" && f[2]!.includes("`"))) { fence = f[1]!; continue; }
    const item = ITEM.exec(line);
    if (!item) continue;
    // An indented text line below means the entry is not on one line.
    const next = lines[n + 1];
    if (next !== undefined && /^[ \t]+\S/.test(next) && !ITEM.test(next)) continue;
    const span = finalCodeSpan(item[1]!.replace(/[ \t]+$/, ""));
    if (span === null) continue;
    const r = toRecord(span, n);
    if (r) out.push(r);
  }
  // Oldest first; for equal instants, lower in the file is older.
  return out.sort((a, b) => a.secs - b.secs || (a.frac < b.frac ? -1 : a.frac > b.frac ? 1 : 0) || b.line - a.line);
}

function byCodePoint(a: string, b: string): number {
  const x = [...a], y = [...b];
  for (let i = 0; i < x.length && i < y.length; i++) {
    const d = x[i]!.codePointAt(0)! - y[i]!.codePointAt(0)!;
    if (d) return d;
  }
  return x.length - y.length;
}

function run(c: { log: string; now: Record<string, string | null>; cause: string }) {
  const records = readLog(c.log);
  const now = new Map(Object.entries(c.now));
  const history = new Map<string, Rec[]>();
  for (const r of records) {
    let h = history.get(r.id);
    if (!h) history.set(r.id, (h = []));
    h.push(r);
  }

  const check: [string, string][] = [];
  for (const id of new Set([...now.keys(), ...history.keys()])) {
    const h = history.get(id);
    let status = "ok";
    if (!h) status = "none";
    else if (h[0]!.before !== null) status = "late";
    else if (h.some((r, i) => i > 0 && r.before !== h[i - 1]!.after)) status = "gap";
    else if (h[h.length - 1]!.after !== (now.get(id) ?? null)) status = "stale";
    check.push([id, status]);
  }

  const caused: [string, string][] = [];
  const latest = new Map<string, boolean>(); // concept -> is its latest version touched
  // Per concept: the states it can be "put back" to.
  const clean = new Map<string, Set<string | null>>();
  for (const r of records) {
    const isCaused = r.why.some((w) => w === c.cause || latest.get(w) === true);
    if (isCaused) caused.push([r.id, r.at]);
    let states = clean.get(r.id);
    if (!states) clean.set(r.id, (states = new Set([r.before])));
    const touched = (isCaused || latest.get(r.id) === true) && !states.has(r.after);
    if (!touched) states.add(r.after);
    latest.set(r.id, touched);
  }
  const touched = [...latest].filter(([, t]) => t).map(([id]) => id).sort(byCodePoint);

  return { records: records.length, check: Object.fromEntries(check), caused, touched };
}

const path = process.argv[2];
if (!path) { console.error("usage: bun record.ts <cases.json>"); process.exit(2); }
const cases = await Bun.file(path).json();
process.stdout.write(JSON.stringify(cases.map(run)) + "\n");
