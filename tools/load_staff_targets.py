"""Load staff-wise weekly targets for the stores whose ARM tab is complete.

Usage: python3 tools/load_staff_targets.py <staff_targets.json> <plan.json>
- staff_targets.json: store -> sheet staff name -> W1..W13 -> LOB targets (parsed from the ARM tabs)
- plan.json: per store, how each sheet name links to the roster (existing row / billing code / none)
Only stores listed in plan.json change. For them:
- each staff row gets its sheet targets (existing roster name kept, so codes and logins keep working);
- new people get a staff row, and a sales row with the billing code found at that store;
- roster staff not in the sheet are kept with zero targets (nothing is deleted);
- weekly store targets = sum of staff targets (site rule).
Other stores keep the even phasing of the store-wise tab.
"""
import json, sys, datetime
LOBS = ["iPhone", "Mac", "iPad", "Watch", "AirPods"]
def load(f):
    s = open(f).read(); return s[:s.index("=") + 1], json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))
def save(f, head, obj): open(f, "w").write(head + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n")
P = json.load(open(sys.argv[1])); plan = json.load(open(sys.argv[2]))
th, T = load("weekly-targets.js"); sh, S = load("sales-achievements.js")
weeks = T["weeks"]; zero = lambda: {w: {l: 0 for l in LOBS} for w in weeks}
rows_by = {(r["store"], r["staff"]): r for r in S["rows"]}
added_rows = []
for arm in T["arms"]:
    for st in arm["stores"]:
        s = st["store"]
        if s not in plan: continue
        old = {p["name"]: p for p in st["staff"]}; staff = []
        for name, t in P[s].items():
            m = plan[s]["match"][name]
            canon = m["staff"] if m["from"] == "roster" else name
            staff.append({"name": canon, "targets": {w: {l: int(t[w][l]) for l in LOBS} for w in weeks}})
            if (s, canon) not in rows_by:
                r = {"arm": arm["arm"], "store": s, "staff": canon, "executives": m.get("executives", []),
                     "method": "q2_staff_sheet_" + m["from"], "confidence": 1.0 if m["from"] == "billing" else 0,
                     "achievements": zero()}
                S["rows"].append(r); rows_by[(s, canon)] = r; added_rows.append((s, canon, [e["code"] for e in r["executives"]]))
        for n in plan[s]["notInSheet"]:
            staff.append({"name": n, "targets": zero(), "note": "not on Q2 staff sheet"})
        st["staff"] = staff
        for w in weeks:
            T["weeklyStoreTargets"][w][s] = {l: sum(p["targets"][w][l] for p in staff) for l in LOBS}
# code uniqueness per store
seen = {}
for r in S["rows"]:
    for e in r["executives"]:
        k = (r["store"], str(e["code"])); assert k not in seen, f"code mapped twice {k} {seen.get(k)} {r['staff']}"; seen[k] = r["staff"]
T["targetRefresh"] = {**T["targetRefresh"], "staffTargetsLoaded": datetime.date.today().isoformat(),
                      "staffLoadedStores": sorted(plan), "weeklyPhasing": "staff-wise for staffLoadedStores; even (quarter / 13) for the rest"}
save("weekly-targets.js", th, T); save("sales-achievements.js", sh, S)
print(json.dumps({"storesLoaded": len(plan), "rowsAdded": added_rows}, indent=1))
