from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Union
from .errors import ValidationError
from .money import round_half_up

@dataclass(frozen=True)
class Discount:
    kind: str
    value: Union[int, float, Decimal]

    def __post_init__(self):
        if self.kind not in ('percent', 'fixed'):
            raise ValidationError(f'unknown discount kind: {self.kind!r}')
        if self.value < 0:
            raise ValidationError('discount value must not be negative')
        if self.kind == 'percent' and self.value > 100:
            raise ValidationError('percent discount must be at most 100')

def percent_off(pct):
    return Discount('percent', pct)

def fixed_off(cents):
    return Discount('fixed', cents)

def apply_discounts(subtotal_cents, discounts):
    total = subtotal_cents
    for discount in discounts:
        if discount.kind == 'percent':
            cut = round_half_up(Decimal(total) * Decimal(str(discount.value)) / 100)
        else:
            cut = int(discount.value)
        total = max(0, total - cut)
    return total

def tax_cents(amount_cents, rate=None):
    if rate is None:
        rate = Decimal('0.08')
    return round_half_up(Decimal(amount_cents) * Decimal(str(rate)))
