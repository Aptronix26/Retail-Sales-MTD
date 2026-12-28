#!/usr/bin/env python3
"""Load quarter store targets (from the '<Qn>- Store wise' tab) into weekly-targets.js, before staff-wise targets exist.

Usage: python3 tools/load_store_targets.py <store_targets.json> <sheet title> <sheet url> [--arm Store=ARM ...]

store_targets.json: [{"arm": ..., "store": "Aptronix ...", "targets": {"iPhone": n, ...}}, ...] (quarter totals).
- Stores are grouped under the ARM given by store-arm-map.json (the site's access mapping); --arm overrides apply first
  and are written back to store-arm-map.json.
- Each quarter target is phased evenly over the 13 weeks with cumulative rounding, so the weeks add back exactly.
- Staff rows are kept as they are (their own targets stay 0 until the staff-wise sheet is loaded).
"""
import json, sys, datetime

LOBS = ["iPhone", "Mac", "iPad", "Watch", "AirPods"]

def load(path):
    raw = open(path).read(); i = raw.index("=") + 1
    return raw[:i], json.loads(raw[i:].strip().rstrip(";"))

def phase(total, weeks):
    n = len(weeks); return {w: round(total * (k + 1) / n) - round(total * k / n) for k, w in enumerate(weeks)}

def main(src, title, url, overrides):
    recs = json.load(open(src))
    amap = json.load(open("store-arm-map.json"))
    for store, arm in overrides.items():
        hit = [x for x in amap["stores"] if x["store"] == store]
        if hit: hit[0]["arm"] = arm
        else: amap["stores"].append({"store": store, "arm": arm})
    json.dump(amap, open("store-arm-map.json", "w"), indent=2, ensure_ascii=False)
    arm_of = {x["store"]: x["arm"] for x in amap["stores"]}
    tp, T = load("weekly-targets.js"); weeks = T["weeks"]
    staff = {st["store"]: st["staff"] for a in T["arms"] for st in a["stores"]}
    sheets = {a["arm"]: a.get("sourceSheet") for a in T["arms"]}
    arms = {}
    for r in recs:
        arm = arm_of.get(r["store"], r["arm"])
        arms.setdefault(arm, []).append({"store": r["store"], "quarterTargets": {l: int(r["targets"][l]) for l in LOBS}, "staff": staff.get(r["store"], [])})
    T["arms"] = [{"arm": a, "sourceSheet": sheets.get(a), "stores": s} for a, s in arms.items()]
    T["storeTargets"] = [{"arm": a["arm"], "store": s["store"], "targets": s["quarterTargets"]} for a in T["arms"] for s in a["stores"]]
    T["weeklyStoreTargets"] = {w: {} for w in weeks}
    for a in T["arms"]:
        for s in a["stores"]:
            ph = {l: phase(s["quarterTargets"][l], weeks) for l in LOBS}
            for w in weeks: T["weeklyStoreTargets"][w][s["store"]] = {l: ph[l][w] for l in LOBS}
    T.update({"version": datetime.date.today().isoformat(), "sourceTitle": title, "sourceUrl": url,
              "targetRefresh": {"status": "awaiting_staff_sheet", "storeTargetsLoaded": datetime.date.today().isoformat(), "weeklyPhasing": "even (quarter / 13)",
                                "storeCount": len(recs)}})
    tp_out = tp + json.dumps(T, ensure_ascii=False, separators=(",", ":")) + ";\n"
    open("weekly-targets.js", "w").write(tp_out)
    for a in T["arms"]:
        for s in a["stores"]:
            for l in LOBS: assert sum(T["weeklyStoreTargets"][w][s["store"]][l] for w in weeks) == s["quarterTargets"][l]
    tot = {l: sum(s["quarterTargets"][l] for a in T["arms"] for s in a["stores"]) for l in LOBS}
    print(json.dumps({"stores": len(recs), "arms": len(T["arms"]), "quarter": tot, "W1": {l: sum(v[l] for v in T["weeklyStoreTargets"][weeks[0]].values()) for l in LOBS}}))

if __name__ == "__main__":
    a = sys.argv[1:]; ov = {}
    while "--arm" in a:
        i = a.index("--arm"); k, v = a[i + 1].split("=", 1); ov[k] = v; del a[i:i + 2]
    main(a[0], a[1], a[2], ov)
