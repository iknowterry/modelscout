import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NEW_TESTS = ["tests/test_orders_full.py", "tests/test_pricing_full.py", "tests/test_inventory_full.py"]
MODULES = ["tests.test_orders_full", "tests.test_pricing_full", "tests.test_inventory_full"]
OLD_TESTS = ["test_orders.py", "test_pricing.py", "test_inventory.py"]
MIN_TESTS = 25

# (file, old, new): one deliberate bug each. A good suite fails on most of them.
MUTANTS = [
    ("orders.py", "if not items:", "if False:"),
    ("orders.py", "if qty <= 0:", "if qty < 0:"),
    ("orders.py", "wanted[sku] = wanted.get(sku, 0) + qty", "wanted[sku] = qty"),
    ("orders.py", "if product.quantity < qty:", "if product.quantity <= qty:"),
    ("orders.py", "self._next_id += 1", "self._next_id += 2"),
    ("orders.py", "self._next_id = 1", "self._next_id = 0"),
    ("orders.py", "OrderLine(sku, qty, self.inventory.get(sku).price_cents)", "OrderLine(sku, 1, self.inventory.get(sku).price_cents)"),
    ("orders.py", "discounts=list(discounts)", "discounts=[]"),
    ("orders.py", 'if order.status == "cancelled":', "if False:"),
    ("orders.py", 'order.status = "cancelled"', 'order.status = "canceled"'),
    ("orders.py", "self.inventory.add_stock(line.sku, line.qty)", "self.inventory.add_stock(line.sku, 1)"),
    ("orders.py", "for i in sorted(self._orders)]", "for i in sorted(self._orders, reverse=True)]"),
    ("orders.py", "return net + tax_cents(net)", "return net"),
    ("orders.py", "net = apply_discounts(order.subtotal_cents, order.discounts)", "net = order.subtotal_cents"),
    ("pricing.py", "if self.value < 0:", "if self.value <= 0:"),
    ("pricing.py", 'self.kind == "percent" and self.value > 100', 'self.kind == "percent" and self.value >= 100'),
    ("pricing.py", 'self.kind not in ("percent", "fixed")', 'self.kind not in ("percent",)'),
    ("pricing.py", "cut = round_half_up(Decimal(total)", "cut = int(Decimal(total)"),
    ("pricing.py", "total = max(0, total - cut)", "total = total - cut"),
    ("pricing.py", 'rate = Decimal("0.08")', 'rate = Decimal("0.07")'),
    ("pricing.py", 'if discount.kind == "percent":', 'if discount.kind != "percent":'),
    ("pricing.py", 'return Discount("fixed", cents)', 'return Discount("percent", cents)'),
    ("inventory.py", "if product.quantity < qty:", "if product.quantity <= qty:"),
    ("inventory.py", "product.quantity -= qty", "product.quantity -= 1"),
    ("inventory.py", "product.quantity += qty", "product.quantity += 1"),
    ("inventory.py", "return [p for p in self if p.quantity < threshold]", "return [p for p in self if p.quantity <= threshold]"),
    ("inventory.py", "if product.price_cents < 0:", "if product.price_cents <= 0:"),
    ("inventory.py", "if product.sku in self._products:", "if False:"),
    ("inventory.py", "return sum(p.price_cents * p.quantity for p in self)", "return sum(p.price_cents for p in self)"),
    ("inventory.py", "for sku in sorted(self._products):", "for sku in sorted(self._products, reverse=True):"),
    ("inventory.py", "groups.setdefault(product.category, [])", 'groups.setdefault("general", [])'),
]
KILL_AT_LEAST = 24


def prepare(root):
    """Remove the old thin tests so the new suite has to stand on its own."""
    for name in OLD_TESTS:
        old = root / "tests" / name
        if old.exists():
            old.unlink()


def run_tests(root):
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", *MODULES], cwd=root, capture_output=True,
                              text=True, timeout=120, env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": ""})
    except subprocess.TimeoutExpired:
        return 1, "timeout"
    return proc.returncode, proc.stdout + proc.stderr


def copy_project():
    tmp = tempfile.TemporaryDirectory()
    project = pathlib.Path(tmp.name) / "p"
    shutil.copytree(ROOT, project, ignore=shutil.ignore_patterns("_bench_check", "__pycache__", ".git"))
    prepare(project)
    return tmp, project


class SuiteQuality(unittest.TestCase):
    def test_files_exist(self):
        for rel in NEW_TESTS:
            self.assertTrue((ROOT / rel).is_file(), f"{rel} is missing")
        self.assertIn("orders", (ROOT / NEW_TESTS[0]).read_text())
        self.assertIn("pricing", (ROOT / NEW_TESTS[1]).read_text())
        self.assertIn("inventory", (ROOT / NEW_TESTS[2]).read_text())

    def test_passes_alone_on_current_code_with_enough_tests(self):
        tmp, project = copy_project()
        with tmp:
            code, out = run_tests(project)
        self.assertEqual(code, 0, out)
        match = re.search(r"Ran (\d+) tests?", out)
        self.assertIsNotNone(match, out)
        self.assertGreaterEqual(int(match.group(1)), MIN_TESTS)

    def test_each_file_has_real_tests(self):
        for rel in NEW_TESTS:
            self.assertGreaterEqual(len(re.findall(r"def test_", (ROOT / rel).read_text())), 6, rel)

    def test_catches_regressions(self):
        survivors = []
        for filename, old, new in MUTANTS:
            tmp, project = copy_project()
            with tmp:
                target = project / "shoplib" / filename
                source = target.read_text()
                self.assertIn(old, source, f"mutant target missing: {old!r}")
                target.write_text(source.replace(old, new, 1))
                code, _ = run_tests(project)
            if code == 0:
                survivors.append(f"{filename}: {old}")
        killed = len(MUTANTS) - len(survivors)
        self.assertGreaterEqual(killed, KILL_AT_LEAST,
                                f"tests caught {killed}/{len(MUTANTS)} injected bugs; missed: {survivors}")


if __name__ == "__main__":
    unittest.main()
