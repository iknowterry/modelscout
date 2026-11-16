import ast
import copy
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = ROOT / "shoplib"
ORIG = pathlib.Path(__file__).resolve().parent / "orig"
MODULES = sorted(p.name for p in ORIG.glob("*.py.txt"))
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


def source(name):
    return (PKG / name.removesuffix(".txt")).read_text()


def tree_of(name):
    return ast.parse(source(name))


def public(name):
    return not name.startswith("_")


def docs_ok(node):
    doc = ast.get_docstring(node)
    return bool(doc) and len(doc.split()) >= 3


def defs(tree):
    """Yield (qualified name, node) for every class and function, nested ones included."""
    def walk(body, prefix, parent_public):
        for node in body:
            if isinstance(node, (ast.ClassDef,) + FUNCS):
                qual = prefix + node.name
                yield qual, node, parent_public
                yield from walk(node.body, qual + ".", parent_public and public(node.name))
    yield from walk(tree.body, "", True)


def all_args(fn):
    a = fn.args
    return a.posonlyargs + a.args + a.kwonlyargs + ([a.vararg] if a.vararg else []) + ([a.kwarg] if a.kwarg else [])


class Normalise(ast.NodeTransformer):
    """Strip docstrings, annotations and imports so only the logic is compared."""

    def __init__(self):
        self.depth = 0

    def _strip_doc(self, node):
        if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)):
            node.body = node.body[1:] or [ast.Pass()]

    def visit_Module(self, node):
        self._strip_doc(node)
        self.generic_visit(node)
        node.body = [n for n in node.body
                     if not isinstance(n, (ast.Import, ast.ImportFrom)) and not self._type_checking_block(n)]
        return node

    @staticmethod
    def _type_checking_block(n):
        """`if TYPE_CHECKING:` holding only imports is annotation support, not logic."""
        t = n.test if isinstance(n, ast.If) else None
        name = t.id if isinstance(t, ast.Name) else t.attr if isinstance(t, ast.Attribute) else None
        return (name == "TYPE_CHECKING" and not n.orelse
                and all(isinstance(b, (ast.Import, ast.ImportFrom)) for b in n.body))

    def visit_ClassDef(self, node):
        self._strip_doc(node)
        self.generic_visit(node)
        node.body = [n for n in node.body if not isinstance(n, ast.Pass)] or [ast.Pass()]
        return node

    def visit_FunctionDef(self, node):
        self._strip_doc(node)
        for arg in all_args(node):
            arg.annotation = None
        node.returns = None
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1
        return node

    def visit_AnnAssign(self, node):
        # `x: T = v` is the plain assignment plus a hint, at any depth. A bare `x: T`
        # is only a hint inside a function; in a class body it can be a dataclass field.
        if node.value is not None:
            return ast.copy_location(ast.Assign(targets=[node.target], value=node.value), node)
        if self.depth:
            return None
        node.annotation = ast.Name(id="_", ctx=ast.Load())
        return node


def normalised(tree):
    out = Normalise().visit(copy.deepcopy(tree))
    return ast.dump(out)


class DocsAndHintsTests(unittest.TestCase):
    def test_all_modules_present(self):
        self.assertEqual(len(MODULES), 11)
        for name in MODULES:
            self.assertTrue((PKG / name[:-4]).is_file(), name)

    def test_module_docstrings(self):
        for name in MODULES:
            self.assertTrue(docs_ok(tree_of(name)), f"{name[:-4]}: module docstring missing or too short")

    def test_public_definitions_documented(self):
        missing = []
        checked = 0
        for name in MODULES:
            for qual, node, parent_public in defs(tree_of(name)):
                if public(node.name) and parent_public:
                    checked += 1
                    if not docs_ok(node):
                        missing.append(f"{name[:-4]}:{qual}")
        self.assertGreater(checked, 40)
        self.assertEqual(missing, [])

    def test_every_function_fully_annotated(self):
        problems = []
        count = 0
        for name in MODULES:
            for qual, node, _ in defs(tree_of(name)):
                if not isinstance(node, FUNCS):
                    continue
                count += 1
                if node.returns is None:
                    problems.append(f"{name[:-4]}:{qual} return")
                for position, arg in enumerate(all_args(node)):
                    if position == 0 and arg.arg in ("self", "cls"):
                        continue
                    if arg.annotation is None:
                        problems.append(f"{name[:-4]}:{qual}({arg.arg})")
        self.assertGreater(count, 40)
        self.assertEqual(problems, [])

    def test_no_any(self):
        for name in MODULES:
            for node in ast.walk(tree_of(name)):
                if isinstance(node, FUNCS):
                    notes = [a.annotation for a in all_args(node) if a.annotation] + ([node.returns] if node.returns else [])
                    for note in notes:
                        self.assertNotIn("Any", ast.unparse(note), f"{name[:-4]}:{node.name} uses Any")

    def test_specific_signatures(self):
        wanted = {
            "csvio.py": {"parse_price": ("int", ["str"]), "format_price": ("str", ["int"]),
                         "load_catalog": ("Inventory", None), "save_catalog": ("None", None),
                         "write_products": ("None", None)},
            "orders.py": {"place": ("Order", None), "get": ("Order", ["int"]), "orders": ("list[Order]", []),
                          "total_cents": ("int", ["Order"])},
            "inventory.py": {"low_stock": ("list[Product]", None)},
            "pricing.py": {"tax_cents": ("int", None), "apply_discounts": ("int", None)},
            "report.py": {"summarize": ("SalesSummary", None), "stock_report": ("str", None)},
        }
        for module, funcs in wanted.items():
            found = {}
            for _, node, _ in defs(tree_of(module)):
                if isinstance(node, FUNCS):
                    found[node.name] = node
            for fname, (ret, params) in funcs.items():
                self.assertIn(fname, found, f"{module}:{fname}")
                self.assertEqual(ast.unparse(found[fname].returns), ret, f"{module}:{fname}")
                if params is not None:
                    got = [ast.unparse(a.annotation) for a in all_args(found[fname]) if a.arg != "self"]
                    self.assertEqual(got, params, f"{module}:{fname}")
        read_products = next(n for _, n, _ in defs(tree_of("csvio.py")) if getattr(n, "name", "") == "read_products")
        self.assertEqual(ast.unparse(read_products.returns).replace("List", "list"), "list[Product]")

    def test_logic_unchanged(self):
        for name in MODULES:
            original = ast.parse((ORIG / name).read_text())
            self.assertEqual(normalised(tree_of(name)), normalised(original),
                             f"{name[:-4]}: code changed beyond docstrings, annotations and imports")

    def test_behaviour_unchanged(self):
        import io
        from shoplib import csvio
        from shoplib.inventory import Inventory
        from shoplib.models import Product
        from shoplib.orders import OrderService
        from shoplib.pricing import percent_off
        inv = csvio.load_catalog(ROOT / "does-not-exist.csv")
        self.assertIsInstance(inv, Inventory)
        inv.add_product(Product("A1", "Pie", 1000, 5))
        svc = OrderService(inv)
        order = svc.place([("A1", 2)], [percent_off(10)])
        self.assertEqual(svc.total_cents(order), 1944)
        buf = io.StringIO()
        csvio.write_orders(svc, buf)
        self.assertEqual(buf.getvalue(), "id,status,units,total\n1,placed,2,19.44\n")


if __name__ == "__main__":
    unittest.main()
