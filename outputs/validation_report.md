# InvoiceLens AI — Validation Report

Reference date for aging: **2026-12-17**

## TechSupply Pakistan (Pvt) Ltd — INV-2026-1001 (PKR 23482.0) — PASS

- Source: `01-techsupply-pkr.txt` · Due: 2026-12-31 · Aging: current (0 days overdue)
- Inferred tax rate: 18.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 5000.0 | 5000.0 | 0.0 |
| line 2 qty x unit price | OK | 12500.0 | 12500.0 | 0.0 |
| line 3 qty x unit price | OK | 2400.0 | 2400.0 | 0.0 |
| line items sum vs subtotal | OK | 19900.0 | 19900.0 | 0.0 |
| subtotal + tax - discount vs total | OK | 23482.0 | 23482.0 | 0.0 |

## CloudHost Inc — INV-2045 (USD 140.0) — PASS

- Source: `02-cloudhost-usd.txt` · Due: 2027-01-04 · Aging: current (0 days overdue)
- Inferred tax rate: 0.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 120.0 | 120.0 | 0.0 |
| line 2 qty x unit price | OK | 30.0 | 30.0 | 0.0 |
| line items sum vs subtotal | OK | 150.0 | 150.0 | 0.0 |
| subtotal + tax - discount vs total | OK | 140.0 | 140.0 | 0.0 |

## TechSupply Pakistan (Pvt) Ltd — INV-2026-1001 (PKR 23482.0) — PASS

- Source: `03-techsupply-duplicate.txt` · Due: 2026-12-31 · Aging: current (0 days overdue)
- Inferred tax rate: 18.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 5000.0 | 5000.0 | 0.0 |
| line 2 qty x unit price | OK | 12500.0 | 12500.0 | 0.0 |
| line 3 qty x unit price | OK | 2400.0 | 2400.0 | 0.0 |
| line items sum vs subtotal | OK | 19900.0 | 19900.0 | 0.0 |
| subtotal + tax - discount vs total | OK | 23482.0 | 23482.0 | 0.0 |

## Gulf Logistics LLC — INV-GL-778 (AED 5900.0) — FAIL

- Source: `04-gulf-logistics-aed.txt` · Due: 2026-11-25 · Aging: 1-30 days overdue (22 days overdue)
- Inferred tax rate: 5.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 4000.0 | 4000.0 | 0.0 |
| line 2 qty x unit price | OK | 1300.0 | 1300.0 | 0.0 |
| line items sum vs subtotal | OK | 5300.0 | 5300.0 | 0.0 |
| subtotal + tax - discount vs total | FAIL | 5565.0 | 5900.0 | 335.0 |

## PrintWorks Studio — PW-091 (PKR 41300.0) — PASS

- Source: `05-printworks-overdue.txt` · Due: 2026-09-30 · Aging: 60+ days overdue (78 days overdue)
- Inferred tax rate: 18.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 20000.0 | 20000.0 | 0.0 |
| line 2 qty x unit price | OK | 15000.0 | 15000.0 | 0.0 |
| line items sum vs subtotal | OK | 35000.0 | 35000.0 | 0.0 |
| subtotal + tax - discount vs total | OK | 41300.0 | 41300.0 | 0.0 |

## EuroSoft GmbH — ES-2026-441 (EUR 658.3) — PASS

- Source: `06-eurosoft-eur.txt` · Due: 2027-01-09 · Aging: current (0 days overdue)
- Inferred tax rate: 19.0%

| Check | Status | Expected | Stated | Discrepancy |
|---|---|---|---|---|
| line 1 qty x unit price | OK | 450.0 | 450.0 | 0.0 |
| line 2 qty x unit price | OK | 120.0 | 120.0 | 0.0 |
| line items sum vs subtotal | OK | 570.0 | 570.0 | 0.0 |
| subtotal + tax - discount vs total | OK | 658.3 | 658.3 | 0.0 |

## Duplicate detection

- **exact vendor+number**: 01-techsupply-pkr.txt, 03-techsupply-duplicate.txt
