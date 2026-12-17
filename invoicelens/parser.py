"""InvoiceLens AI - invoice text parser.

Parses the text layer of an invoice (plain text, or OCR output produced
upstream by e.g. Tesseract / Azure Document Intelligence) into structured,
validated finance data. Pure Python standard library, zero dependencies.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from datetime import date, datetime

CURRENCY_HINTS = [
    (r"\bPKR\b|\bRs\.?\b", "PKR"),
    (r"\bUSD\b|\$", "USD"),
    (r"\bAED\b", "AED"),
    (r"\bEUR\b|€", "EUR"),
    (r"\bGBP\b|£", "GBP"),
]

DATE_FORMATS = [
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y",
    "%b %d, %Y", "%B %d, %Y", "%d.%m.%Y",
]

MONEY_RE = r"[-+]?[\d,]+(?:\.\d{1,2})?"


def parse_money(raw: str | None) -> float | None:
    if raw is None:
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", str(raw).replace(",", ""))
    if cleaned in ("", "-", "."):
        return None
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def parse_date(raw: str | None) -> date | None:
    """Parse common invoice date formats. Slash dates are DD/MM/YYYY."""
    if not raw:
        return None
    text = raw.strip().strip(",")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def detect_currency(text: str) -> str | None:
    """Most frequent currency hint wins; '$' alone defaults to USD."""
    best, best_count = None, 0
    for pattern, code in CURRENCY_HINTS:
        count = len(re.findall(pattern, text))
        if count > best_count:
            best, best_count = code, count
    return best


@dataclass
class LineItem:
    description: str
    quantity: float
    unit_price: float
    amount: float


@dataclass
class Invoice:
    source: str = ""
    vendor: str | None = None
    invoice_number: str | None = None
    issue_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    line_items: list[LineItem] = field(default_factory=list)
    subtotal: float | None = None
    tax: float | None = None
    tax_rate_stated: float | None = None
    discount: float | None = None
    total: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _labelled(text: str, labels: list[str]) -> str | None:
    for label in labels:
        m = re.search(rf"(?im)^\s*{label}\s*[:#]?\s*(.+?)\s*$", text)
        if m:
            return m.group(1).strip()
    return None


def _money_after_label(text: str, labels: list[str]) -> float | None:
    for label in labels:
        m = re.search(rf"(?im)^\s*{label}[^\n:]*:\s*([^\n]+)$", text)
        if m:
            nums = re.findall(MONEY_RE, m.group(1))
            if nums:
                return parse_money(nums[-1])
    return None


ITEM_PATTERNS = [
    # 2 x Wireless Mouse @ PKR 2,500.00 = PKR 5,000.00
    re.compile(rf"^\s*([\d.]+)\s*x\s+(.+?)\s*@\s*(?:[A-Z]{{3}}|Rs\.?|[$€£])?\s*({MONEY_RE})\s*=\s*(?:[A-Z]{{3}}|Rs\.?|[$€£])?\s*({MONEY_RE})\s*$", re.I),
    # Description | 2 | 2500.00 | 5000.00
    re.compile(rf"^\s*(.+?)\s*\|\s*([\d.]+)\s*\|\s*(?:[A-Z]{{3}}|[$€£])?\s*({MONEY_RE})\s*\|\s*(?:[A-Z]{{3}}|[$€£])?\s*({MONEY_RE})\s*$"),
    # Description 2 @ 2500.00 5000.00
    re.compile(rf"^\s*(.+?)\s+([\d.]+)\s*@\s*(?:[A-Z]{{3}}|[$€£])?\s*({MONEY_RE})\s+(?:[A-Z]{{3}}|[$€£])?\s*({MONEY_RE})\s*$"),
]


def parse_line_items(lines: list[str]) -> list[LineItem]:
    items: list[LineItem] = []
    for line in lines:
        if re.match(r"(?i)\s*(subtotal|tax|vat|gst|discount|total|amount due|grand total)\b", line):
            continue
        for idx, pattern in enumerate(ITEM_PATTERNS):
            m = pattern.match(line)
            if not m:
                continue
            if idx == 0:
                qty, desc, unit, amount = m.groups()
            else:
                desc, qty, unit, amount = m.groups()
            items.append(LineItem(desc.strip(), float(qty),
                                  parse_money(unit) or 0.0,
                                  parse_money(amount) or 0.0))
            break
    return items


def parse_invoice(text: str, source: str = "") -> Invoice:
    inv = Invoice(source=source)
    lines = [ln.rstrip() for ln in text.splitlines()]

    inv.vendor = _labelled(text, [r"Vendor", r"Supplier", r"From", r"Billed by"])
    if not inv.vendor:
        for ln in lines:
            s = ln.strip()
            if s and not re.match(r"(?i)invoice\b", s):
                inv.vendor = s
                break

    num = _labelled(text, [r"Invoice\s*(?:No\.?|Number|#)", r"Invoice"])
    if num:
        m = re.search(r"[A-Za-z0-9][A-Za-z0-9\-/]*", num)
        inv.invoice_number = m.group(0) if m else num

    issue = _labelled(text, [r"Issue\s*Date", r"Invoice\s*Date", r"Date"])
    due = _labelled(text, [r"Due\s*Date", r"Payment\s*Due"])
    d = parse_date(issue) if issue else None
    inv.issue_date = d.isoformat() if d else None
    d = parse_date(due) if due else None
    inv.due_date = d.isoformat() if d else None

    inv.currency = detect_currency(text)
    inv.line_items = parse_line_items(lines)
    inv.subtotal = _money_after_label(text, [r"Subtotal", r"Sub-total"])
    inv.tax = _money_after_label(text, [r"Tax", r"VAT", r"GST", r"Sales Tax"])
    inv.discount = _money_after_label(text, [r"Discount"])
    inv.total = _money_after_label(
        text, [r"Grand Total", r"Amount Due", r"Total Due", r"Total"])

    m = re.search(r"(?im)^\s*(?:Tax|VAT|GST|Sales Tax)[^\n]*?([\d.]+)\s*%", text)
    if m:
        inv.tax_rate_stated = float(m.group(1))
    return inv
