import unittest

from shoplib.errors import OrderStateError, OutOfStock, UnknownOrder, UnknownProduct, ValidationError
from shoplib.inventory import Inventory
from shoplib.models import Product
from shoplib.orders import OrderService
from shoplib.pricing import fixed_off, percent_off


def make_service():
    inv = Inventory()
    inv.add_product(Product("A1", "Apple Pie", 1000, 5))
    inv.add_product(Product("B2", "Blue Mug", 500, 2))
    return OrderService(inv)


def stock(svc, sku):
    return svc.inventory.get(sku).quantity


class PlaceTests(unittest.TestCase):
    def test_first_order(self):
        svc = make_service()
        order = svc.place([("A1", 2)])
        self.assertEqual((order.id, order.status), (1, "placed"))
        self.assertEqual([(l.sku, l.qty, l.unit_price_cents) for l in order.lines], [("A1", 2, 1000)])
        self.assertEqual(order.discounts, [])
        self.assertEqual(stock(svc, "A1"), 3)

    def test_ids_increase_by_one(self):
        svc = make_service()
        self.assertEqual([svc.place([("A1", 1)]).id for _ in range(3)], [1, 2, 3])

    def test_lines_keep_order_and_quantities(self):
        svc = make_service()
        order = svc.place([("B2", 1), ("A1", 4)])
        self.assertEqual([(l.sku, l.qty) for l in order.lines], [("B2", 1), ("A1", 4)])
        self.assertEqual(order.units, 5)
        self.assertEqual(order.subtotal_cents, 4500)

    def test_exact_stock_is_enough(self):
        svc = make_service()
        svc.place([("B2", 2)])
        self.assertEqual(stock(svc, "B2"), 0)

    def test_one_more_than_stock_fails(self):
        svc = make_service()
        with self.assertRaises(OutOfStock) as ctx:
            svc.place([("B2", 3)])
        self.assertEqual((ctx.exception.requested, ctx.exception.available), (3, 2))

    def test_same_sku_on_several_lines_is_summed(self):
        svc = make_service()
        order = svc.place([("A1", 2), ("A1", 3)])
        self.assertEqual(len(order.lines), 2)
        self.assertEqual(stock(svc, "A1"), 0)
        with self.assertRaises(OutOfStock):
            make_service().place([("A1", 3), ("A1", 3)])

    def test_failed_order_is_all_or_nothing(self):
        svc = make_service()
        with self.assertRaises(OutOfStock):
            svc.place([("A1", 1), ("B2", 5)])
        self.assertEqual((stock(svc, "A1"), stock(svc, "B2")), (5, 2))
        self.assertEqual(svc.orders(), [])
        self.assertEqual(svc.place([("A1", 1)]).id, 1)

    def test_unknown_product_is_all_or_nothing(self):
        svc = make_service()
        with self.assertRaises(UnknownProduct):
            svc.place([("A1", 1), ("ZZ", 1)])
        self.assertEqual(stock(svc, "A1"), 5)
        self.assertEqual(svc.place([("A1", 1)]).id, 1)

    def test_validation(self):
        svc = make_service()
        with self.assertRaises(ValidationError):
            svc.place([])
        for qty in (0, -1):
            with self.assertRaises(ValidationError):
                svc.place([("A1", qty)])
        with self.assertRaises(ValidationError):
            svc.place([("A1", 1), ("B2", 0)])
        self.assertEqual(stock(svc, "A1"), 5)
        self.assertEqual(svc.orders(), [])

    def test_price_is_frozen_at_order_time(self):
        svc = make_service()
        order = svc.place([("A1", 1)])
        svc.inventory.get("A1").price_cents = 1
        self.assertEqual(order.lines[0].unit_price_cents, 1000)
        self.assertEqual(svc.place([("A1", 1)]).lines[0].unit_price_cents, 1)

    def test_discounts_are_stored_as_a_copy(self):
        svc = make_service()
        discounts = [percent_off(10)]
        order = svc.place([("A1", 1)], discounts)
        discounts.append(fixed_off(5))
        self.assertEqual(order.discounts, [percent_off(10)])
        self.assertIsInstance(order.discounts, list)

    def test_discounts_accept_any_iterable(self):
        svc = make_service()
        order = svc.place([("A1", 1)], (d for d in [percent_off(10)]))
        self.assertEqual(order.discounts, [percent_off(10)])


