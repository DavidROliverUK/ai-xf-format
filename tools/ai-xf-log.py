#!/usr/bin/env python3
"""ai-xf-log: reads the change records in a bundle's root log.md (SPEC §10.2, v0.7; experiment E21).

    uv run --with pyyaml python3 tools/ai-xf-log.py check <bundle> [--json]           # does the log match the concepts?
    uv run --with pyyaml python3 tools/ai-xf-log.py trace <bundle> <cause> [--json]   # what did this source change?

`check` gives each concept one word: none, late, gap, stale or ok. It exits 1 on a gap, a stale
concept or a record it cannot read. `trace` lists the changes a cause led to, and the concepts that
may still carry it. Needs PyYAML, because the text hash needs the canonical form.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path


def tool(name: str):
    key = name.replace("-", "_")
    spec = importlib.util.spec_from_file_location(key, Path(__file__).resolve().parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


validator = tool("ai-xf-validate")
KEYS = ("id", "at", "by", "how", "why", "before", "after")
HOW = ("typed", "copied", "computed", "written", "merged")
ENTRY_RE = re.compile(r"\s*[-*] .*?`(\{.*\})`\s*")


def valid(r) -> bool:
    text = lambda x: isinstance(x, str) and x != ""
    return (isinstance(r, dict) and all(k in r for k in KEYS) and text(r["id"]) and text(r["by"])
            and text(r["at"]) and bool(validator.OFFSET_DT_RE.match(r["at"])) and validator.to_instant(r["at"]) is not None
            and r["how"] in HOW and isinstance(r["why"], list) and all(map(text, r["why"]))
            and all(r[k] is None or text(r[k]) for k in ("before", "after")))


def read(log: str) -> tuple[list[dict], list[int]]:
    """The records, oldest first, and the numbers of the lines that look like one and cannot be read."""
    found, unread = [], []
    for n, line in enumerate(log.splitlines(), 1):
        m = ENTRY_RE.fullmatch(line)
        if not m:
            continue
        try:
            r = json.loads(m[1])
        except ValueError:
            r = None
        if valid(r):
            found.append((validator.to_instant(r["at"]), -n, r))     # same instant: the lower one is older
        else:
            unread.append(n)
    return [r for _, _, r in sorted(found, key=lambda x: x[:2])], unread


def check(records: list[dict], now: dict[str, str]) -> dict[str, str]:
    """`now`: id -> text hash of each concept as it stands. The first word that fits is reported."""
    out = {}
    for i in sorted({*now, *(r["id"] for r in records)}):
        rs = [r for r in records if r["id"] == i]
        if not rs:
            out[i] = "none"
        elif rs[0]["before"] is not None:
            out[i] = "late"
        elif any(b["before"] != a["after"] for a, b in zip(rs, rs[1:])):
            out[i] = "gap"
        else:
            out[i] = "ok" if rs[-1]["after"] == now.get(i) else "stale"
    return out


def trace(records: list[dict], cause: str) -> tuple[list[dict], list[str]]:
    """The records a cause led to, and the concepts whose latest version is still touched by it."""
    touched, clean, caused = {}, {}, []
    for r in records:
        i = r["id"]
        clean.setdefault(i, {r["before"]})       # what it said, or that it did not exist, before its first record
        hit = cause in r["why"] or any(touched.get(w) for w in r["why"])
        if hit:
            caused.append(r)
        touched[i] = (hit or touched.get(i, False)) and r["after"] not in clean[i]
        if not touched[i]:
            clean[i].add(r["after"])
    return caused, sorted(i for i, t in touched.items() if t)


def text_hashes(bundle: Path) -> dict[str, str]:
    canon, out = tool("ai-xf-canon"), {}
    for p in sorted(validator.bundle_rglob(bundle, "*.md")):
        if p.name in validator.RESERVED_MD:
            continue
        fm = validator.parse_concept(p)[0]
        if validator.is_concept(fm) and fm.get("id"):
            out[str(fm["id"])] = canon.text_hash(p.read_text(encoding="utf-8"))
    return out


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv
    if len(args) != {"check": 2, "trace": 3}.get(args[0] if args else ""):
        print(__doc__, file=sys.stderr)
        return 2
    bundle = Path(args[1])
    log = bundle / "log.md"
    if not log.is_file():
        print(f"error: {bundle} has no root log.md", file=sys.stderr)
        return 2
    records, unread = read(log.read_text(encoding="utf-8"))
    for n in unread:
        print(f"warning: log.md line {n} ends in a record that cannot be read", file=sys.stderr)
    if args[0] == "trace":
        caused, touched = trace(records, args[2])
        if as_json:
            print(json.dumps({"caused": caused, "touched": touched}, indent=2, ensure_ascii=False))
        else:
            for r in caused:
                print(f"{r['at']}  {r['id']}  {r['how']} by {r['by']}  because of {', '.join(r['why'])}")
            print(f"{len(caused)} change(s); may still carry it: {', '.join(touched) or 'none'}")
        return 0
    result = check(records, text_hashes(bundle))
    if as_json:
        print(json.dumps({"records": len(records), "unreadable_lines": unread, "concepts": result}, indent=2, ensure_ascii=False))
    else:
        for i, word in result.items():
            print(f"{word:5}  {i}")
        print(f"{len(records)} record(s), {len(unread)} unreadable")
    return 1 if unread or {"gap", "stale"} & set(result.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
