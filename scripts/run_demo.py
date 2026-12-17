#!/usr/bin/env python3
"""Run InvoiceLens AI on the bundled examples and record measured numbers."""
import json
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from invoicelens.cli import load_invoices, render_summary
from invoicelens.report import analyse, cli_screenshot_png, write_outputs

REFERENCE = date(2026, 12, 17)


def main() -> None:
    start = time.perf_counter()
    invoices = load_invoices(ROOT / "examples")
    result = analyse(invoices, REFERENCE)
    runtime_ms = round((time.perf_counter() - start) * 1000, 1)
    out = ROOT / "outputs"
    write_outputs(result, out)
    text = render_summary(result)
    cli_screenshot_png(text, out / "cli_output.png")

    fields = 0
    for inv in invoices:
        fields += sum(1 for v in (inv.vendor, inv.invoice_number,
                                  inv.issue_date, inv.due_date, inv.currency,
                                  inv.subtotal, inv.tax, inv.discount,
                                  inv.total) if v is not None)
        fields += len(inv.line_items) * 4
    verdicts = Counter(r["verdict"] for r in result["invoices"])
    measured = {
        "reference_date": REFERENCE.isoformat(),
        "invoices_parsed": len(invoices),
        "fields_extracted": fields,
        "line_items_extracted": sum(len(i.line_items) for i in invoices),
        "currencies": sorted({i.currency for i in invoices}),
        "verdicts": dict(verdicts),
        "duplicates_found": len(result["duplicates"]),
        "aging": dict(Counter(r["aging_bucket"] for r in result["invoices"])),
        "parse_and_validate_runtime_ms": runtime_ms,
    }
    (out / "measured.json").write_text(json.dumps(measured, indent=2))
    print(text)
    print("\nMeasured:", json.dumps(measured))


if __name__ == "__main__":
    main()
