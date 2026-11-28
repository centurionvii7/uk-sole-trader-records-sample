# uk-bank-csv-to-ledger (free sample)

**A calculator and records helper, not tax or benefits advice. Check GOV.UK or an adviser before you rely on any figure.**

Turn a UK bank CSV export into a simple review ledger for sole-trader record keeping. It runs on your own computer, offline, with the Python standard library only. Your bank data never leaves your machine.

Supports (from public descriptions of each bank's export): Monzo, Starling, Barclays, HSBC (three layouts, including headerless), Lloyds/Halifax, NatWest/RBS, plus any other CSV with a column map. Banks change their exports, so check the first few rows against your statement. The sample data in `sample-data/` is entirely invented.

## Use

```bash
python3 bank-csv-to-ledger/ledger.py sample-data/monzo.csv -o ledger.csv
python3 bank-csv-to-ledger/ledger.py my-statement.csv --bank starling -o ledger.csv
python3 bank-csv-to-ledger/ledger.py statement.csv --map date=Posted,description=Narrative,amount=Value -o ledger.csv
python3 bank-csv-to-ledger/ledger.py statement.csv --map date=Date,description=Details,in=Paid_In,out=Paid_Out -o ledger.csv
```

Tested on Python 3.13 (standard library only). Open `ledger.csv` in a spreadsheet and:

1. Read every row marked `UNREVIEWED` or with a `flags` note, and choose the category yourself. The tool never guesses an unknown row.
2. Set `include` to `N` for personal rows. Transfers between your own accounts and pots are excluded by default. Change that if the money really was business income.
3. Edit `bank-csv-to-ledger/categories.json` to teach it your regular suppliers. Matches are suggestions only.
4. Repayments of loan capital are filed as "Loan capital repayment (not an expense)" because they are not an allowable expense for Universal Credit (regulation 58(3)(c): https://www.legislation.gov.uk/uksi/2013/376/regulation/58) or tax. Split out any interest as "Loan interest". Refunds are flagged for you to categorise: a supplier refund should take the same category as the original cost; a refund of income tax or NI uses the UC-only tax category; a VAT repayment from HMRC uses "VAT paid to / repaid by HMRC (UC only, VAT-inclusive reporting)". A refund of tax, VAT or NI relating to the trade counts as a receipt for Universal Credit (regulation 57(4): https://www.legislation.gov.uk/uksi/2013/376/regulation/57). Unregistered traders should leave VAT on purchases in the original expense category; VAT paid to HMRC is not a tax expense.
5. For Universal Credit and tax, record marketplace sales (eBay, Etsy, PayPal) at their gross amount and the fees as expenses, because payouts arrive net of fees.

Dates are always read day-first (UK style). Possible duplicates are flagged, never deleted.

### As an agent skill
`bank-csv-to-ledger/SKILL.md` is written so an AI coding agent (for example one that reads `SKILL.md` files) can run the tool with you. Copy the folder into your agent's skills folder. Keep the data local.

## Category names
Category labels follow Self Assessment-style headings (for example "Cost of goods bought for resale", "Phone, stationery and office costs"). They are labels to help you sort, not a statement of what is allowable. Rules for what you can claim are on GOV.UK.

## Useful GOV.UK pages (rules change: check them yourself)
- Making Tax Digital for Income Tax, who needs to sign up and when: https://www.gov.uk/guidance/sign-up-for-making-tax-digital-for-income-tax
- Sending quarterly updates (update periods and deadlines): https://www.gov.uk/guidance/use-making-tax-digital-for-income-tax/send-quarterly-updates
- Trading allowance (£1,000 for 2026-27; £3,000 from 6 April 2027 is announced, not law): https://www.gov.uk/guidance/tax-free-allowances-on-property-and-trading-income
- Self-employment and Universal Credit (monthly assessment periods, reporting): https://www.gov.uk/self-employment-and-universal-credit
- Expenses you can report to Universal Credit if self-employed: https://www.gov.uk/government/publications/universal-credit-for-the-self-employed/business-expenses-you-can-report-to-universal-credit-if-you-are-self-employed

This sample makes no tax or benefit calculations. It only sorts transactions into a ledger.

## Tests
```bash
python3 -m unittest discover -s tests -v
```

## Limits
- It does not file anything with HMRC or report anything to the DWP.
- Provided "as is" with no warranty beyond what the law requires. This does not affect your statutory rights. You are responsible for the accuracy of your own records and reports.
- Categories are as you choose them: the tool does not decide what is allowable.
- See `DISCLAIMER.md`.

## Licence
MIT. See `LICENSE`.