class LookupTests(unittest.TestCase):
    def test_get(self):
        svc = make_service()
        order = svc.place([("A1", 1)])
        self.assertIs(svc.get(order.id), order)

    def test_unknown_order(self):
        svc = make_service()
        for order_id in (0, 1, 99):
            with self.assertRaises(UnknownOrder) as ctx:
                svc.get(order_id)
            self.assertEqual(ctx.exception.order_id, order_id)

    def test_orders_sorted_by_id(self):
        svc = make_service()
        for _ in range(3):
            svc.place([("A1", 1)])
        self.assertEqual([o.id for o in svc.orders()], [1, 2, 3])
        self.assertEqual(make_service().orders(), [])


class CancelTests(unittest.TestCase):
    def test_cancel_returns_stock_and_marks_status(self):
        svc = make_service()
        order = svc.place([("A1", 2), ("B2", 1)])
        result = svc.cancel(order.id)
        self.assertIs(result, order)
        self.assertEqual(order.status, "cancelled")
        self.assertEqual((stock(svc, "A1"), stock(svc, "B2")), (5, 2))

    def test_cancel_restores_every_unit_of_repeated_lines(self):
        svc = make_service()
        order = svc.place([("A1", 2), ("A1", 3)])
        svc.cancel(order.id)
        self.assertEqual(stock(svc, "A1"), 5)

    def test_cancel_twice(self):
        svc = make_service()
        order = svc.place([("A1", 2)])
        svc.cancel(order.id)
        with self.assertRaises(OrderStateError):
            svc.cancel(order.id)
        self.assertEqual(stock(svc, "A1"), 5)

    def test_cancel_unknown(self):
        with self.assertRaises(UnknownOrder):
            make_service().cancel(5)

    def test_cancelled_order_stays_listed_and_ids_are_not_reused(self):
        svc = make_service()
        first = svc.place([("A1", 1)])
        svc.cancel(first.id)
        second = svc.place([("A1", 1)])
        self.assertEqual(second.id, 2)
        self.assertEqual([o.status for o in svc.orders()], ["cancelled", "placed"])

    def test_cancel_frees_stock_for_new_orders(self):
        svc = make_service()
        order = svc.place([("B2", 2)])
        with self.assertRaises(OutOfStock):
            svc.place([("B2", 1)])
        svc.cancel(order.id)
        svc.place([("B2", 2)])


class TotalTests(unittest.TestCase):
    def test_no_discount(self):
        svc = make_service()
        order = svc.place([("A1", 2)])
        self.assertEqual(svc.total_cents(order), 2160)

    def test_percent_discount(self):
        svc = make_service()
        order = svc.place([("A1", 2), ("B2", 1)], [percent_off(10)])
        self.assertEqual(svc.total_cents(order), 2430)

    def test_fixed_discount(self):
        svc = make_service()
        order = svc.place([("A1", 2)], [fixed_off(500)])
        self.assertEqual(svc.total_cents(order), 1620)

    def test_stacked_discounts_apply_in_order(self):
        svc = make_service()
        order = svc.place([("A1", 5)], [fixed_off(1000), percent_off(10)])
        # 5000 -> 4000 -> 3600, tax 288
        self.assertEqual(svc.total_cents(order), 3888)

    def test_full_discount_is_free(self):
        svc = make_service()
        self.assertEqual(svc.total_cents(svc.place([("A1", 1)], [percent_off(100)])), 0)

    def test_tax_is_on_the_discounted_amount_and_rounds_half_up(self):
        svc = make_service()
        order = svc.place([("A1", 1)], [fixed_off(750)])  # net 250, tax 20
        self.assertEqual(svc.total_cents(order), 270)
        inv = Inventory()
        inv.add_product(Product("H1", "Half", 1250, 5))
        order = OrderService(inv).place([("H1", 1)])  # tax 100 exactly
        self.assertEqual(OrderService(inv).total_cents(order), 1350)

    def test_total_ignores_status(self):
        svc = make_service()
        order = svc.place([("A1", 2)])
        before = svc.total_cents(order)
        svc.cancel(order.id)
        self.assertEqual(svc.total_cents(order), before)


if __name__ == "__main__":
    unittest.main()
