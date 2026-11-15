import contextlib
import io
import os
import tempfile
import unittest

from shoplib import cli
from shoplib.errors import OrderStateError, UnknownOrder, ValidationError
from shoplib.inventory import Inventory
from shoplib.models import Product
from shoplib.orders import OrderService
from shoplib.pricing import fixed_off, percent_off
from shoplib.returns import ReturnRecord, ReturnService


def make(discounts=(), items=(("A1", 3), ("B2", 2))):
    inv = Inventory()
    inv.add_product(Product("A1", "Pie", 1000, 10))
    inv.add_product(Product("B2", "Mug", 500, 10))
    orders = OrderService(inv)
    order = orders.place(list(items), discounts)
    return inv, orders, order, ReturnService(orders)


class ProcessTests(unittest.TestCase):
    def test_partial_return_with_discount_and_tax(self):
        inv, orders, order, svc = make([percent_off(10)])
        rec = svc.process(order.id, 0, 1)
        self.assertEqual(rec, ReturnRecord(1, order.id, 0, "A1", 1, 972))
        self.assertEqual(inv.get("A1").quantity, 8)

    def test_full_line_default_qty(self):
        _, _, order, svc = make([percent_off(10)])
        rec = svc.process(order.id, 0)
        self.assertEqual((rec.qty, rec.refund_cents), (3, 2916))
        self.assertEqual(svc.remaining_qty(order.id, 0), 0)

    def test_no_discount(self):
        _, _, order, svc = make()
        self.assertEqual(svc.process(order.id, 1, 2).refund_cents, 1080)

    def test_fixed_discount(self):
        _, _, order, svc = make([fixed_off(400)], items=(("A1", 2), ("B2", 2)))
        # subtotal 3000, net 2600, total 2808; one A1 is 1000/3000 of it
        self.assertEqual(svc.process(order.id, 0, 1).refund_cents, 936)

    def test_free_order_refunds_nothing(self):
        _, _, order, svc = make([percent_off(100)])
        self.assertEqual(svc.process(order.id, 0).refund_cents, 0)

    def test_split_returns_add_up_to_one_return(self):
        _, orders, order, svc = make([percent_off(7)], items=(("A1", 3), ("B2", 3)))
        parts = [svc.process(order.id, 0, 1).refund_cents for _ in range(3)]
        _, _, order2, whole = make([percent_off(7)], items=(("A1", 3), ("B2", 3)))
        self.assertEqual(sum(parts), whole.process(order2.id, 0).refund_cents)

    def test_ids_and_queries(self):
        _, _, order, svc = make()
        svc.process(order.id, 0, 1)
        svc.process(order.id, 1, 1)
        svc.process(order.id, 0, 1)
        self.assertEqual([r.id for r in svc.all_returns()], [1, 2, 3])
        self.assertEqual([r.line_index for r in svc.returns_for(order.id)], [0, 1, 0])
        self.assertEqual(svc.returned_qty(order.id, 0), 2)
        self.assertEqual(svc.total_refunded_cents(order.id), svc.total_refunded_cents())
        self.assertEqual(svc.returns_for(99), [])


class ErrorTests(unittest.TestCase):
    def test_errors_change_nothing(self):
        inv, _, order, svc = make()
        for args, exc in [((99, 0, 1), UnknownOrder), ((order.id, 5, 1), ValidationError),
                          ((order.id, -1, 1), ValidationError), ((order.id, 0, 0), ValidationError),
                          ((order.id, 0, 4), ValidationError), ((order.id, 0, True), ValidationError)]:
            with self.assertRaises(exc):
                svc.process(*args)
        self.assertEqual(inv.get("A1").quantity, 7)
        self.assertEqual(svc.all_returns(), [])
        self.assertEqual(svc.process(order.id, 0, 1).id, 1)

    def test_over_return_after_partial(self):
        _, _, order, svc = make()
        svc.process(order.id, 0, 2)
        with self.assertRaises(ValidationError):
            svc.process(order.id, 0, 2)
        svc.process(order.id, 0)
        with self.assertRaises(ValidationError):
            svc.process(order.id, 0)

    def test_cancelled_order(self):
        _, orders, order, svc = make()
        orders.cancel(order.id)
        with self.assertRaises(OrderStateError):
            svc.process(order.id, 0, 1)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "catalog.csv")
        with open(self.path, "w") as handle:
            handle.write("sku,name,price,quantity\nA1,Pie,10.00,10\nB2,Mug,5.00,10\n")

    def test_returns_command(self):
        code, out, _ = run("--catalog", self.path, "returns", "--sold", "A1:3", "B2:2",
                           "--discount", "percent:10", "--return", "A1:1")
        self.assertEqual((code, out), (0, "returned A1 x1: $9.72\ntotal refund: $9.72\n"))
        self.assertEqual(run("--catalog", self.path, "value")[1], "Total inventory value: $120.00\n")

    def test_errors_exit_2(self):
        for extra in (["--sold", "A1:1", "--return", "A1:2"], ["--sold", "A1:1", "--return", "B2:1"],
                      ["--sold", "A1:1", "--discount", "bogus:1", "--return", "A1:1"]):
            self.assertEqual(run("--catalog", self.path, "returns", *extra)[0], 2)


if __name__ == "__main__":
    unittest.main()
