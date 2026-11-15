import unittest

from shoplib.errors import OutOfStock, UnknownProduct, ValidationError
from shoplib.inventory import Inventory
from shoplib.models import Product


def make():
    inv = Inventory()
    inv.add_product(Product("C3", "Cap", 1500, 0, "hats"))
    inv.add_product(Product("A1", "Apple Pie", 1000, 5))
    inv.add_product(Product("B2", "Blue Mug", 250, 12, "kitchen"))
    inv.add_product(Product("D4", "Dish", 300, 4, "kitchen"))
    return inv


class AddProductTests(unittest.TestCase):
    def test_len_contains_get(self):
        inv = make()
        self.assertEqual(len(inv), 4)
        self.assertIn("A1", inv)
        self.assertNotIn("Z9", inv)
        self.assertEqual(inv.get("B2").name, "Blue Mug")
        self.assertIs(inv.get("B2"), inv.get("B2"))

    def test_duplicate_sku(self):
        inv = make()
        with self.assertRaises(ValidationError):
            inv.add_product(Product("A1", "Other", 1, 1))
        self.assertEqual(inv.get("A1").name, "Apple Pie")
        self.assertEqual(len(inv), 4)

    def test_negative_values_rejected(self):
        inv = Inventory()
        with self.assertRaises(ValidationError):
            inv.add_product(Product("N1", "x", -1, 1))
        with self.assertRaises(ValidationError):
            inv.add_product(Product("N2", "x", 1, -1))
        self.assertEqual(len(inv), 0)

    def test_zero_price_and_quantity_allowed(self):
        inv = Inventory()
        inv.add_product(Product("F1", "Freebie", 0, 0))
        self.assertEqual(inv.get("F1").price_cents, 0)
        self.assertEqual(inv.get("F1").quantity, 0)

    def test_unknown_product(self):
        with self.assertRaises(UnknownProduct) as ctx:
            Inventory().get("nope")
        self.assertEqual(ctx.exception.sku, "nope")
        self.assertIn("nope", str(ctx.exception))

    def test_iteration_sorted_by_sku(self):
        self.assertEqual([p.sku for p in make()], ["A1", "B2", "C3", "D4"])
        self.assertEqual([p.sku for p in Inventory()], [])


class StockTests(unittest.TestCase):
    def test_add_stock(self):
        inv = make()
        self.assertEqual(inv.add_stock("A1", 3), 8)
        self.assertEqual(inv.add_stock("A1", 10), 18)
        self.assertEqual(inv.get("A1").quantity, 18)

    def test_add_stock_validation(self):
        inv = make()
        for qty in (0, -3):
            with self.assertRaises(ValidationError):
                inv.add_stock("A1", qty)
        with self.assertRaises(UnknownProduct):
            inv.add_stock("Z9", 1)
        self.assertEqual(inv.get("A1").quantity, 5)

    def test_add_one_unit(self):
        inv = make()
        self.assertEqual(inv.add_stock("C3", 1), 1)

    def test_remove_stock(self):
        inv = make()
        self.assertEqual(inv.remove_stock("A1", 2), 3)
        self.assertEqual(inv.remove_stock("A1", 3), 0)
        self.assertEqual(inv.get("A1").quantity, 0)

    def test_remove_exactly_all_is_allowed(self):
        inv = make()
        self.assertEqual(inv.remove_stock("B2", 12), 0)

    def test_remove_one_more_than_available_fails_and_changes_nothing(self):
        inv = make()
        with self.assertRaises(OutOfStock) as ctx:
            inv.remove_stock("A1", 6)
        self.assertEqual((ctx.exception.sku, ctx.exception.requested, ctx.exception.available), ("A1", 6, 5))
        self.assertEqual(inv.get("A1").quantity, 5)

    def test_remove_validation(self):
        inv = make()
        for qty in (0, -1):
            with self.assertRaises(ValidationError):
                inv.remove_stock("A1", qty)
        with self.assertRaises(UnknownProduct):
            inv.remove_stock("Z9", 1)
        self.assertEqual(inv.get("A1").quantity, 5)


class ReportingTests(unittest.TestCase):
    def test_low_stock_default_threshold_is_strict(self):
        self.assertEqual([p.sku for p in make().low_stock()], ["C3", "D4"])  # A1 has exactly 5

    def test_low_stock_boundaries(self):
        inv = make()
        self.assertEqual([p.sku for p in inv.low_stock(6)], ["A1", "C3", "D4"])
        self.assertEqual([p.sku for p in inv.low_stock(1)], ["C3"])
        self.assertEqual(inv.low_stock(0), [])
        self.assertEqual([p.sku for p in inv.low_stock(13)], ["A1", "B2", "C3", "D4"])

    def test_low_stock_sorted(self):
        inv = Inventory()
        for sku in ("Z", "M", "A"):
            inv.add_product(Product(sku, sku, 1, 0))
        self.assertEqual([p.sku for p in inv.low_stock()], ["A", "M", "Z"])

    def test_total_value(self):
        # 1000*5 + 250*12 + 1500*0 + 300*4
        self.assertEqual(make().total_value_cents(), 5000 + 3000 + 0 + 1200)
        self.assertEqual(Inventory().total_value_cents(), 0)

    def test_total_value_tracks_stock(self):
        inv = make()
        inv.remove_stock("A1", 5)
        self.assertEqual(inv.total_value_cents(), 4200)

    def test_by_category(self):
        groups = make().by_category()
        self.assertEqual(sorted(groups), ["general", "hats", "kitchen"])
        self.assertEqual([p.sku for p in groups["kitchen"]], ["B2", "D4"])
        self.assertEqual([p.sku for p in groups["general"]], ["A1"])
        self.assertEqual([p.sku for p in groups["hats"]], ["C3"])
        self.assertEqual(Inventory().by_category(), {})


if __name__ == "__main__":
    unittest.main()
