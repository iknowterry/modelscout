import unittest
from decimal import Decimal

from shoplib.errors import ValidationError
from shoplib.pricing import Discount, apply_discounts, fixed_off, percent_off, tax_cents


class DiscountValidationTests(unittest.TestCase):
    def test_valid_kinds(self):
        self.assertEqual(Discount("percent", 10).kind, "percent")
        self.assertEqual(Discount("fixed", 500).value, 500)

    def test_unknown_kind(self):
        with self.assertRaises(ValidationError):
            Discount("bogus", 1)
        with self.assertRaises(ValidationError):
            Discount("", 1)

    def test_negative_value(self):
        for kind in ("percent", "fixed"):
            with self.assertRaises(ValidationError):
                Discount(kind, -1)

    def test_zero_is_allowed(self):
        self.assertEqual(Discount("percent", 0).value, 0)
        self.assertEqual(Discount("fixed", 0).value, 0)

    def test_percent_limit(self):
        self.assertEqual(Discount("percent", 100).value, 100)
        with self.assertRaises(ValidationError):
            Discount("percent", 100.01)
        with self.assertRaises(ValidationError):
            Discount("percent", 101)

    def test_fixed_may_exceed_100(self):
        self.assertEqual(Discount("fixed", 100000).value, 100000)

    def test_is_frozen_and_hashable(self):
        d = percent_off(5)
        with self.assertRaises(Exception):
            d.value = 6
        self.assertEqual(percent_off(5), d)
        self.assertEqual(len({d, percent_off(5)}), 1)

    def test_constructors(self):
        self.assertEqual(percent_off(15), Discount("percent", 15))
        self.assertEqual(fixed_off(250), Discount("fixed", 250))
        self.assertEqual(fixed_off(250).kind, "fixed")
        self.assertEqual(percent_off(Decimal("2.5")).kind, "percent")


class ApplyDiscountsTests(unittest.TestCase):
    def test_no_discounts(self):
        self.assertEqual(apply_discounts(12345, []), 12345)
        self.assertEqual(apply_discounts(0, []), 0)

    def test_percent(self):
        self.assertEqual(apply_discounts(10000, [percent_off(10)]), 9000)
        self.assertEqual(apply_discounts(10000, [percent_off(0)]), 10000)
        self.assertEqual(apply_discounts(10000, [percent_off(100)]), 0)

    def test_fixed(self):
        self.assertEqual(apply_discounts(10000, [fixed_off(2500)]), 7500)
        self.assertEqual(apply_discounts(10000, [fixed_off(0)]), 10000)
        self.assertEqual(apply_discounts(10000, [fixed_off(10000)]), 0)

    def test_floor_at_zero(self):
        self.assertEqual(apply_discounts(1000, [fixed_off(5000)]), 0)
        self.assertEqual(apply_discounts(1000, [fixed_off(5000), percent_off(10)]), 0)
        self.assertEqual(apply_discounts(1000, [fixed_off(1001)]), 0)

    def test_percent_compounds_on_running_total(self):
        self.assertEqual(apply_discounts(10000, [percent_off(10), percent_off(20)]), 7200)

    def test_order_matters(self):
        self.assertEqual(apply_discounts(10000, [fixed_off(1000), percent_off(10)]), 8100)
        self.assertEqual(apply_discounts(10000, [percent_off(10), fixed_off(1000)]), 8000)

    def test_halves_round_up(self):
        self.assertEqual(apply_discounts(10010, [percent_off(5)]), 9509)   # cut 500.5 -> 501
        self.assertEqual(apply_discounts(1, [percent_off(50)]), 0)         # cut 0.5 -> 1
        self.assertEqual(apply_discounts(3, [percent_off(50)]), 1)         # cut 1.5 -> 2
        self.assertEqual(apply_discounts(10, [percent_off(25)]), 7)        # cut 2.5 -> 3

    def test_non_halves_round_to_nearest(self):
        self.assertEqual(apply_discounts(100, [percent_off(Decimal("33.33"))]), 67)  # cut 33.33 -> 33
        self.assertEqual(apply_discounts(100, [percent_off(Decimal("66.67"))]), 33)  # cut 66.67 -> 67

    def test_fractional_percent_and_float(self):
        self.assertEqual(apply_discounts(1000, [percent_off(12.5)]), 875)
        self.assertEqual(apply_discounts(1000, [percent_off(Decimal("0.1"))]), 999)

    def test_accepts_tuple(self):
        self.assertEqual(apply_discounts(1000, (percent_off(50),)), 500)

    def test_does_not_mutate_input(self):
        discounts = [percent_off(10), fixed_off(5)]
        apply_discounts(1000, discounts)
        self.assertEqual(discounts, [percent_off(10), fixed_off(5)])


class TaxTests(unittest.TestCase):
    def test_default_rate_is_eight_percent(self):
        self.assertEqual(tax_cents(10000), 800)
        self.assertEqual(tax_cents(1000), 80)

    def test_zero(self):
        self.assertEqual(tax_cents(0), 0)

    def test_rounds_half_up(self):
        self.assertEqual(tax_cents(1250), 100)
        self.assertEqual(tax_cents(1), 0)       # 0.08
        self.assertEqual(tax_cents(7), 1)       # 0.56
        self.assertEqual(tax_cents(1, Decimal("0.5")), 1)    # 0.5 -> 1
        self.assertEqual(tax_cents(3, Decimal("0.5")), 2)    # 1.5 -> 2
        self.assertEqual(tax_cents(5, Decimal("0.1")), 1)    # 0.5 -> 1

    def test_custom_rate(self):
        self.assertEqual(tax_cents(10000, Decimal("0.25")), 2500)
        self.assertEqual(tax_cents(10000, Decimal("0")), 0)
        self.assertEqual(tax_cents(10000, 0.2), 2000)
        self.assertEqual(tax_cents(10000, "0.075"), 750)

    def test_rate_none_means_default(self):
        self.assertEqual(tax_cents(10000, None), 800)


if __name__ == "__main__":
    unittest.main()
