from __future__ import annotations
from .errors import OutOfStock, UnknownProduct, ValidationError

class Inventory:

    def __init__(self):
        self._products = {}

    def __len__(self):
        return len(self._products)

    def __contains__(self, sku):
        return sku in self._products

    def __iter__(self):
        for sku in sorted(self._products):
            yield self._products[sku]

    def add_product(self, product):
        if product.sku in self._products:
            raise ValidationError(f'duplicate sku: {product.sku}')
        if product.price_cents < 0:
            raise ValidationError(f'negative price for {product.sku}')
        if product.quantity < 0:
            raise ValidationError(f'negative quantity for {product.sku}')
        self._products[product.sku] = product

    def get(self, sku):
        try:
            return self._products[sku]
        except KeyError:
            raise UnknownProduct(sku) from None

    def add_stock(self, sku, qty):
        if qty <= 0:
            raise ValidationError(f'quantity must be positive: {qty}')
        product = self.get(sku)
        product.quantity += qty
        return product.quantity

    def remove_stock(self, sku, qty):
        if qty <= 0:
            raise ValidationError(f'quantity must be positive: {qty}')
        product = self.get(sku)
        if product.quantity < qty:
            raise OutOfStock(sku, qty, product.quantity)
        product.quantity -= qty
        return product.quantity

    def low_stock(self, threshold=5):
        return [p for p in self if p.quantity < threshold]

    def total_value_cents(self):
        return sum((p.price_cents * p.quantity for p in self))

    def by_category(self):
        groups = {}
        for product in self:
            groups.setdefault(product.category, []).append(product)
        return groups
