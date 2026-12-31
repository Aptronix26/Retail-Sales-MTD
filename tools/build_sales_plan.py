#!/usr/bin/env python3
"""Rebuild sales-plan/data.js (the Sales Plan tab) from the full-quarter Rujul Sales Invoice Statement.

Usage: python3 tools/build_sales_plan.py <Sales_Invoice_Statement.xlsx>
Run it with each daily sales update, after build_sales_from_sis.py. Targets live in sales-plan/targets.json.
Rules match build_sales_from_sis.py: Cancelled / Hold / Dispatch excluded, returns negative, value = Total incl. GST,
stores' "Tax Invoice - Online" bills kept out of store figures.
Licence = Business Unit Licenses; Apple accessories = APPLE ACC + HomePod; 3rd party accessories = everything else.
The statement must start on the first day of the quarter; the tool stops if it does not, or if a day or store is off.
"""
import json, sys, datetime
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CORE = ["IPHONE", "MAC", "IPAD", "WATCH", "AIRPODS"]

def main(path):
    plan = json.loads((ROOT / "sales-plan/targets.json").read_text())
    x = pd.read_excel(path, dtype=str)
    x = x[x["TXNDate"].notna() & x["Branch ID"].notna()].copy()
    x["Branch ID"] = x["Branch ID"].str.strip()
    for c in ["Invoice Quantity", "Total"]: x[c] = pd.to_numeric(x[c], errors="raise")
    x["d"] = pd.to_datetime(x.TXNDate, format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
    names = {s["s"] for s in plan["stores"]}
    unknown = sorted(set(x["Branch ID"]) - names)
    if unknown: print("NOT IN PLAN, left out:", unknown)
    online = x["Voucher Type"].fillna("").str.strip().eq("Tax Invoice - Online") & x["Branch ID"].ne("Ecom-TL")
    v = x[x["Branch ID"].isin(names) & ~x.Status.isin(["Cancelled", "Hold"]) & x["Transaction Type"].ne("Dispatch") & ~online]
    days = sorted(v.d.unique()); d0, d1 = map(datetime.date.fromisoformat, (plan["start"], days[-1]))
    want = [(d0 + datetime.timedelta(n)).isoformat() for n in range((d1 - d0).days + 1)]
    if days != want: sys.exit(f"Statement must cover every day from {plan['start']}. Missing: {sorted(set(want) - set(days))}")
    out = []
    for (d, s), g in v.groupby(["d", "Branch ID"]):
        val = lambda m: round(float(g[m].Total.sum()), 2)
        lic = g["Business Unit"].eq("Licenses"); app = g.Category.isin(["APPLE ACC", "HomePod"]) & ~lic; core = g.Category.isin(CORE)
        out.append({"d": d, "s": s, "u": [int(g[g.Category == c]["Invoice Quantity"].sum()) for c in CORE],
                    "v": [val(g.Category == c) for c in CORE] + [val(~lic & ~app & ~core), val(app), val(lic)]})
    total = round(sum(sum(r["v"]) for r in out), 2)
    if abs(total - v.Total.sum()) > 1: sys.exit(f"Totals do not tie: {total} vs {v.Total.sum()}")
    # cross-check with the figures the rest of the dashboard shows
    t = (ROOT / "sales-achievements.js").read_text(); sales = json.JSONDecoder().raw_decode(t[t.index("=") + 1:].lstrip())[0]
    site = round(sum(r["netRevenue"] for r in sales["commercialByStoreWeek"]), 2)
    if sales["asOfDate"] != days[-1] or abs(site - total) > 1: print(f"WARNING: dashboard shows {site} to {sales['asOfDate']}, sales plan {total} to {days[-1]}")
    data = {**plan, "asOf": days[-1], "day": out}
    (ROOT / "sales-plan/data.js").write_text("window.SALES_PLAN_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(json.dumps({"asOf": days[-1], "storeDays": len(out), "value": total}))

if __name__ == "__main__": main(sys.argv[1])
