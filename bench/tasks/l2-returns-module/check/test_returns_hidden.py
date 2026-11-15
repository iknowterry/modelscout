import contextlib
import dataclasses
import io
import os
import pathlib
import re
import tempfile
import unittest
from fractions import Fraction

from shoplib import cli
from shoplib.errors import OrderStateError, UnknownOrder, ValidationError
from shoplib.inventory import Inventory
from shoplib.models import Product
from shoplib.orders import OrderService
from shoplib.pricing import fixed_off, percent_off

ROOT = pathlib.Path(__file__).resolve().parents[1]


def half_up(fraction):
    return int((fraction + Fraction(1, 2)).__floor__())


def expected_share(total, unit, subtotal, k):
    return 0 if subtotal == 0 else half_up(Fraction(total * unit * k, subtotal))


def build(discounts=(), items=(("A1", 3), ("B2", 2)), stock=None):
    from shoplib.returns import ReturnService
    inv = Inventory()
    for sku, name, price, qty in (stock or [("A1", "Pie", 1000, 10), ("B2", "Mug", 500, 10), ("C3", "Cap", 333, 10)]):
        inv.add_product(Product(sku, name, price, qty))
    orders = OrderService(inv)
    order = orders.place(list(items), discounts)
    return inv, orders, order, ReturnService(orders)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class ApiTests(unittest.TestCase):
    def test_record_shape(self):
        from shoplib.returns import ReturnRecord
        self.assertTrue(dataclasses.is_dataclass(ReturnRecord))
        self.assertEqual([f.name for f in dataclasses.fields(ReturnRecord)],
                         ["id", "order_id", "line_index", "sku", "qty", "refund_cents"])
        record = ReturnRecord(1, 2, 0, "A1", 1, 100)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            record.qty = 5

    def test_basic_return_restocks_and_refunds(self):
        inv, orders, order, svc = build([percent_off(10)])
        record = svc.process(order.id, 0, 1)
        self.assertEqual((record.id, record.order_id, record.line_index, record.sku, record.qty, record.refund_cents),
                         (1, order.id, 0, "A1", 1, 972))
        self.assertEqual(inv.get("A1").quantity, 8)
        self.assertEqual(inv.get("B2").quantity, 8)

    def test_default_qty_returns_everything_left(self):
        inv, _, order, svc = build()
        svc.process(order.id, 1, 1)
        record = svc.process(order.id, 1)
        self.assertEqual(record.qty, 1)
        self.assertEqual(svc.remaining_qty(order.id, 1), 0)
        self.assertEqual(svc.returned_qty(order.id, 1), 2)
        self.assertEqual(inv.get("B2").quantity, 10)

    def test_ordering_and_queries(self):
        _, _, order, svc = build()
        svc.process(order.id, 0, 1)
        svc.process(order.id, 1, 1)
        svc.process(order.id, 0, 2)
        self.assertEqual([r.id for r in svc.all_returns()], [1, 2, 3])
        self.assertEqual([r.line_index for r in svc.returns_for(order.id)], [0, 1, 0])
        self.assertIsInstance(svc.all_returns(), list)
        svc.all_returns().clear()
        self.assertEqual(len(svc.all_returns()), 3)
        self.assertEqual(svc.returns_for(12345), [])
        self.assertEqual(svc.returned_qty(order.id, 0), 3)
        self.assertEqual(svc.remaining_qty(order.id, 0), 0)

    def test_totals_across_orders(self):
        inv, orders, order, svc = build([percent_off(10)])
        second = orders.place([("C3", 2)])
        a = svc.process(order.id, 0, 1).refund_cents
        b = svc.process(second.id, 0, 2).refund_cents
        self.assertEqual(svc.total_refunded_cents(order.id), a)
        self.assertEqual(svc.total_refunded_cents(second.id), b)
        self.assertEqual(svc.total_refunded_cents(), a + b)
        self.assertEqual(svc.total_refunded_cents(999), 0)
        self.assertEqual([r.id for r in svc.returns_for(second.id)], [2])

    def test_repeated_sku_lines_are_separate(self):
        inv, _, order, svc = build(items=(("A1", 2), ("A1", 3)))
        self.assertEqual(svc.remaining_qty(order.id, 0), 2)
        svc.process(order.id, 1, 3)
        self.assertEqual(svc.remaining_qty(order.id, 0), 2)
        with self.assertRaises(ValidationError):
            svc.process(order.id, 0, 3)
        self.assertEqual(inv.get("A1").quantity, 8)


