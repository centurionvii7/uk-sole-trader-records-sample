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


if __name__ == "__main__":
    unittest.main()
