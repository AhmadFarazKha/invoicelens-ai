import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from invoicelens.analysis import aging_bucket, find_duplicates, validate
from invoicelens.parser import (detect_currency, parse_date, parse_invoice,
                                parse_money)
from invoicelens.report import analyse, summary_csv, validation_report_md

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
REF = date(2026, 12, 17)


def load(name):
    return parse_invoice((EXAMPLES / name).read_text(encoding="utf-8"), name)


class TestPrimitives(unittest.TestCase):
    def test_money_with_commas(self):
        self.assertEqual(parse_money("PKR 23,482.00"), 23482.00)

    def test_money_invalid(self):
        self.assertIsNone(parse_money("n/a"))

    def test_date_iso(self):
        self.assertEqual(parse_date("2026-11-25"), date(2026, 11, 25))

    def test_date_slash_day_first(self):
        self.assertEqual(parse_date("30/09/2026"), date(2026, 9, 30))

    def test_date_long_form(self):
        self.assertEqual(parse_date("01 Dec 2026"), date(2026, 12, 1))

    def test_date_us_form(self):
        self.assertEqual(parse_date("Jan 4, 2027"), date(2027, 1, 4))

    def test_currency_codes_and_symbols(self):
        self.assertEqual(detect_currency("Total: AED 5,900"), "AED")
        self.assertEqual(detect_currency("Total: €658.30"), "EUR")
        self.assertEqual(detect_currency("Total: £99.00"), "GBP")
        self.assertEqual(detect_currency("Total: Rs 41,300"), "PKR")
        self.assertEqual(detect_currency("Total: $140.00"), "USD")


class TestParsing(unittest.TestCase):
    def test_vendor_and_number(self):
        inv = load("01-techsupply-pkr.txt")
        self.assertEqual(inv.vendor, "TechSupply Pakistan (Pvt) Ltd")
        self.assertEqual(inv.invoice_number, "INV-2026-1001")

    def test_vendor_fallback_first_line(self):
        self.assertEqual(load("05-printworks-overdue.txt").vendor,
                         "PrintWorks Studio")

    def test_line_items_at_pattern(self):
        inv = load("01-techsupply-pkr.txt")
        self.assertEqual(len(inv.line_items), 3)
        self.assertEqual(inv.line_items[0].description, "Wireless Mouse")
        self.assertEqual(inv.line_items[0].amount, 5000.00)

    def test_line_items_pipe_pattern(self):
        inv = load("02-cloudhost-usd.txt")
        self.assertEqual(len(inv.line_items), 2)
        self.assertEqual(inv.line_items[1].quantity, 2)

    def test_line_items_bare_pattern(self):
        inv = load("04-gulf-logistics-aed.txt")
        self.assertEqual(len(inv.line_items), 2)
        self.assertEqual(inv.line_items[1].unit_price, 650.00)

    def test_totals_and_stated_tax_rate(self):
        inv = load("06-eurosoft-eur.txt")
        self.assertEqual((inv.subtotal, inv.tax, inv.discount, inv.total),
                         (570.00, 108.30, 20.00, 658.30))
        self.assertEqual(inv.tax_rate_stated, 19.0)

    def test_amount_due_label(self):
        self.assertEqual(load("02-cloudhost-usd.txt").total, 140.00)


class TestValidation(unittest.TestCase):
    def test_clean_invoice_passes(self):
        self.assertEqual(validate(load("01-techsupply-pkr.txt")).verdict, "PASS")

    def test_discount_invoice_passes(self):
        self.assertEqual(validate(load("06-eurosoft-eur.txt")).verdict, "PASS")

    def test_arithmetic_mismatch_fails_with_exact_discrepancy(self):
        v = validate(load("04-gulf-logistics-aed.txt"))
        self.assertEqual(v.verdict, "FAIL")
        bad = [c for c in v.checks if c["status"] == "FAIL"]
        self.assertEqual(bad[0]["discrepancy"], 335.00)

    def test_small_rounding_difference_warns(self):
        text = (EXAMPLES / "01-techsupply-pkr.txt").read_text()
        inv = parse_invoice(text.replace("23,482.00", "23,482.50"))
        self.assertEqual(validate(inv).verdict, "WARN")

    def test_tax_rate_inference(self):
        self.assertEqual(
            validate(load("01-techsupply-pkr.txt")).tax_rate_inferred, 18.0)
        self.assertEqual(
            validate(load("04-gulf-logistics-aed.txt")).tax_rate_inferred, 5.0)

    def test_missing_fields_warn(self):
        inv = parse_invoice("Vendor: X\nTotal: $10.00\n")
        self.assertEqual(validate(inv).verdict, "WARN")


class TestBatch(unittest.TestCase):
    def setUp(self):
        self.invoices = [load(p.name) for p in sorted(EXAMPLES.glob("*.txt"))]

    def test_exact_duplicate_found(self):
        dups = find_duplicates(self.invoices)
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["type"], "exact vendor+number")

    def test_fingerprint_duplicate_found(self):
        a = parse_invoice("Vendor: A\nInvoice No: 1\nDue Date: 2026-12-31\n"
                          "Total: $500.00\n")
        b = parse_invoice("Vendor: B\nInvoice No: 2\nDue Date: 2026-12-31\n"
                          "Total: $500.00\n")
        dups = find_duplicates([a, b])
        self.assertEqual(dups[0]["type"], "same total+due-date fingerprint")

    def test_aging_buckets(self):
        self.assertEqual(aging_bucket(load("01-techsupply-pkr.txt"), REF),
                         "current")
        self.assertEqual(aging_bucket(load("04-gulf-logistics-aed.txt"), REF),
                         "1-30 days overdue")
        self.assertEqual(aging_bucket(load("05-printworks-overdue.txt"), REF),
                         "60+ days overdue")

    def test_aging_31_60(self):
        inv = parse_invoice("Vendor: A\nDue Date: 2026-11-01\nTotal: $1\n")
        self.assertEqual(aging_bucket(inv, REF), "31-60 days overdue")

    def test_reports_render(self):
        result = analyse(self.invoices, REF)
        self.assertIn("INV-2026-1001", summary_csv(result))
        self.assertIn("DUPLICATE".lower(), validation_report_md(result).lower())


if __name__ == "__main__":
    unittest.main()
