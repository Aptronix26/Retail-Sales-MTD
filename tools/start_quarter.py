#!/usr/bin/env python3
"""Start a new Apple fiscal quarter on the live site.

Usage: python3 tools/start_quarter.py <quarter label, e.g. Q2> <first Sunday, YYYY-MM-DD> <weekranges.json out> <frozen previous quarter folder, e.g. q1>

Writes fresh weekly-targets.js and sales-achievements.js templates for the new quarter:
- 13 Sun-Sat weeks from the given start date;
- the staff roster carried over from the closing quarter (staff with a target in either of its last two weeks;
  a store with nobody under that rule keeps everyone who had a target at any point in the quarter),
  with their billing codes, so person-level achievement works from day one;
- all targets at 0 until the quarter's target sheet is loaded (targetRefresh.status = "awaiting_sheet").
The closing quarter must already be frozen in its own folder (e.g. q1/) before running this.
"""
import json, sys, datetime

LOBS = ["iPhone", "Mac", "iPad", "Watch", "AirPods"]

def load(path):
    raw = open(path).read(); i = raw.index("=") + 1
    return raw[:i], json.loads(raw[i:].strip().rstrip(";"))

def save(path, prefix, data):
    open(path, "w").write(prefix + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")

def main(label, start, weeks_out, prev):
    s = datetime.date.fromisoformat(start); assert s.weekday() == 6, "quarter must start on a Sunday"
    weeks = {f"W{i+1}": {"start": (s + datetime.timedelta(7 * i)).isoformat(), "end": (s + datetime.timedelta(7 * i + 6)).isoformat()} for i in range(13)}
    zero = lambda: {l: 0 for l in LOBS}
    tp, T = load(f"{prev}/weekly-targets.js"); sp, S = load(f"{prev}/sales-achievements.js")
    last = T["weeks"][-2:]
    keep = set()
    for a in T["arms"]:
        for st in a["stores"]:
            has = lambda p, ws: any(any((p["targets"].get(w) or {}).get(l, 0) for l in LOBS) for w in ws)
            recent = [p for p in st["staff"] if has(p, last)]
            st["staff"] = recent or [p for p in st["staff"] if has(p, T["weeks"])]
            for p in st["staff"]: p["targets"] = {w: zero() for w in weeks}; keep.add((st["store"], p["name"]))
            st["quarterTargets"] = zero()
    stores = [st["store"] for a in T["arms"] for st in a["stores"]]
    T.update({"version": datetime.date.today().isoformat(), "sourceTitle": f"{label} targets (awaiting sheet)", "sourceUrl": "",
              "period": label, "weeks": list(weeks), "storeTargets": [{"arm": a["arm"], "store": st["store"], "targets": zero()} for a in T["arms"] for st in a["stores"]],
              "weeklyStoreTargets": {w: {st: zero() for st in stores} for w in weeks}, "mappingIssues": [], "targetReconciliation": [],
              "targetRefresh": {"status": "awaiting_sheet", "storeCount": len(stores), "carriedStaff": len(keep)}})
    S.update({"version": datetime.date.today().isoformat(), "sourceTitle": f"{label}'27 sales", "weekRanges": {w: {**r, "isComplete": False} for w, r in weeks.items()},
              "rows": [{**r, "achievements": {}} for r in S["rows"] if (r["store"], r["staff"]) in keep]})
    for k in ("commercialByStoreWeek", "onlineByStoreWeek", "unmappedExecutives"): S[k] = []
    save("weekly-targets.js", tp, T); save("sales-achievements.js", sp, S)
    json.dump({w: {**r, "isComplete": False} for w, r in weeks.items()}, open(weeks_out, "w"), indent=1)
    print(json.dumps({"quarter": label, "weeks": f"{weeks['W1']['start']} .. {weeks['W13']['end']}", "stores": len(stores), "staff": len(keep), "salesRows": len(S["rows"])}))

if __name__ == "__main__":
    main(*sys.argv[1:5])
