from __future__ import annotations
from decimal import ROUND_HALF_UP, Decimal
from typing import Union
Number = Union[int, str, Decimal]

def round_half_up(value):
    return int(Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP))

def format_money(cents):
    sign = '-' if cents < 0 else ''
    dollars, rem = divmod(abs(cents), 100)
    return f'{sign}${dollars:,}.{rem:02d}'
