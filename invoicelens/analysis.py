"""Validation, duplicate detection and aging for parsed invoices."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .parser import Invoice

EXACT_TOL = 0.02  # rounding tolerance


def _warn_threshold(total: float | None) -> float:
    return max(1.00, 0.001 * abs(total or 0))


@dataclass
class Validation:
    verdict: str  # PASS | WARN | FAIL
    checks: list[dict] = field(default_factory=list)
    tax_rate_inferred: float | None = None


def validate(inv: Invoice) -> Validation:
    checks: list[dict] = []

    def check(name: str, expected: float | None, stated: float | None):
        if expected is None or stated is None:
            checks.append({"check": name, "status": "SKIP",
                           "expected": expected, "stated": stated,
                           "discrepancy": None})
            return
        diff = round(stated - expected, 2)
        if abs(diff) <= EXACT_TOL:
            status = "OK"
        elif abs(diff) <= _warn_threshold(inv.total):
            status = "WARN"
        else:
            status = "FAIL"
        checks.append({"check": name, "status": status,
                       "expected": round(expected, 2), "stated": stated,
                       "discrepancy": diff})

    for i, item in enumerate(inv.line_items, 1):
        check(f"line {i} qty x unit price",
              round(item.quantity * item.unit_price, 2), item.amount)
    if inv.line_items:
        check("line items sum vs subtotal",
              round(sum(i.amount for i in inv.line_items), 2), inv.subtotal)
    if inv.subtotal is not None:
        expected_total = inv.subtotal + (inv.tax or 0) - (inv.discount or 0)
        check("subtotal + tax - discount vs total",
              round(expected_total, 2), inv.total)

    missing = [f for f in ("vendor", "invoice_number", "due_date",
                           "currency", "total") if not getattr(inv, f)]
    if missing:
        checks.append({"check": "required fields", "status": "WARN",
                       "expected": None, "stated": None, "discrepancy": None,
                       "missing": missing})

    statuses = {c["status"] for c in checks}
    verdict = "FAIL" if "FAIL" in statuses else \
        "WARN" if "WARN" in statuses else "PASS"

    inferred = None
    if inv.tax is not None and inv.subtotal:
        # Tax is conventionally charged on the subtotal before discount.
        inferred = round(inv.tax / inv.subtotal * 100, 2)
    return Validation(verdict=verdict, checks=checks,
                      tax_rate_inferred=inferred)


def find_duplicates(invoices: list[Invoice]) -> list[dict]:
    """Exact duplicates (vendor+number) and fingerprint matches
    (same total + due date under a different identity)."""
    groups: list[dict] = []
    by_identity: dict[tuple, list[int]] = {}
    by_fingerprint: dict[tuple, list[int]] = {}
    for i, inv in enumerate(invoices):
        vendor = (inv.vendor or "").strip().lower()
        if vendor and inv.invoice_number:
            by_identity.setdefault((vendor, inv.invoice_number.lower()),
                                   []).append(i)
        if inv.total is not None and inv.due_date:
            by_fingerprint.setdefault((inv.total, inv.due_date, inv.currency),
                                      []).append(i)
    seen: set[tuple] = set()
    for key, idxs in by_identity.items():
        if len(idxs) > 1:
            groups.append({"type": "exact vendor+number", "key": list(key),
                           "invoices": idxs})
            seen.add(tuple(idxs))
    for key, idxs in by_fingerprint.items():
        if len(idxs) > 1 and tuple(idxs) not in seen:
            groups.append({"type": "same total+due-date fingerprint",
                           "key": [str(k) for k in key], "invoices": idxs})
    return groups


def aging_bucket(inv: Invoice, reference: date) -> str:
    if not inv.due_date:
        return "unknown"
    overdue = (reference - date.fromisoformat(inv.due_date)).days
    if overdue <= 0:
        return "current"
    if overdue <= 30:
        return "1-30 days overdue"
    if overdue <= 60:
        return "31-60 days overdue"
    return "60+ days overdue"


def days_overdue(inv: Invoice, reference: date) -> int | None:
    if not inv.due_date:
        return None
    return max(0, (reference - date.fromisoformat(inv.due_date)).days)