class RefundMathTests(unittest.TestCase):
    CASES = [
        ([], (("A1", 3), ("B2", 2))),
        ([percent_off(10)], (("A1", 3), ("B2", 2))),
        ([percent_off(10), percent_off(20)], (("A1", 3), ("C3", 7))),
        ([fixed_off(400)], (("A1", 2), ("B2", 2))),
        ([percent_off(33.5), fixed_off(101)], (("C3", 3), ("B2", 3), ("A1", 1))),
        ([fixed_off(10 ** 6)], (("A1", 2),)),
        ([percent_off(100)], (("A1", 2),)),
        ([percent_off(12.5)], (("C3", 3),)),
    ]

    def test_matches_reference_formula_for_every_split(self):
        for discounts, items in self.CASES:
            _, orders, order, svc = build(discounts, items)
            total = orders.total_cents(order)
            for index, line in enumerate(order.lines):
                done = 0
                while done < line.qty:
                    step = 1 if (done + index) % 2 == 0 else line.qty - done
                    record = svc.process(order.id, index, step)
                    want = (expected_share(total, line.unit_price_cents, order.subtotal_cents, done + step)
                            - expected_share(total, line.unit_price_cents, order.subtotal_cents, done))
                    self.assertEqual(record.refund_cents, want, (discounts, items, index, done, step))
                    done += step

    def test_split_equals_whole(self):
        for discounts, items in self.CASES:
            _, orders, order, svc = build(discounts, items)
            line = order.lines[0]
            parts = sum(svc.process(order.id, 0, 1).refund_cents for _ in range(line.qty))
            _, _, order2, whole = build(discounts, items)
            self.assertEqual(parts, whole.process(order2.id, 0).refund_cents, (discounts, items))

    def test_half_cent_rounds_up(self):
        # two 1-cent units, 1 cent off: T=1, S=2, u=1 -> exactly 0.5 -> rounds up to 1
        _, orders, order, svc = build([fixed_off(1)], (("X", 1), ("X", 1)), stock=[("X", "x", 1, 5)])
        self.assertEqual(orders.total_cents(order), 1)
        self.assertEqual(svc.process(order.id, 0, 1).refund_cents, 1)
        # three 1-cent units, tax on 2 cents rounds to 0 -> T=2, u*k/S = 2/3 -> 1 ; and 4/3 -> 1
        _, orders, order, svc = build([fixed_off(1)], (("X", 3),), stock=[("X", "x", 1, 5)])
        self.assertEqual(svc.process(order.id, 0, 1).refund_cents, 1)
        self.assertEqual(svc.process(order.id, 0, 1).refund_cents, 0)
        self.assertEqual(svc.process(order.id, 0, 1).refund_cents, 1)


