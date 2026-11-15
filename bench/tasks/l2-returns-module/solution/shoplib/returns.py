"""Returns and refunds for placed orders."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .errors import OrderStateError, ValidationError
from .orders import OrderService


@dataclass(frozen=True)
class ReturnRecord:
    """One processed return: ``qty`` units of one order line and the money refunded."""

    id: int
    order_id: int
    line_index: int
    sku: str
    qty: int
    refund_cents: int


def _half_up_div(numerator: int, denominator: int) -> int:
    """Integer division of non-negative numbers, rounding exact halves up."""
    return (2 * numerator + denominator) // (2 * denominator)


class ReturnService:
    """Takes returned units back into stock and works out what to refund."""

    def __init__(self, orders: OrderService) -> None:
        self.orders = orders
        self._records: list[ReturnRecord] = []
        self._returned: dict[tuple[int, int], int] = {}
        self._next_id = 1

    def _share_cents(self, order_id: int, line_index: int, units: int) -> int:
        """Refund owed for ``units`` units of a line, from the discounted, taxed order total."""
        order = self.orders.get(order_id)
        subtotal = order.subtotal_cents
        if subtotal == 0:
            return 0
        line = order.lines[line_index]
        return _half_up_div(self.orders.total_cents(order) * line.unit_price_cents * units, subtotal)

    def returned_qty(self, order_id: int, line_index: int) -> int:
        """Units of this order line that have been returned so far."""
        return self._returned.get((order_id, line_index), 0)

    def remaining_qty(self, order_id: int, line_index: int) -> int:
        """Units of this order line that can still be returned."""
        order = self.orders.get(order_id)
        if not 0 <= line_index < len(order.lines):
            raise ValidationError(f"order {order_id} has no line {line_index}")
        return order.lines[line_index].qty - self.returned_qty(order_id, line_index)

    def process(self, order_id: int, line_index: int, qty: Optional[int] = None) -> ReturnRecord:
        """Return ``qty`` units (default: everything still left) of one order line."""
        order = self.orders.get(order_id)
        if order.status != "placed":
            raise OrderStateError(f"order {order_id} is {order.status}; only placed orders can be returned")
        remaining = self.remaining_qty(order_id, line_index)
        if qty is None:
            qty = remaining
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValidationError(f"quantity must be positive: {qty}")
        if qty > remaining:
            raise ValidationError(f"cannot return {qty} units: only {remaining} left on line {line_index}")
        line = order.lines[line_index]
        already = self.returned_qty(order_id, line_index)
        refund = (self._share_cents(order_id, line_index, already + qty)
                  - self._share_cents(order_id, line_index, already))
        self.orders.inventory.add_stock(line.sku, qty)
        record = ReturnRecord(self._next_id, order_id, line_index, line.sku, qty, refund)
        self._next_id += 1
        self._records.append(record)
        self._returned[(order_id, line_index)] = already + qty
        return record

    def returns_for(self, order_id: int) -> list[ReturnRecord]:
        """Every return made against one order, in the order they were processed."""
        return [r for r in self._records if r.order_id == order_id]

    def all_returns(self) -> list[ReturnRecord]:
        """Every return made through this service, oldest first."""
        return list(self._records)

    def total_refunded_cents(self, order_id: Optional[int] = None) -> int:
        """Money refunded for one order, or for all orders when ``order_id`` is None."""
        records = self._records if order_id is None else self.returns_for(order_id)
        return sum(r.refund_cents for r in records)
