from __future__ import annotations
from dataclasses import dataclass, field
from .pricing import Discount

@dataclass
class Product:
    sku: str
    name: str
    price_cents: int
    quantity: int = 0
    category: str = 'general'

@dataclass(frozen=True)
class OrderLine:
    sku: str
    qty: int
    unit_price_cents: int

    @property
    def line_total_cents(self):
        return self.qty * self.unit_price_cents

@dataclass
class Order:
    id: int
    lines: list[OrderLine]
    discounts: list[Discount] = field(default_factory=list)
    status: str = 'placed'

    @property
    def subtotal_cents(self):
        return sum((line.line_total_cents for line in self.lines))

    @property
    def units(self):
        return sum((line.qty for line in self.lines))