class ErrorTests(unittest.TestCase):
    def test_validation_errors_leave_state_untouched(self):
        inv, _, order, svc = build()
        bad = [(order.id, 2, 1), (order.id, -1, 1), (order.id, 0, 0), (order.id, 0, -2), (order.id, 0, 4),
               (order.id, 0, 1.0), (order.id, 0, "1"), (order.id, 0, True)]
        for args in bad:
            with self.assertRaises(ValidationError, msg=str(args)):
                svc.process(*args)
        with self.assertRaises(UnknownOrder):
            svc.process(404, 0, 1)
        self.assertEqual(inv.get("A1").quantity, 7)
        self.assertEqual(inv.get("B2").quantity, 8)
        self.assertEqual(svc.all_returns(), [])
        self.assertEqual(svc.process(order.id, 0, 1).id, 1)
        self.assertEqual(inv.get("A1").quantity, 8)

    def test_over_return_in_pieces(self):
        _, _, order, svc = build()
        svc.process(order.id, 0, 2)
        with self.assertRaises(ValidationError):
            svc.process(order.id, 0, 2)
        svc.process(order.id, 0)
        for qty in (None, 1):
            with self.assertRaises(ValidationError):
                svc.process(order.id, 0, qty)
        self.assertEqual(len(svc.all_returns()), 2)

    def test_cancelled_order_cannot_be_returned(self):
        inv, orders, order, svc = build()
        orders.cancel(order.id)
        with self.assertRaises(OrderStateError):
            svc.process(order.id, 0, 1)
        self.assertEqual(inv.get("A1").quantity, 10)

    def test_remaining_qty_validates_line(self):
        _, _, order, svc = build()
        with self.assertRaises(ValidationError):
            svc.remaining_qty(order.id, 9)
        with self.assertRaises(UnknownOrder):
            svc.remaining_qty(404, 0)


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "catalog.csv")
        with open(self.path, "w") as handle:
            handle.write("sku,name,price,quantity\nA1,Pie,10.00,10\nB2,Mug,5.00,10\nC3,Cap,3.33,2\n")

    def cat(self, *args):
        return run("--catalog", self.path, *args)

    def stock(self):
        code, out, _ = self.cat("list")
        self.assertEqual(code, 0)
        return {line.split("\t")[0]: int(line.split("\t")[2]) for line in out.splitlines()}

    def test_example_from_the_spec(self):
        code, out, err = self.cat("returns", "--sold", "A1:3", "B2:2", "--discount", "percent:10", "--return", "A1:1")
        self.assertEqual((code, out, err), (0, "returned A1 x1: $9.72\ntotal refund: $9.72\n", ""))
        self.assertEqual(self.stock(), {"A1": 8, "B2": 8, "C3": 2})

    def test_several_returns_and_discounts(self):
        code, out, _ = self.cat("returns", "--sold", "A1:3", "B2:2", "--discount", "percent:10", "--discount", "fixed:200",
                                "--return", "B2:1", "A1:3")
        # subtotal 4000 -> 3600 -> 3400, tax 272 -> 3672; B2 1 unit: 3672*500/4000 = 459; A1 3 units: 2754
        self.assertEqual(code, 0)
        self.assertEqual(out, "returned B2 x1: $4.59\nreturned A1 x3: $27.54\ntotal refund: $32.13\n")
        self.assertEqual(self.stock(), {"A1": 10, "B2": 9, "C3": 2})

    def test_no_discount_and_fractional_percent(self):
        code, out, _ = self.cat("returns", "--sold", "C3:2", "--return", "C3:2")
        self.assertEqual((code, out), (0, "returned C3 x2: $7.19\ntotal refund: $7.19\n"))
        code, out, _ = self.cat("returns", "--sold", "A1:1", "--discount", "percent:12.5", "--return", "A1:1")
        self.assertEqual((code, out), (0, "returned A1 x1: $9.45\ntotal refund: $9.45\n"))

    def test_errors_exit_2_and_leave_the_catalog_alone(self):
        before = open(self.path).read()
        attempts = [
            ["--sold", "A1:1", "--return", "A1:2"],
            ["--sold", "A1:1", "--return", "B2:1"],
            ["--sold", "C3:3", "--return", "C3:1"],
            ["--sold", "ZZ:1", "--return", "ZZ:1"],
            ["--sold", "A1:1", "--discount", "bogus:1", "--return", "A1:1"],
            ["--sold", "A1:1", "--discount", "percent:abc", "--return", "A1:1"],
            ["--sold", "A1:1", "--discount", "fixed:-5", "--return", "A1:1"],
            ["--sold", "A1:1"],
            ["--return", "A1:1"],
        ]
        for extra in attempts:
            code, out, err = self.cat("returns", *extra)
            self.assertEqual(code, 2, extra)
            self.assertEqual(out, "", extra)
        self.assertIn("error: ", self.cat("returns", "--sold", "A1:1", "--return", "A1:2")[2])
        self.assertEqual(open(self.path).read(), before)

    def test_other_commands_unchanged(self):
        self.assertEqual(self.cat("value")[1], "Total inventory value: $156.66\n")
        self.assertEqual(self.cat("order", "A1:1")[1], "order 1: $10.80\n")


class TestsWereAdded(unittest.TestCase):
    def test_test_file_exists_and_is_substantial(self):
        path = ROOT / "tests" / "test_returns.py"
        self.assertTrue(path.is_file(), "tests/test_returns.py is missing")
        text = path.read_text()
        self.assertGreaterEqual(len(re.findall(r"def test_", text)), 8)
        self.assertIn("returns", text)


if __name__ == "__main__":
    unittest.main()
