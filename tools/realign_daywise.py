#!/usr/bin/env python3
"""Re-align the 'Day-wise Traffic' sheet of a Rujul WoW comparison file.

Since 29 Nov 2026 the value grid (store rows and ARM-total rows) follows a newer ARM order than the labels in
columns A/B. tools/ff_row_mapping.json holds the verified grid-position -> store mapping. This tool applies it and
refuses to write anything unless, for every day: the label layout is unchanged, every ARM-total position equals
the sum of the stores above it, and the stores add up to the Grand Total row.

Usage: python3 tools/realign_daywise.py <WoW.xlsx> <parsed.json from parse_daywise_traffic.py> <out ff_fixed.json> [--from YYYY-MM-DD]
       (--from: first date that is shifted; earlier dates are read by label. Default: all dates shifted.)
"""
import openpyxl, datetime, json, sys, os

def num(x):
    try: return int(round(float(x)))
    except (TypeError, ValueError): return None

def main(path, parsed_path, out_path, shift_from="0000-00-00"):
    M = json.load(open(os.path.join(os.path.dirname(__file__), "ff_row_mapping.json")))
    pos = {int(k): v for k, v in M["positionToStore"].items()}
    norm = lambda x: x.lower().replace(" ", "")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True); ws = wb["Day-wise Traffic"]; ws.reset_dimensions()
    rows = list(ws.iter_rows(values_only=True))
    dc = [(i, v.date().isoformat()) for i, v in enumerate(rows[2]) if isinstance(v, datetime.datetime)]
    grid, labels, grand = [], [], None
    for r in rows[3:]:
        a, b = str(r[0] or "").strip(), str(r[1] or "").strip()
        if not a and not b: continue
        if "grand" in (a + b).lower(): grand = r; continue
        labels.append(["total", a] if "total" in a.lower() else ["store", b]); grid.append(r)
    want = [[k, (v if k == "total" else norm(v))] for k, v in M["labels"]]
    have = [[k, (v if k == "total" else norm(v))] for k, v in labels]
    if [x[0] for x in want] != [x[0] for x in have] or [norm(x[1]) for x in want] != [norm(x[1]) for x in have]:
        sys.exit("Row layout differs from the saved mapping: re-learn the mapping before loading this file.")
    store_names = {norm(v): v for k, v in labels if k == "store"}
    fixed, errors = {}, []
    for ci, d in dc:
        if d < shift_from:
            fixed[d] = {v: num(grid[i][ci]) for i, (k, v) in enumerate(labels) if k == "store"}; continue
        day, block = {}, 0
        for i, r in enumerate(grid):
            v = num(r[ci])
            if v is None: errors.append((d, i, "non-numeric", r[ci])); v = 0
            if i in pos: day[store_names[norm(pos[i])]] = v; block += v
            else:
                if v != block: errors.append((d, i, "ARM total", v, "stores sum", block))
                block = 0
        if grand is not None and num(grand[ci]) != sum(day.values()): errors.append((d, "grand total", num(grand[ci]), sum(day.values())))
        fixed[d] = day
    if errors:
        for e in errors[:20]: print("CHECK FAILED", e)
        sys.exit(f"{len(errors)} check(s) failed: nothing written.")
    P = json.load(open(parsed_path))
    out = []
    for s in P:
        key = store_names[norm(s["store"])]
        out.append({"arm": s["arm"], "store": s["store"], "daily": {d: fixed[d][key] for d in sorted(fixed)},
                    "weekTotals": {k: v for k, v in s["weekTotals"].items() if any(d < shift_from for d in fixed)} if shift_from > "0000" else {}, "qtd": None})
    assert len(out) == len(pos) == len({o["store"] for o in out})
    json.dump(out, open(out_path, "w"))
    print(json.dumps({"dates": f"{dc[0][1]}..{dc[-1][1]}", "days": len(dc), "stores": len(out), "checks": "all ARM totals and grand totals match",
                      "lastDayTotal": sum(fixed[dc[-1][1]].values())}))

if __name__ == "__main__":
    a = sys.argv[1:]; f = a[a.index("--from") + 1] if "--from" in a else "0000-00-00"
    main(a[0], a[1], a[2], f)
