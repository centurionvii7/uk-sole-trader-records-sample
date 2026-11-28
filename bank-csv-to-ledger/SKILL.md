---
name: bank-csv-to-ledger
description: Turn a UK bank CSV export (Monzo, Starling, Barclays, HSBC, Lloyds/Halifax, NatWest/RBS, or any CSV with a column map) into a simple review ledger for a sole trader, offline. Use when the user wants to categorise bank transactions for self-employment records. A records helper, not tax or benefits advice.
---

# bank-csv-to-ledger

A calculator and records helper, not tax or benefits advice. Check GOV.UK or an adviser.

## Steps
1. Ask the user for the bank CSV path. Never upload it anywhere. Run everything locally.
2. Run: `python3 ledger.py STATEMENT.csv -o ledger.csv` (add `--bank monzo|starling|barclays|hsbc|lloyds-halifax|natwest-rbs` if detection fails, or `--map date=COL,description=COL,amount=COL`, or `in=COL,out=COL` for two-column layouts).
3. Open `ledger.csv` with the user. For every row with category `UNREVIEWED` or a `flags` note, ask the user to choose the category. Never decide for them.
4. Set `include=N` for personal rows and transfers. Money moved between the user's own accounts is not income.
   - Repayments of business loan capital are filed as "Loan capital repayment (not an expense)" and left out of totals; ask the user to split out any interest as "Loan interest".
   - Refunds received are flagged: a supplier refund takes the same category as the original cost so it nets off; a refund of income tax or NI is kept in the UC-only tax category; a VAT repayment from HMRC uses "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)". Unregistered traders should leave VAT on purchases in the original expense category.
5. Dates are always read day-first. Check the first few rows against the statement.
6. Edit `categories.json` to teach it the user's regular suppliers. Matches are suggestions only.

## Rules for the agent
- Do not give tax or benefits advice. Say what the tool does and point to GOV.UK.
- Do not guess a category for an unknown row. Leave it UNREVIEWED.
- Keep the user's data on their machine.
