# InvoiceLens AI — Document AI / Finance Automation

**Invoice text in → structured, validated finance data out.** InvoiceLens AI parses the text layer of an invoice (plain text, or OCR output produced upstream) into vendor, invoice number, dates, currency, line items and totals — then does the part most extraction demos skip: it **checks the arithmetic, hunts duplicates across a batch, and ages what is overdue**, with exact discrepancies instead of a shrug.

Built by **Ahmad Faraz Khan**, Senior Full-Stack AI Engineer based in Islamabad / Rawalpindi, Pakistan, open to AI engineering roles remote worldwide.

![Real CLI output](outputs/cli_output.png)

## The problem

Finance teams do not lose money because an invoice was never read. They lose it because a total was wrong and nobody checked, the same invoice was paid twice, or an overdue bill sat unnoticed. Typical OCR demos stop at "text extracted". Extraction without validation just moves errors into your ledger faster.

## Features

- **Parsing (pure Python stdlib, zero dependencies):** vendor, invoice number, issue/due dates (ISO, `DD/MM/YYYY`, `01 Dec 2026`, `Dec 5, 2026`, `DD-MM-YYYY`, dotted), currency detection for **PKR, USD, AED, EUR, GBP** (codes and symbols, including `Rs`), line items in three layouts (`2 x Item @ PKR 2,500 = PKR 5,000`, pipe tables, bare `Item 2 @ 650.00 1,300.00`), subtotal / tax / discount / total under several label styles.
- **Arithmetic validation:** every line (`qty × unit price`), line sum vs subtotal, and `subtotal + tax − discount` vs total, with a rounding tolerance and a **PASS / WARN / FAIL** verdict plus the exact discrepancy amount.
- **Tax-rate inference:** recovers the effective GST/VAT rate from tax ÷ subtotal and compares it with the stated rate.
- **Duplicate detection across a batch:** exact vendor + invoice-number matches, plus same total + due-date + currency fingerprints under a different identity.
- **Aging buckets** against a reference date: current, 1–30, 31–60, 60+ days overdue.
- **Outputs:** `invoices.json`, `summary.csv`, a Markdown validation report, a matplotlib chart, a CLI screenshot rendered from the real CLI text, and `measured.json`.
- **CLI:** single file or a whole directory, with `--reference-date`, `--out`, `--screenshot`.

## Architecture

```mermaid
flowchart LR
    A[Invoice text / OCR output] --> B[parser.py<br/>fields, dates, currency, line items]
    B --> C[analysis.py<br/>arithmetic validation]
    B --> D[analysis.py<br/>duplicates + aging]
    C --> E[report.py<br/>JSON · CSV · Markdown · chart]
    D --> E
    E --> F[Finance review / ERP import]
```

## Measured results (bundled demo, reference date 2026-12-17)

The six sample invoices in `examples/` are **original and fictional**, deliberately seeded with one arithmetic mismatch, one exact duplicate and overdue bills so the validation layer has something real to catch:

| Metric | Measured |
|---|---|
| Invoices parsed | 6 |
| Fields extracted | 106 |
| Line items extracted | 14 |
| Currencies handled | AED, EUR, PKR, USD |
| Validation verdicts | 5 PASS, 1 FAIL |
| Caught discrepancy | Gulf Logistics total overstated by **AED 335.00** (expected 5,565.00, stated 5,900.00) |
| Duplicates found | 1 (TechSupply INV-2026-1001 submitted twice) |
| Aging | 4 current, 1 at 1–30 days overdue (22 days), 1 at 60+ days overdue (78 days) |
| Parse + validate runtime | ~11 ms for the batch (see `outputs/measured.json`) |
| Tests | 25 stdlib `unittest` tests, all passing |

![Validation and aging chart](outputs/validation_chart.png)

## Setup

Core parsing and validation need **Python 3.10+ only** — no dependencies. `matplotlib` and `Pillow` are optional, used only to render the chart and CLI screenshot.

### Windows (PowerShell)

```powershell
git clone https://github.com/AhmadFarazKha/invoicelens-ai.git
cd invoicelens-ai
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # optional chart/screenshot rendering
python scripts\run_demo.py
python -m unittest discover -s tests -v
```

### Linux / macOS

```bash
git clone https://github.com/AhmadFarazKha/invoicelens-ai.git
cd invoicelens-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # optional chart/screenshot rendering
python3 scripts/run_demo.py
python3 -m unittest discover -s tests -v
```

## Usage

```bash
# Whole batch directory
python3 -m invoicelens examples/ --reference-date 2026-12-17 --out outputs --screenshot

# Single invoice
python3 -m invoicelens examples/04-gulf-logistics-aed.txt
```

Outputs land in the `--out` directory: `invoices.json`, `summary.csv`, `validation_report.md`, `validation_chart.png` (and `cli_output.png` with `--screenshot`).

## Honest limitations

- This is a **text-layer parser, not an OCR model**. It pairs with an upstream OCR step (Tesseract, Azure Document Intelligence, AWS Textract) that turns scans/PDFs into text; no OCR model is bundled, and badly garbled OCR will degrade extraction.
- Slash dates are read as `DD/MM/YYYY`; a US-format `MM/DD/YYYY` invoice with day ≤ 12 can be misread.
- A bare `$` defaults to USD; other dollar currencies need their code on the invoice.
- Line-item layouts cover the three common patterns above; exotic table layouts may need a new pattern (they are isolated in `ITEM_PATTERNS`).
- Validation checks internal consistency, not whether prices themselves are fair or authorised.

## Roadmap

- OCR adapter examples (Tesseract + Azure Document Intelligence) feeding the same parser.
- PDF text-layer extraction and multi-page invoices.
- Per-vendor spend rollups and currency-normalised totals.
- A small FastAPI service + review UI for flagged invoices.

## Credits and licenses

- Original code and fictional sample invoices by Ahmad Faraz Khan.
- Optional rendering: [matplotlib](https://matplotlib.org) (PSF-based license) and [Pillow](https://python-pillow.org) (HPND license).
- This project is released under the [MIT License](LICENSE).

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer (RAG/agentic AI, computer vision, document AI, FastAPI, React), Islamabad / Rawalpindi, Pakistan. Open to AI / ML / document-AI roles in Pakistan, the Gulf, and remote worldwide.

GitHub: https://github.com/AhmadFarazKha/invoicelens-ai
