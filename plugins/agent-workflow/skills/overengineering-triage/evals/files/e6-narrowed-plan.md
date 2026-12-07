# Plan: invoice export

## Request

"Add CSV and PDF export buttons to the invoices page, for the current filtered list. Our accountant needs both formats every month." The app is an internal tool for a 12-person company.

## Steps

1. Add an "Export CSV" button to the invoices page toolbar.
2. Add `GET /invoices/export.csv`, which takes the same filter parameters as the list view and streams the filtered rows with Python's `csv` module.
3. Add one test that checks the CSV header and the row count for a filtered fixture.
