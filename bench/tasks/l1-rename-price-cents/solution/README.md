# shoplib

A small inventory, pricing and order library with a tiny command-line tool.
Standard library only, Python 3.11.

- `shoplib/inventory.py` - products and stock levels
- `shoplib/pricing.py` - discounts and tax
- `shoplib/orders.py` - placing and cancelling orders
- `shoplib/csvio.py` - catalog and order CSV import/export
- `shoplib/report.py` - plain-text sales and stock reports
- `shoplib/cli.py` - `python -m shoplib --catalog catalog.csv list|value|add|order`

All money is integer cents. Run the tests with:

    python3 -m unittest discover -s tests -t .

## Catalog CSV format

The catalog file has the columns `sku,name,list_price,quantity`. `list_price` is a
decimal amount in dollars (for example `8.50`) and is stored on `Product` as
`list_price_cents`. Files written by older versions use the header `price` instead
of `list_price`; they are still read, and the next save writes the new header.
