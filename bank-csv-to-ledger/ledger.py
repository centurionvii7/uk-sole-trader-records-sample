#!/usr/bin/env python3
"""bank-csv-to-ledger: turn a UK bank CSV export into a simple review ledger.

A calculator and records helper, not tax or benefits advice.
Check GOV.UK or an adviser before you rely on any figure.

Runs offline. Standard library only. Your bank data never leaves your machine.

Usage:
  python3 ledger.py statement.csv -o ledger.csv
  python3 ledger.py statement.csv --bank monzo -o ledger.csv
  python3 ledger.py statement.csv --map date=Posted,description=Narrative,amount=Value -o ledger.csv
  python3 ledger.py a.csv b.csv -o ledger.csv      (several files, duplicates flagged)
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (D, DISCLAIMER, LEDGER_FIELDS, find_file, money, parse_date, warn)  # noqa: E402

# Header signatures (lower-cased). Built from public descriptions of each bank's export;
# banks change formats, so always use --map if detection fails or looks wrong.
BANKS = {
    "monzo": {
        "need": {"transaction id", "date", "name", "amount"},
        "date": "date", "amount": "amount", "desc": ["name", "description", "notes and #tags"],
        "hint": ["type"],
    },
    "starling": {
        "need": {"date", "counter party", "reference", "amount (gbp)"},
        "date": "date", "amount": "amount (gbp)", "desc": ["counter party", "reference"],
        "hint": ["type"],
    },
    "barclays": {
        "need": {"date", "amount", "memo"},
        "date": "date", "amount": "amount", "desc": ["memo"],
    },
    "hsbc-amount": {
        "need": {"date", "type", "description", "amount"},
        "date": "date", "amount": "amount", "desc": ["description", "type"],
    },
    "hsbc-inout": {
        "need": {"date", "description", "paid in", "paid out"},
        "date": "date", "in": "paid in", "out": "paid out", "desc": ["description", "type"],
    },
    "lloyds-halifax": {
        "need": {"transaction date", "transaction description", "debit amount", "credit amount"},
        "date": "transaction date", "in": "credit amount", "out": "debit amount",
        "desc": ["transaction description"],
    },
    "natwest-rbs": {
        "need": {"date", "type", "description", "value"},
        "date": "date", "amount": "value", "desc": ["description", "type"],
    },
}


def read_text(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def parse_amount(s):
    s = (s or "").strip().replace("£", "").replace(",", "").replace(" ", "")
    if s in ("", "-"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    v = D(s)
    return -v if neg else v


def detect(header):
    h = {c.strip().lower() for c in header}
    for name, spec in BANKS.items():
        if spec["need"] <= h:
            return name
    return None


def find_header_row(rows):
    """Skip preamble lines (some banks add account details above the table)."""
    for i, r in enumerate(rows[:15]):
        low = {c.strip().lower() for c in r}
        if any(spec["need"] <= low for spec in BANKS.values()):
            return i
    return 0


def rows_from_csv(path, bank=None, colmap=None):
    text = read_text(path)
    rows = list(csv.reader(io.StringIO(text)))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return "empty", []
    # Headerless HSBC style: date, description, amount
    first = rows[0]
    if len(first) == 3 and not colmap and not bank:
        try:
            parse_date(first[0])
            parse_amount(first[2])
            out = []
            for r in rows:
                out.append((parse_date(r[0]), r[1].strip(), parse_amount(r[2]), ""))
            return "hsbc-headerless", out
        except (ValueError, ArithmeticError):
            pass
    if colmap:
        hi = 0
        header = rows[hi]
        low = [c.strip().lower() for c in header]
        spec = {"date": colmap["date"].lower(), "desc": [colmap["description"].lower()]}
        if "amount" in colmap:
            spec["amount"] = colmap["amount"].lower()
        else:
            spec["in"] = colmap["in"].lower()
            spec["out"] = colmap["out"].lower()
        name = "custom-map"
    else:
        hi = find_header_row(rows)
        header = rows[hi]
        low = [c.strip().lower() for c in header]
        name = bank or detect(header)
        if name is None:
            raise SystemExit("Could not recognise this bank's columns: %s\nUse --map date=..,description=..,amount=.. "
                             "(or in=..,out=..)." % header)
        if name == "hsbc":
            name = "hsbc-amount" if "amount" in low else "hsbc-inout"
        spec = BANKS[name]
    idx = {c: i for i, c in enumerate(low)}

    def col(row, key):
        i = idx.get(key)
        return row[i].strip() if i is not None and i < len(row) else ""

    out = []
    for r in rows[hi + 1:]:
        if not col(r, spec["date"]):
            continue
        try:
            dt = parse_date(col(r, spec["date"]))
        except ValueError:
            warn("%s: skipped a row with an unreadable date: %r" % (Path(path).name, r[:3]))
            continue
        if "amount" in spec:
            amt = parse_amount(col(r, spec["amount"]))
        else:
            pin = parse_amount(col(r, spec["in"])) or D(0)
            pout = parse_amount(col(r, spec["out"])) or D(0)
            amt = abs(pin) - abs(pout)
        if amt is None:
            continue
        parts = [col(r, k) for k in spec["desc"] if col(r, k)]
        seen, uniq = set(), []
        for p in parts:
            if p.lower() not in seen:
                seen.add(p.lower())
                uniq.append(p)
        hint = " ".join(col(r, k) for k in spec.get("hint", []))
        out.append((dt, " | ".join(uniq), amt, hint))
    return name, out


def load_rules(here):
    with open(find_file("categories.json", here), encoding="utf-8") as f:
        return json.load(f)


def categorise(desc, amount, cfg):
    up = desc.upper()
    flags = []
    if any(w in up for w in cfg.get("transfer_words", [])):
        return "Transfer / personal (excluded)", ["Looks like a transfer between your own accounts or pots: excluded. "
                                                   "Change include/category if it is really business money"]
    sign = "in" if amount > 0 else "out"
    for rule in cfg["rules"]:
        if rule["sign"] not in (sign, "any"):
            continue
        if re.search(rule["match"], up):
            if rule.get("flag"):
                flags.append(rule["flag"])
            return rule["category"], flags
    return "UNREVIEWED", ["No rule matched: choose a category"]


def build(paths, bank=None, colmap=None):
    cfg = load_rules(__file__)
    ledger, seen = [], {}
    n = 0
    for p in paths:
        name, rows = rows_from_csv(p, bank, colmap)
        for dt, desc, amt, hint in rows:
            n += 1
            cat, flags = categorise(desc + " " + hint, amt, cfg)
            key = (dt, amt, re.sub(r"\s+", " ", desc.lower()))
            if key in seen:
                flags.append("Possible duplicate of %s" % seen[key])
            else:
                seen[key] = "T%04d" % n
            ledger.append({
                "id": "T%04d" % n, "date": dt.isoformat(), "description": desc,
                "amount": str(money(amt)), "category": cat,
                "include": "N" if cat.startswith("Transfer") else "Y",
                "flags": "; ".join(flags), "source": "%s (%s)" % (Path(p).name, name),
            })
    ledger.sort(key=lambda r: (r["date"], r["id"]))
    return ledger


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bank CSV to a review ledger. " + DISCLAIMER)
    ap.add_argument("csv", nargs="+")
    ap.add_argument("-o", "--output", default="ledger.csv")
    ap.add_argument("--bank", choices=["monzo", "starling", "barclays", "hsbc", "lloyds-halifax", "natwest-rbs"])
    ap.add_argument("--map", help="date=COL,description=COL,amount=COL  or  date=COL,description=COL,in=COL,out=COL")
    a = ap.parse_args(argv)
    colmap = dict(kv.split("=", 1) for kv in a.map.split(",")) if a.map else None
    led = build(a.csv, a.bank, colmap)
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        w.writerows(led)
    todo = sum(1 for r in led if r["category"] == "UNREVIEWED")
    flagged = sum(1 for r in led if r["flags"])
    print("Wrote %d rows to %s. %d need a category, %d have flags to read." % (len(led), a.output, todo, flagged))
    print("Open the file, fix categories, set include=N for personal rows, then run the other tools.")
    print(DISCLAIMER)


if __name__ == "__main__":
    main()
