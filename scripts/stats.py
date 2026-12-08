"""Build data/requirement-stats.json: requirement counts per council, for the explorer's statistics view.

You don't run this directly: it is rebuilt with the index (data_index.rebuild_index), and check.py
checks it is up to date.

For each council, and for each application type ("*" means all types together), it counts:
  - requirements: the council's requirement files that apply to that type (a file with no
    application type applies to every type);
  - national: how many of those are also on the national list for that type (England's or
    Wales's, by the council's nation), i.e. the council repeats a national requirement;
  - discretion: how many of those leave some or all cases to officer discretion.
It also counts each council's local items that have no standard requirement id
(data/unmapped-requirement.csv), and, for each type, how many councils ask for each requirement.
"""

import json

from common import DATA, ROOT, SPEC, load_yaml, read_csv
import review

PATH = DATA / "requirement-stats.json"


def has_discretion(rule):
    found = []

    def walk(x):
        if x == "discretionary":
            found.append(1)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for i in x:
                walk(i)
    walk(rule)
    return bool(found)


def national_types():
    """{nation: {requirement: set of application types, or {"*"} for every type}}"""
    eng = {}
    for r in read_csv(DATA / "national-planning-requirement.csv"):
        if not r.get("end-date"):
            eng.setdefault(r["planning-requirement"], set()).add(r["application-type"])
    for f in sorted(SPEC.glob("*.yaml")):
        d = load_yaml(f) or {}
        # A national file with no rule (e.g. affordable housing, which only cites the NPPF) isn't a requirement
        if d.get("reference") and d.get("required-if") is not None:
            eng.setdefault(d["reference"], set()).update(review.application_types(d.get("required-if")) or ["*"])
    wal = {}
    for f in sorted((ROOT / "specification" / "wales-national").glob("*.yaml")):
        d = load_yaml(f) or {}
        if d.get("reference"):
            wal.setdefault(d["reference"], set()).update(review.application_types(d.get("required-if")) or ["*"])
    return {"England": eng, "Wales": wal}


def nationally_required(nat, req, t):
    """Is requirement req on the national list for application type t? t="*" means for any type."""
    types = nat.get(req)
    if not types:
        return False
    return t == "*" or "*" in types or t in types


def build_stats():
    nat_by_nation = national_types()
    nation = {r["code"]: ("Wales" if r.get("region") == "Wales" else "England") for r in read_csv(DATA / "lpa.csv")}
    unmapped = {}
    for r in read_csv(DATA / "unmapped-requirement.csv"):
        unmapped[r["local-authority"]] = unmapped.get(r["local-authority"], 0) + 1

    files = {}   # code -> [(requirement, [types] or ["all"], discretion)]
    type_rows = {}
    for folder in sorted(p for p in SPEC.iterdir() if p.is_dir() and p.name != "definition"):
        files[folder.name] = []
        for f in sorted(folder.glob("*.yaml")):
            if f.name == "_lpa.yaml":
                continue
            d = load_yaml(f)
            rule = d.get("required-if")
            types = review.application_types(rule) or ["all"]
            for t in types:
                type_rows[t] = type_rows.get(t, 0) + 1
            files[folder.name].append((d["reference"], types, has_discretion(rule)))
    all_types = sorted(t for t in type_rows if t != "all")

    def counts(code, t):
        """{requirement: (also national, discretion)} for type t ("*" = every type, "all" = files naming no type)."""
        nat = nat_by_nation[nation.get(code, "England")]
        out = {}
        for req, types, disc in files[code]:
            if t == "*":
                applies, natl = True, nationally_required(nat, req, "*") if types == ["all"] else \
                    any(nationally_required(nat, req, x) for x in types)
            elif t == "all":
                applies, natl = types == ["all"], nationally_required(nat, req, "*")
            else:
                applies, natl = (types == ["all"] or t in types), nationally_required(nat, req, t)
            if applies:
                prev = out.get(req, (False, False))
                out[req] = (prev[0] or natl, prev[1] or disc)
        return out

    def triple(m):
        return [len(m), sum(1 for v in m.values() if v[0]), sum(1 for v in m.values() if v[1])]

    ids = sorted({req for code in files for req, _, _ in files[code]})
    index = {req: i for i, req in enumerate(ids)}
    councils, req_councils = {}, {}
    for code in files:
        named = sorted({t for _, types, _ in files[code] for t in types if t != "all"})
        c = {"t": {t: triple(counts(code, t)) for t in ["*"] + (["all"] if any(ts == ["all"] for _, ts, _ in files[code]) else []) + named}}
        untyped = sorted(index[req] for req, ts, _ in files[code] if ts == ["all"])
        if untyped:
            c["a"] = untyped
        if unmapped.get(code):
            c["u"] = unmapped[code]
        councils[code] = c
        # How many councils ask for each requirement, per type (files naming no type count for every type)
        for t in all_types + ["*"]:
            bucket = req_councils.setdefault(t, {})
            for req, v in counts(code, t).items():
                b = bucket.setdefault(req, [0, 0])
                b[0] += 1
                b[1] += 1 if v[0] else 0
    for code, k in unmapped.items():
        councils.setdefault(code, {"t": {}})["u"] = k
    return {
        "about": "Generated by scripts/stats.py from the requirement files. t: {application type, or * for all types: "
                 "[requirements, of which also on the national list for that type, of which leave cases to officer "
                 "discretion]}. A type missing from t means the council has only its 'all' files (those that name no "
                 "application type) for it: then requirements and discretion come from t.all, and national is how "
                 "many of a (indexes into ids: the council's 'all' files) are national for that type, from national. "
                 "u: local items with no standard requirement id. requirements: {type: {requirement: [councils "
                 "asking for it, of which it is also on the national list]}}. national: {nation: {requirement: "
                 "[application types, or * for every type]}}.",
        "ids": ids,
        "national": {n: {req: sorted(ts) for req, ts in sorted(v.items())} for n, v in sorted(nat_by_nation.items())},
        "type-rows": dict(sorted(type_rows.items())),
        "councils": dict(sorted(councils.items())),
        "requirements": {t: dict(sorted(v.items())) for t, v in sorted(req_councils.items())},
    }


def render(stats):
    return json.dumps(stats, separators=(",", ":"), sort_keys=False) + "\n"


def write_stats():
    PATH.write_text(render(build_stats()), encoding="utf-8")
    print(f"Rebuilt {PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    write_stats()
