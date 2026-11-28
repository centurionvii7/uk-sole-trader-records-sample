"""Tests for the free sample. Synthetic data only. Run from the repo root:
    python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "sample-data"
sys.path.insert(0, str(ROOT / "bank-csv-to-ledger"))
import common  # noqa: E402
import ledger  # noqa: E402


def led(name, **kw):
    return ledger.build([str(DATA / name)], **kw)


def row(rows, text):
    return [r for r in rows if text.lower() in r["description"].lower()][0]


class SampleTests(unittest.TestCase):
    def test_monzo(self):
        r = led("monzo.csv")
        self.assertEqual(len(r), 5)
        self.assertEqual(row(r, "Royal Mail")["amount"], "-8.45")
        self.assertEqual(row(r, "Holiday Pot")["include"], "N")
        self.assertEqual(row(r, "Pretend Fabrics")["category"], "UNREVIEWED")

    def test_starling(self):
        r = led("starling.csv")
        self.assertEqual(row(r, "Saving Space")["include"], "N")
        self.assertEqual(row(r, "Mystery")["category"], "UNREVIEWED")

    def test_barclays_and_preamble(self):
        self.assertEqual(len(led("barclays.csv")), 5)
        self.assertEqual(len(led("barclays_preamble.csv")), 1)

    def test_hsbc_three_layouts(self):
        self.assertEqual(row(led("hsbc_amount.csv"), "BT GROUP")["amount"], "-30.00")
        self.assertEqual(row(led("hsbc_inout.csv"), "PARCELFORCE")["amount"], "-11.00")
        self.assertEqual(len(led("hsbc_headerless.csv")), 3)

    def test_lloyds_natwest(self):
        self.assertEqual(row(led("lloyds.csv"), "STAPLES")["amount"], "-15.30")
        self.assertEqual(row(led("natwest.csv"), "GOOGLE ADS")["category"], "Advertising and marketing")

    def test_custom_map(self):
        r = ledger.build([str(DATA / "starling.csv")],
                         colmap={"date": "Date", "description": "Counter Party", "amount": "Amount (GBP)"})
        self.assertEqual(len(r), 5)

    def test_dates_day_first(self):
        self.assertEqual(common.parse_date("05/01/2026"), date(2026, 1, 5))

    def test_duplicates_flagged(self):
        r = ledger.build([str(DATA / "barclays.csv")] * 2)
        self.assertTrue(any("Possible duplicate" in x["flags"] for x in r))


class ReviewFixTests(unittest.TestCase):
    """Loan capital and refund categorisation (UC regulations 57(4) and 58(3)(c))."""

    def cat(self, desc, amount):
        cfg = ledger.load_rules(ROOT / "bank-csv-to-ledger" / "ledger.py")
        return ledger.categorise(desc, common.D(amount), cfg)[0]

    def test_loan_capital_is_not_an_expense_category(self):
        self.assertEqual(self.cat("FUNDING CIRCLE LOAN REPAYMENT", "-200"), "Loan capital repayment (not an expense)")
        self.assertIn("Loan capital repayment (not an expense)", common.NOT_EXPENSE_CATEGORIES)
        r = {"amount": common.D("-200"), "category": "Loan capital repayment (not an expense)"}
        self.assertFalse(common.is_hmrc_expense(r))
        self.assertFalse(common.is_expense_category(r))

    def test_loan_interest_stays_an_expense(self):
        self.assertEqual(self.cat("LOAN INTEREST", "-20"), "Loan interest")

    def test_refunds_are_flagged_not_dropped(self):
        self.assertEqual(self.cat("HMRC VAT REFUND", "80"), "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)")
        self.assertEqual(self.cat("VAT CUMBERNAULD", "-120"), "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)")
        self.assertEqual(self.cat("HMRC TAX REFUND", "80"), "Income Tax / NI paid (UC only)")
        self.assertIn("VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)", common.UC_ONLY_CATEGORIES)
        self.assertEqual(self.cat("SUPPLIER REFUND", "50"), "UNREVIEWED")
        self.assertEqual(self.cat("HMRC CHILD BENEFIT", "50"), "UNREVIEWED")
        refund = {"amount": common.D("50"), "category": "Cost of goods bought for resale"}
        self.assertTrue(common.is_expense_refund(refund))
        self.assertTrue(common.is_tax_refund({"amount": common.D("80"), "category": "Income Tax / NI paid (UC only)"}))

    def test_readme_and_disclaimer_wording(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("not tax or benefits advice", readme)
        self.assertIn("announced, not law", readme)
        self.assertIn("statutory rights", readme)
        self.assertIn("statutory rights", (ROOT / "DISCLAIMER.md").read_text())


if __name__ == "__main__":
    unittest.main()
