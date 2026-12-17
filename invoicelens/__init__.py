"""InvoiceLens AI — structured, validated invoice data from invoice text."""
from .parser import Invoice, LineItem, parse_invoice
from .analysis import validate, find_duplicates, aging_bucket

__all__ = ["Invoice", "LineItem", "parse_invoice", "validate",
           "find_duplicates", "aging_bucket"]
__version__ = "1.0.0"
