# Retail Operations OS — Daily Morning / MTD

Standalone daily retail execution dashboard for target-versus-achievement tracking, hierarchy drill-down, store outlook, daily missions, and operating actions.

## Run

Open `index.html` directly, or serve the folder with any static web server.

## Deploy to GitHub Pages

1. Create a GitHub repository and upload this folder.
2. Open **Settings → Pages**.
3. Select **Deploy from a branch**, then choose `main` and `/ (root)`.

## Validation

Run `npm test` with Node.js 18 or later.

## Important security note

This is a static prototype. Its browser-side login and role controls are presentation controls, not production authentication. Do not publish confidential employee, target, achievement, or credential data. Connect a server-side identity and data service before production use.

## Refinements in this release

- Fixed missing-field crashes when scope data is applied.
- Added repository documentation and automated static validation.
- Centralized the reporting-period configuration and standardized core metric helpers.
- Added formula-contract tests and a metric dictionary for auditability.
- Added clear deployment and security guidance.
- Added a responsive executive UI layer with clearer hierarchy, stronger navigation, improved KPI cards, polished tables, and accessible focus states.
- Preserved the existing calculations, embedded data, navigation, and Excel workflow.
- Added a filter-responsive Commercial Levers page for trade-in, loan, protection and Microsoft performance.
- Added all-store and like-for-like October revenue comparison using same-date October 2025 values.
- Updated the approved 69-store production snapshot through 4 October 2026 with October targets and same-date October 2025 comparison.

## Day-wise store revenue (Traffic Intelligence)

`store-daily-revenue.js` holds verified net revenue per store per day, built directly from the raw Rujul
Sales Invoice Statement:

    python3 tools/build_store_revenue_from_sis.py Sales_Invoice_Statement.xlsx weekRanges.json

Rules: retail stores only (Ecom-TL and PLFIPL Warehouse excluded); bill line Total incl. GST, sales less
returns on the bill date; Cancelled and Hold lines and stock Dispatch excluded; "Tax Invoice - Online" bills
kept out of store revenue and reported as `onlineRevenue`; every invoice line kept (identical lines on one
bill are separate units). Re-run with each day's statement.

## Sales Plan tab

`sales-plan/` is the Q2'27 target vs achievement view (category, store, week, day, ARM, contribution %), shown by
`sales-plan-tab.js` with the logged-in person's stores. Refresh it with every daily sales update:

    python3 tools/build_sales_plan.py Sales_Invoice_Statement.xlsx

Use the full-quarter statement (from 27 Dec), then raise the `?v=` on `data.js` in `sales-plan/index.html` and
`VERSION` in `sales-plan-tab.js`. Targets are in `sales-plan/targets.json`.
