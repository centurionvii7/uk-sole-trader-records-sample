"""Shared helpers for the UK Sole-Trader Records pack.

A calculator and records helper, not tax or benefits advice.
Check GOV.UK or an adviser before relying on any figure.
Standard library only. Nothing is sent anywhere.
"""
import csv
import json
import sys
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DISCLAIMER = ("NOTE: records helper and calculator, not tax or benefits advice. "
              "Check GOV.UK or an adviser before you rely on any figure.")

LEDGER_FIELDS = ["id", "date", "description", "amount", "category", "include",
                 "flags", "source"]

# Categories that only matter for Universal Credit reporting (not HMRC trading expenses).
UC_ONLY_CATEGORIES = {"Income Tax / NI paid (UC only)", "Pension contribution (UC only)",
                     "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)"}
EXCLUDED_CATEGORIES = {"Transfer / personal (excluded)"}
# Never an allowable expense for UC (reg 58(3)(c): repayment of loan capital) or for tax. Excluded from every total.
NOT_EXPENSE_CATEGORIES = {"Loan capital repayment (not an expense)"}
TAXNI_CATEGORY = "Income Tax / NI paid (UC only)"
PENSION_CATEGORY = "Pension contribution (UC only)"
VAT_HMRC_CATEGORY = "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)"
INCOME_CATEGORIES = {"Turnover (sales and fees)", "Other business income"}


def D(x):
    return Decimal(str(x))


def money(x):
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def parse_date(text):
    """Parse UK-style dates. Always day-first. Never guesses US month-first."""
    t = text.strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%d %b %Y", "%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y",
                "%d %B %Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    raise ValueError("Unrecognised date %r (expected day-first, e.g. 31/12/2026)" % text)


def find_file(name, here, extra=()):
    """Find a data file next to a script, or in ../../rates, or in extra dirs."""
    here = Path(here).resolve().parent
    for d in [here, here.parent.parent / "rates", here.parent / "rates", *map(Path, extra)]:
        p = d / name
        if p.exists():
            return p
    raise FileNotFoundError("Cannot find %s near %s" % (name, here))


def load_rates(here):
    with open(find_file("rates-2026-27.json", here), encoding="utf-8") as f:
        return json.load(f)


def read_ledger(path):
    """Read a ledger CSV written by bank-csv-to-ledger (or hand edited)."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if not r.get("date"):
                continue
            rows.append({
                "id": r.get("id", ""),
                "date": parse_date(r["date"]),
                "description": r.get("description", ""),
                "amount": D(r["amount"]),
                "category": (r.get("category") or "UNREVIEWED").strip(),
                "include": (r.get("include") or "Y").strip().upper(),
                "flags": r.get("flags", ""),
                "source": r.get("source", ""),
            })
    return rows


def included(rows):
    return [r for r in rows if r["include"] == "Y" and r["category"] not in EXCLUDED_CATEGORIES]


def is_income(r):
    return r["amount"] > 0 and r["category"] in INCOME_CATEGORIES


def is_expense_category(r):
    """True if the row sits in an expense category (it is not income, UC-only, excluded or unreviewed)."""
    return (r["category"] not in INCOME_CATEGORIES
            and r["category"] not in UC_ONLY_CATEGORIES
            and r["category"] not in NOT_EXPENSE_CATEGORIES
            and r["category"] != "UNREVIEWED")


def expense_amount(r):
    """Net expense for a row in an expense category: a payment out is positive, a refund is negative."""
    return -r["amount"]


def is_hmrc_expense(r):
    """A payment out in an expense category."""
    return r["amount"] < 0 and is_expense_category(r)


def is_expense_refund(r):
    """A positive amount in an expense category, e.g. a supplier refund. Never silently dropped."""
    return r["amount"] > 0 and is_expense_category(r)


def is_tax_refund(r):
    """A positive amount in the UC-only tax/NI category, e.g. an HMRC refund. UC receipts include it (reg 57(4))."""
    return r["amount"] > 0 and r["category"] == TAXNI_CATEGORY


def is_vat_refund(r):
    """A VAT repayment from HMRC. UC receipts include refunds of VAT relating to the trade (reg 57(4))."""
    return r["amount"] > 0 and r["category"] == VAT_HMRC_CATEGORY


def is_vat_payment(r):
    """VAT paid to HMRC. For UC this is only deducted if the user reports VAT-inclusive earnings (default off)."""
    return r["amount"] < 0 and r["category"] == VAT_HMRC_CATEGORY


def is_ignored_positive(r):
    """Positive rows that no total uses (e.g. a pension refund). Counted so a warning can be printed."""
    return r["amount"] > 0 and r["category"] == PENSION_CATEGORY


def is_ignored_income_outflow(r):
    """Negative rows in an income category (e.g. a customer refund). Not counted: the user must review them."""
    return r["amount"] < 0 and r["category"] in INCOME_CATEGORIES


def unreviewed(rows):
    return [r for r in included(rows) if r["category"] == "UNREVIEWED"]


def tax_year_bounds(start_year):
    """Tax year that starts on 6 April of start_year."""
    return date(start_year, 4, 6), date(start_year + 1, 4, 5)


def out(*a):
    print(*a)


def warn(msg):
    print("WARNING: " + msg, file=sys.stderr)
