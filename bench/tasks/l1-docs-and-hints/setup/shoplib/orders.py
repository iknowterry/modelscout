from __future__ import annotations
import threading
from .errors import OrderStateError, OutOfStock, UnknownOrder, ValidationError
from .models import Order, OrderLine
from .pricing import apply_discounts, tax_cents

class OrderService:

    def __init__(self, inventory):
        self.inventory = inventory
        self._orders = {}
        self._next_id = 1
        self._lock = threading.RLock()

    def place(self, items, discounts=()):
        if not items:
            raise ValidationError('an order needs at least one line')
        wanted = {}
        for sku, qty in items:
            if qty <= 0:
                raise ValidationError(f'quantity must be positive: {qty}')
            wanted[sku] = wanted.get(sku, 0) + qty
        with self._lock:
            for sku, qty in wanted.items():
                product = self.inventory.get(sku)
                if product.quantity < qty:
                    raise OutOfStock(sku, qty, product.quantity)
            lines = [OrderLine(sku, qty, self.inventory.get(sku).price_cents) for sku, qty in items]
            for sku, qty in wanted.items():
                self.inventory.remove_stock(sku, qty)
            order = Order(id=self._next_id, lines=lines, discounts=list(discounts))
            self._next_id += 1
            self._orders[order.id] = order
            return order

    def get(self, order_id):
        try:
            return self._orders[order_id]
        except KeyError:
            raise UnknownOrder(order_id) from None

    def orders(self):
        return [self._orders[i] for i in sorted(self._orders)]

    def cancel(self, order_id):
        with self._lock:
            order = self.get(order_id)
            if order.status == 'cancelled':
                raise OrderStateError(f'order {order_id} is already cancelled')
            for line in order.lines:
                self.inventory.add_stock(line.sku, line.qty)
            order.status = 'cancelled'
            return order

    def total_cents(self, order):
        net = apply_discounts(order.subtotal_cents, order.discounts)
        return net + tax_cents(net)
