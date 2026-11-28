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
UC_ONLY_CATEGORIES = {"Income Tax / NI paid (UC only)", "Pension contribution (UC only)"}
EXCLUDED_CATEGORIES = {"Transfer / personal (excluded)"}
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


def is_hmrc_expense(r):
    return (r["amount"] < 0 and r["category"] not in INCOME_CATEGORIES
            and r["category"] not in UC_ONLY_CATEGORIES
            and r["category"] != "UNREVIEWED")


def unreviewed(rows):
    return [r for r in included(rows) if r["category"] == "UNREVIEWED"]


def tax_year_bounds(start_year):
    """Tax year that starts on 6 April of start_year."""
    return date(start_year, 4, 6), date(start_year + 1, 4, 5)


def out(*a):
    print(*a)


def warn(msg):
    print("WARNING: " + msg, file=sys.stderr)
