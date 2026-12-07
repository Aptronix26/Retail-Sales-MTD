#!/usr/bin/env python3
"""Sync staff and store weekly targets for chosen weeks from a text export of the "Q1- Staff wise" sheet.

Input: rows file, one line per sheet row: tab|row|col A|col B|W1 iPhone,Mac,iPad,Watch,AirPods,W2 ...
(the browser export used in the daily update). Store blocks come from refresh_weekly_targets.BLOCKS.

Rules (agreed with the business):
  * Store target = sum of every row in the store's block (not the sheet's total row), minus rows of
    staff who have left that store (EXITS).
  * A site staff row takes the targets of the sheet row with the same name in its store's block.
  * ALIASES maps a site staff row to a differently named sheet row for a range of weeks
    (rows the sheet re-used for a transferred or replacement person).
  * Site staff with no sheet row (people who left, or old names of re-used rows) get 0 for synced weeks.

Usage: python3 tools/sync_targets_from_sheet_rows.py <rows.txt> W10 W11
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import refresh_weekly_targets as R  # noqa: E402

LOBS = ["iPhone", "Mac", "iPad", "Watch", "AirPods"]
ROOT = Path(__file__).resolve().parents[1]

# (store, sheet name) -> first week the row no longer counts for that store (person moved away)
EXITS = {
    ("Aptronix Parklane", "kajaykumar"): (9, 9),      # K. Ajay Kumar -> Kompally 23 Nov; row re-used for Siddiq from W10
    ("Aptronix Parklane", "siddiq"): (9, 9),          # same sheet row, W9 only (Siddiq was at DSL in W9)
    ("Aptronix MBD", "navneet"): (10, 99),            # Navneet Kumar -> Sunview 28 Nov
    ("Aptronix DSL Mall", "siddiq"): (10, 99),        # Siddiq -> Parklane 30 Nov
}
# (store, site staff name) -> (sheet name, first week, last week)
ALIASES = {
    ("Aptronix Palladium", "Chirag"): ("chiragsagir", 1, 10),   # Chirag Jhala -> Borivali 3 Dec
    ("Aptronix Palladium", "Sagir"): ("chiragsagir", 11, 99),   # Sagir Khan from Borivali, 4 Dec
    ("Aptronix Parklane", "Siddiq"): ("siddiq", 10, 99),
}
# (store, site staff name) -> first week the person holds the row's targets (earlier weeks belonged to someone else)
STARTS = {
    ("Aptronix Galleria", "Rihan"): 7, ("Aptronix Pavillion", "Taran"): 9,
    ("Aptronix Sunview", "VRINDER SINGH"): 9, ("Aptronix Sunview", "Navneet"): 9,
    ("Aptronix Palladium", "Sunil"): 10, ("Aptronix Abids", "Syed Dawood Ali"): 10,
}


def load_rows(path):
    tabs = {}
    for line in Path(path).read_text().splitlines():
        tab, idx, a, b, vals = line.split("|", 4)
        tabs.setdefault(tab, []).append((int(idx), a.strip(), b.strip(), vals.split(",")))
    return tabs


def week_vals(vals, w):
    v = (vals + [""] * 65)[(w - 1) * 5:(w - 1) * 5 + 5]
    return {l: R.number(x) for l, x in zip(LOBS, v)}


def blocks(tabs):
    out = {}
    for sheetname, maps in R.BLOCKS.items():
        tab = sheetname.strip(); rows = tabs[tab]
        if tab == "Sahil":
            totals = [k for k, r in enumerate(rows) if "total" in r[1].lower()]; prev = 0
            for (store, _), ti in zip(maps, totals):
                out[store] = [r for r in rows[prev:ti] if "cluster" not in r[1].lower()]; prev = ti + 1
            continue
        for store, head in maps:
            k = [j for j, r in enumerate(rows) if j > 0 and R.norm(r[1]) == R.norm(head)][0]; blk = []
            for j in range(k, min(k + 21, len(rows))):
                i, a, b, v = rows[j]
                if "total" in a.lower() or "toatal" in a.lower(): break
                if j > k and a and not b: break
                blk.append(rows[j])
            out[store] = blk
    return out


def exited(store, name, w):
    e = EXITS.get((store, R.norm(name)))
    return bool(e) and e[0] <= w <= e[1]


def main():
    rows_path, weeks = sys.argv[1], [int(x.strip("Ww")) for x in sys.argv[2:]]
    B = blocks(load_rows(rows_path))
    p = ROOT / "weekly-targets.js"; raw = p.read_text(); pre = raw[:raw.index("=") + 1]
    d = json.loads(raw[raw.index("=") + 1:].rstrip().rstrip(";"))
    changes = []
    for arm in d["arms"]:
        for s in arm["stores"]:
            blk = B.get(s["store"])
            if blk is None: continue
            by = {}
            for i, a, b, v in blk:
                if b: by.setdefault(R.norm(b), []).append(v)
            for st in s["staff"]:
                for w in weeks:
                    W = f"W{w}"
                    al = ALIASES.get((s["store"], st["name"]))
                    if al:
                        key = al[0] if al[1] <= w <= al[2] else None
                    else:
                        key = R.norm(st["name"])
                    src = by.get(key) if key else None
                    if src and len(src) > 1: raise SystemExit(f"duplicate sheet name {key} in {s['store']}")
                    new = week_vals(src[0], w) if src else {l: 0 for l in LOBS}
                    if w < STARTS.get((s["store"], st["name"]), 0): new = {l: 0 for l in LOBS}
                    if src and exited(s["store"], key, w): new = {l: 0 for l in LOBS}
                    if st["targets"].get(W) != new:
                        changes.append((s["store"], st["name"], W, st["targets"].get(W), new)); st["targets"][W] = new
            for w in weeks:
                W = f"W{w}"
                tot = {l: 0 for l in LOBS}
                for i, a, b, v in blk:
                    if b and exited(s["store"], b, w): continue
                    for l, x in week_vals(v, w).items(): tot[l] += x
                if d["weeklyStoreTargets"][W].get(s["store"]) != tot:
                    changes.append((s["store"], "STORE", W, d["weeklyStoreTargets"][W].get(s["store"]), tot))
                    d["weeklyStoreTargets"][W][s["store"]] = tot
    p.write_text(pre + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n")
    for c in changes: print(*c)
    print(len(changes), "changes")


if __name__ == "__main__":
    main()
