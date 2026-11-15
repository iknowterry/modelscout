import contextlib
import dataclasses
import io
import os
import pathlib
import re
import tempfile
import unittest

from shoplib import cli, csvio
from shoplib.errors import ValidationError
from shoplib.inventory import Inventory
from shoplib.models import OrderLine, Product
from shoplib.orders import OrderService

ROOT = pathlib.Path(__file__).resolve().parents[1]
OLD_NAME = re.compile(r"\bprice_cents\b")


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class RenameTests(unittest.TestCase):
    def test_product_field_renamed(self):
        names = [f.name for f in dataclasses.fields(Product)]
        self.assertEqual(names, ["sku", "name", "list_price_cents", "quantity", "category"])
        product = Product("A1", "Pie", list_price_cents=850, quantity=3)
        self.assertEqual(product.list_price_cents, 850)
        self.assertFalse(hasattr(product, "price_cents"))
        with self.assertRaises(TypeError):
            Product("A1", "Pie", price_cents=850)

    def test_order_line_field_untouched(self):
        self.assertEqual([f.name for f in dataclasses.fields(OrderLine)], ["sku", "qty", "unit_price_cents"])
        self.assertEqual(OrderLine("A1", 2, 500).line_total_cents, 1000)

    def test_no_old_name_left_in_code_or_tests(self):
        offenders = []
        for folder in ("shoplib", "tests"):
            for path in sorted((ROOT / folder).rglob("*.py")):
                for number, line in enumerate(path.read_text().splitlines(), start=1):
                    if OLD_NAME.search(line):
                        offenders.append(f"{path.relative_to(ROOT)}:{number}")
        self.assertEqual(offenders, [])

    def test_inventory_and_orders_use_new_field(self):
        inv = Inventory()
        inv.add_product(Product("A1", "Pie", 1000, 5))
        inv.add_product(Product("B2", "Mug", 250, 4))
        self.assertEqual(inv.total_value_cents(), 6000)
        with self.assertRaises(ValidationError):
            inv.add_product(Product("C3", "Bad", -1, 1))
        svc = OrderService(inv)
        order = svc.place([("A1", 2), ("B2", 1)])
        self.assertEqual([l.unit_price_cents for l in order.lines], [1000, 250])
        self.assertEqual(svc.total_cents(order), 2430)
        inv.get("A1").list_price_cents = 1
        self.assertEqual(order.lines[0].unit_price_cents, 1000)


class CsvTests(unittest.TestCase):
    def test_new_header_is_written(self):
        buf = io.StringIO()
        csvio.write_products([Product("A1", "Pie", 850, 3)], buf)
        self.assertEqual(buf.getvalue(), "sku,name,list_price,quantity\nA1,Pie,8.50,3\n")

    def test_new_and_legacy_headers_are_read(self):
        for header in ("list_price", "price"):
            text = f"sku,name,{header},quantity\nA1,Pie,$1,200.50,3\n".replace("$1,200.50", '"$1,200.50"')
            (product,) = csvio.read_products(io.StringIO(text))
            self.assertEqual((product.sku, product.list_price_cents, product.quantity), ("A1", 120050, 3))

    def test_column_order_does_not_matter(self):
        text = "quantity,list_price,name,sku\n2,3.00,Mug,M1\n"
        (product,) = csvio.read_products(io.StringIO(text))
        self.assertEqual((product.sku, product.name, product.list_price_cents, product.quantity),
                         ("M1", "Mug", 300, 2))

    def test_list_price_wins_when_both_present(self):
        text = "sku,name,price,list_price,quantity\nA1,Pie,1.00,2.00,3\n"
        (product,) = csvio.read_products(io.StringIO(text))
        self.assertEqual(product.list_price_cents, 200)

    def test_missing_columns_still_rejected(self):
        for text in ("sku,name,quantity\nA1,x,1\n", "sku,name,list_price\nA1,x,1.00\n",
                     "sku,name,price\nA1,x,1.00\n", ""):
            with self.assertRaisesRegex(ValidationError, "missing column"):
                csvio.read_products(io.StringIO(text))

    def test_row_errors_still_report_row(self):
        for header in ("list_price", "price"):
            with self.assertRaisesRegex(ValidationError, r"row 2: invalid price: 'abc'"):
                csvio.read_products(io.StringIO(f"sku,name,{header},quantity\nA1,x,1.00,1\nB2,y,abc,1\n"))
            with self.assertRaisesRegex(ValidationError, r"invalid price: '1.005'"):
                csvio.read_products(io.StringIO(f"sku,name,{header},quantity\nA1,x,1.005,1\n"))

    def test_legacy_catalog_is_upgraded_on_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "catalog.csv")
            with open(path, "w") as handle:
                handle.write("sku,name,price,quantity\nB2,Mug,5.00,4\nA1,Pie,8.50,3\n")
            inv = csvio.load_catalog(path)
            self.assertEqual(inv.get("A1").list_price_cents, 850)
            csvio.save_catalog(inv, path)
            with open(path) as handle:
                self.assertEqual(handle.read(), "sku,name,list_price,quantity\nA1,Pie,8.50,3\nB2,Mug,5.00,4\n")
            self.assertEqual(csvio.load_catalog(path).get("B2").list_price_cents, 500)

    def test_order_export_unchanged(self):
        inv = Inventory()
        inv.add_product(Product("A1", "Pie", 1000, 5))
        svc = OrderService(inv)
        svc.place([("A1", 2)])
        buf = io.StringIO()
        csvio.write_orders(svc, buf)
        self.assertEqual(buf.getvalue(), "id,status,units,total\n1,placed,2,21.60\n")


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "catalog.csv")

    def test_cli_round_trip_on_legacy_file(self):
        with open(self.path, "w") as handle:
            handle.write("sku,name,price,quantity\nA1,Pie,8.50,3\n")
        self.assertEqual(run("--catalog", self.path, "list"), (0, "A1\tPie\t3\t$8.50\n", ""))
        self.assertEqual(run("--catalog", self.path, "add", "B2", "Mug", "5.00", "--qty", "2")[0], 0)
        with open(self.path) as handle:
            self.assertEqual(handle.read(), "sku,name,list_price,quantity\nA1,Pie,8.50,3\nB2,Mug,5.00,2\n")
        self.assertEqual(run("--catalog", self.path, "value")[1], "Total inventory value: $35.50\n")
        self.assertEqual(run("--catalog", self.path, "order", "A1:1")[1], "order 1: $9.18\n")

    def test_cli_bad_price_still_rejected(self):
        code, _, err = run("--catalog", self.path, "add", "A1", "x", "1.005")
        self.assertEqual(code, 2)
        self.assertIn("invalid price: '1.005'", err)


class DocsTests(unittest.TestCase):
    def test_readme_documents_new_names(self):
        text = (ROOT / "README.md").read_text()
        self.assertIn("list_price_cents", text)
        self.assertIn("list_price", text)
        self.assertRegex(text, r"(?i)csv")
        self.assertRegex(text, r"`price`")


if __name__ == "__main__":
    unittest.main()
