"""Batch outputs: JSON, CSV, Markdown validation report, chart, CLI image."""
from __future__ import annotations

import csv
import io
import json
from collections import Counter
from datetime import date
from pathlib import Path

from .analysis import aging_bucket, days_overdue, find_duplicates, validate
from .parser import Invoice


def analyse(invoices: list[Invoice], reference: date) -> dict:
    rows = []
    for inv in invoices:
        v = validate(inv)
        rows.append({
            "invoice": inv.to_dict(),
            "verdict": v.verdict,
            "checks": v.checks,
            "tax_rate_inferred": v.tax_rate_inferred,
            "aging_bucket": aging_bucket(inv, reference),
            "days_overdue": days_overdue(inv, reference),
        })
    return {"reference_date": reference.isoformat(), "invoices": rows,
            "duplicates": find_duplicates(invoices)}


def summary_csv(result: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["source", "vendor", "invoice_number", "issue_date", "due_date",
                "currency", "line_items", "subtotal", "tax", "discount",
                "total", "tax_rate_inferred_pct", "verdict", "aging_bucket",
                "days_overdue"])
    for r in result["invoices"]:
        i = r["invoice"]
        w.writerow([i["source"], i["vendor"], i["invoice_number"],
                    i["issue_date"], i["due_date"], i["currency"],
                    len(i["line_items"]), i["subtotal"], i["tax"],
                    i["discount"], i["total"], r["tax_rate_inferred"],
                    r["verdict"], r["aging_bucket"], r["days_overdue"]])
    return buf.getvalue()


def validation_report_md(result: dict) -> str:
    lines = ["# InvoiceLens AI — Validation Report", "",
             f"Reference date for aging: **{result['reference_date']}**", ""]
    for r in result["invoices"]:
        i = r["invoice"]
        lines += [f"## {i['vendor']} — {i['invoice_number']} "
                  f"({i['currency']} {i['total']}) — {r['verdict']}", "",
                  f"- Source: `{i['source']}` · Due: {i['due_date']} · "
                  f"Aging: {r['aging_bucket']} "
                  f"({r['days_overdue']} days overdue)",
                  f"- Inferred tax rate: {r['tax_rate_inferred']}%", "",
                  "| Check | Status | Expected | Stated | Discrepancy |",
                  "|---|---|---|---|---|"]
        for c in r["checks"]:
            lines.append(f"| {c['check']} | {c['status']} | {c['expected']} "
                         f"| {c['stated']} | {c['discrepancy']} |")
        lines.append("")
    lines += ["## Duplicate detection", ""]
    if result["duplicates"]:
        for d in result["duplicates"]:
            names = [result["invoices"][i]["invoice"]["source"]
                     for i in d["invoices"]]
            lines.append(f"- **{d['type']}**: {', '.join(names)}")
    else:
        lines.append("- No duplicates found.")
    return "\n".join(lines) + "\n"


def chart_png(result: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    verdicts = Counter(r["verdict"] for r in result["invoices"])
    buckets = ["current", "1-30 days overdue", "31-60 days overdue",
               "60+ days overdue"]
    aging = Counter(r["aging_bucket"] for r in result["invoices"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    fig.patch.set_facecolor("#0b1220")
    for ax in axes:
        ax.set_facecolor("#0b1220")
        ax.tick_params(colors="#cbd5e1")
        for spine in ax.spines.values():
            spine.set_color("#334155")
    colors = {"PASS": "#22c55e", "WARN": "#f59e0b", "FAIL": "#ef4444"}
    keys = [k for k in ("PASS", "WARN", "FAIL") if verdicts.get(k)]
    axes[0].bar(keys, [verdicts[k] for k in keys],
                color=[colors[k] for k in keys])
    axes[0].set_title("Arithmetic validation verdicts", color="#f8fafc")
    axes[0].set_ylabel("Invoices", color="#cbd5e1")
    axes[1].barh(buckets, [aging.get(b, 0) for b in buckets],
                 color=["#38bdf8", "#f59e0b", "#fb923c", "#ef4444"])
    axes[1].set_title(f"Aging vs {result['reference_date']}", color="#f8fafc")
    axes[1].set_xlabel("Invoices", color="#cbd5e1")
    for ax in axes:
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            label.set_color("#cbd5e1")
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)


def cli_screenshot_png(text: str, path: Path) -> None:
    """Render the real CLI output text as a dark terminal image (PIL)."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    font = ImageFont.truetype(font_path, 21)
    title_font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 22)
    lines = text.rstrip("\n").splitlines()
    width = max(900, int(max(len(ln) for ln in lines) * 12.7) + 56)
    height = 64 + len(lines) * 29 + 28
    img = Image.new("RGB", (width, height), (11, 18, 32))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, width - 8, height - 8], 16,
                        outline=(56, 189, 248), width=2)
    d.text((28, 22), "InvoiceLens AI — real CLI output",
           font=title_font, fill=(56, 189, 248))
    y = 64
    for ln in lines:
        color = (248, 250, 252)
        if "FAIL" in ln or "DUPLICATE" in ln:
            color = (248, 113, 113)
        elif "PASS" in ln:
            color = (74, 222, 128)
        elif "WARN" in ln or "overdue" in ln:
            color = (251, 191, 36)
        d.text((28, y), ln, font=font, fill=color)
        y += 29
    img.save(path)


def write_outputs(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "invoices.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8")
    (out_dir / "summary.csv").write_text(summary_csv(result), encoding="utf-8")
    (out_dir / "validation_report.md").write_text(
        validation_report_md(result), encoding="utf-8")
    chart_png(result, out_dir / "validation_chart.png")
