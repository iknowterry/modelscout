from __future__ import annotations

class ShopError(Exception):
    pass

class ValidationError(ShopError, ValueError):
    pass

class UnknownProduct(ShopError):

    def __init__(self, sku):
        super().__init__(f'unknown product: {sku}')
        self.sku = sku

class OutOfStock(ShopError):

    def __init__(self, sku, requested, available):
        super().__init__(f'out of stock: {sku} (requested {requested}, available {available})')
        self.sku = sku
        self.requested = requested
        self.available = available

class UnknownOrder(ShopError):

    def __init__(self, order_id):
        super().__init__(f'unknown order: {order_id}')
        self.order_id = order_id

class OrderStateError(ShopError):
    pass
