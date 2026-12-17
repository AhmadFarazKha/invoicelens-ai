"""Command-line interface: single invoice file or a batch directory."""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .parser import parse_invoice
from .report import analyse, cli_screenshot_png, write_outputs


def load_invoices(path: Path):
    files = sorted(path.glob("*.txt")) if path.is_dir() else [path]
    return [parse_invoice(f.read_text(encoding="utf-8"), source=f.name)
            for f in files]


def render_summary(result: dict) -> str:
    lines = [f"InvoiceLens AI — {len(result['invoices'])} invoice(s), "
             f"reference date {result['reference_date']}", ""]
    for r in result["invoices"]:
        i = r["invoice"]
        lines.append(
            f"[{r['verdict']}] {i['vendor']} {i['invoice_number']} "
            f"{i['currency']} {i['total']:,.2f} due {i['due_date']} "
            f"({r['aging_bucket']})")
        for c in r["checks"]:
            if c["status"] in ("FAIL", "WARN") and c["discrepancy"] is not None:
                lines.append(f"       {c['check']}: expected {c['expected']:,.2f}, "
                             f"stated {c['stated']:,.2f}, "
                             f"discrepancy {c['discrepancy']:+,.2f}")
    lines.append("")
    if result["duplicates"]:
        for d in result["duplicates"]:
            names = [result["invoices"][i]["invoice"]["source"]
                     for i in d["invoices"]]
            lines.append(f"DUPLICATE ({d['type']}): {', '.join(names)}")
    else:
        lines.append("No duplicates found.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="invoicelens",
        description="Parse invoice text into structured, validated finance data.")
    p.add_argument("path", help="invoice .txt file or directory of .txt files")
    p.add_argument("--reference-date", default=date.today().isoformat(),
                   help="aging reference date YYYY-MM-DD (default: today)")
    p.add_argument("--out", default="outputs", help="output directory")
    p.add_argument("--screenshot", action="store_true",
                   help="also render CLI output to outputs/cli_output.png")
    args = p.parse_args(argv)

    invoices = load_invoices(Path(args.path))
    if not invoices:
        print("No .txt invoices found.", file=sys.stderr)
        return 1
    result = analyse(invoices, date.fromisoformat(args.reference_date))
    text = render_summary(result)
    print(text)
    out = Path(args.out)
    write_outputs(result, out)
    if args.screenshot:
        cli_screenshot_png(text, out / "cli_output.png")
    print(f"\nWrote invoices.json, summary.csv, validation_report.md, "
          f"validation_chart.png to {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
