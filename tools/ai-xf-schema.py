#!/usr/bin/env python3
"""ai-xf-schema: reads the fields a bundle declares in its vocabulary files, and says where its
concepts and links differ from them (SPEC §9.3 and Appendix E, v0.7.1; experiments E17 and E17b).

    uv run --with pyyaml python3 tools/ai-xf-schema.py check <bundle> [--federation <federation.ai-xf.yaml>] [--json]

A schema describes and never rejects, so everything found is a warning and the exit code is 0. It is
2 when the bundle or a vocabulary file cannot be read. Needs PyYAML, because a value's type is the
one YAML 1.2 gives it (Appendix D.1). It does not load a database: experiments/e17b-schema has
loaders for Postgres, Neo4j and DuckDB.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path


def tool(name: str):
    key = name.replace("-", "_")
    spec = importlib.util.spec_from_file_location(key, Path(__file__).resolve().parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


canon, validator = tool("ai-xf-canon"), tool("ai-xf-validate")
TYPES = {"string", "integer", "number", "decimal", "boolean", "date", "datetime", "map"}
MAX, I64 = 2**53 - 1, 2**63 - 1
# Keys that AI-XF and OKF define. A declaration that reuses one is ignored (Appendix E.1).
STANDARD = {"type", "id", "title", "description", "resource", "status", "superseded_by", "stale_after", "tags", "aliases",
            "generated", "provenance", "links", "usage_window", "verified", "sources", "media"}
LINK_KEYS = {"rel", "to", "note", "by", "at", "state", "resolved", "withheld", "verified"}
DATETIME_RE = re.compile(r"(\d{4}-\d\d-\d\d)T([01]\d|2[0-3]):([0-5]\d):([0-5]\d)(?:\.(\d+))?(?:Z|([+-])([01]\d|2[0-3]):([0-5]\d))", re.A)


def real_date(s) -> bool:
    if not (isinstance(s, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", s, re.A)):
        return False
    try:
        return bool(date.fromisoformat(s))
    except ValueError:
        return False


def instant(v) -> str | None:
    """A datetime as UTC text, cut to the microsecond, or None when it is not one."""
    m = DATETIME_RE.fullmatch(v) if isinstance(v, str) else None
    if not m or not real_date(m[1]):
        return None
    offset = timedelta(hours=int(m[7]), minutes=int(m[8])) * (-1 if m[6] == "-" else 1) if m[6] else timedelta()
    try:
        t = datetime.fromisoformat(f"{m[1]}T{m[2]}:{m[3]}:{m[4]}") - offset
    except OverflowError:
        return None
    frac = (m[5] or "")[:6].rstrip("0")
    return t.isoformat() + (f".{frac}" if frac else "") + "Z"


def scale_of(f: dict) -> int | None:
    s = f.get("scale")
    whole = isinstance(s, (int, float)) and not isinstance(s, bool) and s == int(s)
    return int(s) if f.get("type") == "decimal" and whole and 0 <= s <= 18 else None


def is_empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


def fit(kind: str, v):
    """One value against one type: (column value, whether the original is needed too), or None."""
    number = isinstance(v, (int, float)) and not isinstance(v, bool)
    whole = number and math.isfinite(v) and v == int(v)
    if kind == "string":
        return (v, False) if isinstance(v, str) and "\0" not in v else None
    if kind == "integer":
        return (int(v), False) if whole and abs(v) <= MAX else None
    if kind == "number":
        return (v, False) if number and math.isfinite(v) and (not whole or abs(v) <= MAX) else None
    if kind == "decimal":
        return (v, True) if isinstance(v, str) and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", v) else None
    if kind == "boolean":
        return (v, False) if isinstance(v, bool) else None
    if kind == "date":
        return (v, False) if real_date(v) else None
    t = instant(v) if kind == "datetime" else None
    return (t, len(v) != 20) if t else None


def split(fields: list[dict], fm: dict) -> dict:
    """Appendix E.5: what goes in a column, what in the overflow, the units, and the warnings."""
    out = {"columns": {}, "overflow": {}, "units": {}, "warnings": []}
    by: dict[str, dict] = {}
    for f in fields:
        by.setdefault(f["name"], f)
    warn = out["warnings"].append

    def one(f, v, col, keep):
        if is_empty(v) and not (v == "" and f["type"] == "string" and not f.get("list")):
            return keep()
        many = bool(f.get("list"))
        items = (v if isinstance(v, list) else [v]) if many else [v]
        fits = [fit(f["type"], x) for x in items]
        if None in fits:
            warn(f"`{col}` is not {'a list of ' if many else 'of type '}{f['type']}")
            return keep()
        out["columns"][col] = [x[0] for x in fits] if many else fits[0][0]
        if any(x[1] for x in fits) or (many and not isinstance(v, list)):
            keep()
        scale = scale_of(f)
        if scale is not None:
            parts = [x.partition(".") for x in items]
            if any(len(p[2]) > scale for p in parts):
                warn(f"`{col}` has more digits after the point than its scale, {scale}")
            else:
                units = [int(p[0] + p[2].ljust(scale, "0")) for p in parts]
                if all(abs(u) <= I64 for u in units):
                    out["units"][col] = [str(u) for u in units] if many else str(units[0])
        if isinstance(f.get("values"), list) and f["type"] == "string" and any(x != "" and x not in f["values"] for x in items):
            warn(f"`{col}` is outside its expected values")

    for k, v in fm.items():
        f = by.get(k)
        keep = lambda k=k, v=v: out["overflow"].__setitem__(k, v)
        if not f or f.get("type") not in TYPES:
            keep()
        elif f["type"] != "map":
            one(f, v, k, keep)
        elif not isinstance(v, dict) or not v:
            if not is_empty(v):
                warn(f"`{k}` is not a map")
            keep()
        else:
            rest, inner = {}, {}
            for x in f.get("fields") or []:
                if x.get("type") in TYPES - {"map"}:
                    inner.setdefault(x["name"], x)
            for sk, sv in v.items():
                keep_sub = lambda sk=sk, sv=sv: rest.__setitem__(sk, sv)
                one(inner[sk], sv, f"{k}.{sk}", keep_sub) if sk in inner else keep_sub()
            for name, x in inner.items():
                if x.get("required") is True and is_empty(v.get(name)):
                    warn(f"`{k}.{name}` is missing")
            if rest:
                out["overflow"][k] = rest
    for f in by.values():
        if f.get("required") is True and f.get("type") in TYPES and is_empty(fm.get(f["name"])):
            warn(f"`{f['name']}` is missing")
    return out


def overflow_text(overflow: dict) -> str | None:
    lines: list[str] = []
    if overflow:
        canon.emit_map(overflow, 0, "top", lines)
    return "".join(x + "\n" for x in lines) or None


# --- vocabularies ------------------------------------------------------------

class Vocabulary:
    """A bundle's own declarations, then the federation's for what the bundle does not declare (E.4)."""

    def __init__(self, holders: list[tuple[str, Path]]):
        self.docs = [(label, {k: self.load(label, path, k) for k in ("types", "rels")}) for label, path in holders]
        self.warnings: list[tuple[str, str]] = []
        for label, doc in self.docs:
            for kind in ("types", "rels"):
                self.lint(label, kind, doc[kind])

    @staticmethod
    def load(label: str, manifest: Path, kind: str) -> dict:
        man = validator.load_yaml(manifest.read_text(encoding="utf-8")) or {}
        ref = (man.get("vocabularies") or {}).get(kind) if isinstance(man.get("vocabularies"), dict) else None
        if not ref or re.match(r"[a-z]+:", str(ref), re.I):       # nothing declared, or a URL: never fetched
            return {}
        doc = json.loads((manifest.parent / str(ref)).read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else {}

    @staticmethod
    def items(doc: dict, key: str = "values") -> list[dict]:
        return [x for x in doc.get(key) or [] if isinstance(x, dict) and isinstance(x.get("name"), str)] if isinstance(doc.get(key), list) else []

    def lint(self, label: str, kind: str, doc: dict) -> None:
        std = STANDARD if kind == "types" else LINK_KEYS
        say = lambda msg: self.warnings.append((f"{label} vocabulary, {kind}", msg))

        def fields(owner, where, inside_map=False):
            for x in owner.get("fields") or [] if isinstance(owner.get("fields"), list) else []:
                if not isinstance(x, dict) or not isinstance(x.get("name"), str):
                    say(f"{where}: a field with no `name` is ignored")
                    continue
                name = f"{where} `{x['name']}`"
                if "." in x["name"]:
                    say(f"{name}: a field name must not contain a point; it is ignored")
                if x["name"] in std and not inside_map:
                    say(f"{name}: this key is already defined by AI-XF or OKF, so the declaration is ignored")
                if x.get("type") not in TYPES:
                    say(f"{name}: unknown type `{x.get('type')}`, read as undeclared")
                if x.get("type") == "map":
                    if inside_map:
                        say(f"{name}: a map inside a map is read as undeclared")
                    if x.get("list"):
                        say(f"{name}: `list` is not allowed on a map, and is ignored")
                    if not inside_map:
                        fields(x, name, True)
                if "scale" in x and scale_of(x) is None:
                    say(f"{name}: `scale` is for a decimal and is a whole number from 0 to 18; it is ignored")

        fields(doc, "all types")
        for v in self.items(doc):
            fields(v, f"`{v['name']}`")

    def declared(self, kind: str, name: str) -> dict:
        for _, doc in self.docs:
            for v in self.items(doc[kind]):
                if v["name"] == name:
                    return v
        return {}

    def fields(self, kind: str, name: str) -> list[dict]:
        std, out = STANDARD if kind == "types" else LINK_KEYS, {}
        shared = [f for _, doc in self.docs for f in self.items(doc["types"], "fields")] if kind == "types" else []
        for f in [*self.items(self.declared(kind, name), "fields"), *shared]:
            if f["name"] not in std and "." not in f["name"]:
                out.setdefault(f["name"], f)
        return list(out.values())


def check(bundle: Path, federation_file: Path | None = None) -> list[tuple[str, str]]:
    federation = validator.load_federation(federation_file)[0] if federation_file else None
    manifest = bundle / validator.MANIFEST_NAME
    holders = [("bundle", manifest)] if manifest.exists() else []
    vocab = Vocabulary(holders + ([("federation", federation_file)] if federation_file else []))
    found = list(vocab.warnings)
    own_ns = validator.bundle_namespace(bundle)

    def read(root):
        out = {}
        for p in sorted(validator.bundle_rglob(root, "*.md")):
            if p.name not in validator.RESERVED_MD and validator.is_concept(validator.parse_concept(p)[0]):
                try:
                    out[p] = canon.parse(p.read_text(encoding="utf-8"))[0]
                except Exception as e:  # noqa: BLE001
                    found.append((str(p.relative_to(root)), f"cannot be read as YAML 1.2: {e}"))
        return out

    notes = read(bundle)
    ids = {str(fm["id"]): p for p, fm in notes.items() if fm.get("id")}
    paths = {p.resolve(): str(fm.get("id") or p.relative_to(bundle)) for p, fm in notes.items()}
    types = {(own_ns, paths[p.resolve()]): str(fm["type"]) for p, fm in notes.items()}
    for ns, root in (federation or {}).get("roots", {}).items():
        if ns != own_ns:
            types.update({(ns, str(fm["id"])): str(fm["type"]) for fm in read(root).values() if fm.get("id")})
    aliases = validator.scan_bundle_aliases(bundle)

    def type_of_target(p, to) -> str | None:
        r = validator.resolve_ref(to, own_ns, p, bundle, ids, paths, aliases, federation)
        if r["target"] is None:
            return None
        key = tuple(r["target"].split("/", 1)) if own_ns or not r["step"].startswith("own-") else (own_ns, r["target"])
        return types.get(key)

    for p, fm in notes.items():
        rel = str(p.relative_to(bundle))
        kind = str(fm["type"])
        found += [(rel, w) for w in split(vocab.fields("types", kind), fm)["warnings"]]
        links = fm.get("links") if isinstance(fm.get("links"), list) else []
        links = [(n, x) for n, x in enumerate(links) if isinstance(x, dict) and x.get("rel")]
        for n, link in links:
            name = str(link["rel"])
            d = vocab.declared("rels", name)
            found += [(rel, f"links[{n}]: {w}") for w in split(vocab.fields("rels", name), link)["warnings"]]
            if isinstance(d.get("from"), list) and kind not in d["from"]:
                found.append((rel, f"links[{n}]: `{name}` starts at a {kind}, and is declared from {', '.join(map(str, d['from']))}"))
            target = type_of_target(p, str(link["to"])) if link.get("to") and isinstance(d.get("to"), list) else None
            if target and target not in d["to"]:
                found.append((rel, f"links[{n}]: `{name}` ends at a {target}, and is declared to {', '.join(map(str, d['to']))}"))
        for name, count in Counter(str(x["rel"]) for _, x in links).items():
            most = vocab.declared("rels", name).get("max")
            if isinstance(most, int) and not isinstance(most, bool) and count > most:
                found.append((rel, f"{count} `{name}` links, and at most {most} expected"))
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description="Say where a bundle differs from the fields it declares (SPEC Appendix E).")
    ap.add_argument("command", choices=["check"])
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--federation", type=Path, default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.bundle.is_dir():
        print(f"error: {a.bundle} is not a directory", file=sys.stderr)
        return 2
    try:
        found = check(a.bundle, a.federation)
    except (OSError, ValueError) as e:
        print(f"error: a vocabulary or manifest cannot be read: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps([{"file": f, "message": m} for f, m in found], indent=2, ensure_ascii=False))
    else:
        for f, m in found:
            print(f"  ! {f}: {m}")
        print(f"{len(found)} warning(s). A schema describes and never rejects.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
