from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, field
from .money import format_money

@dataclass(frozen=True)
class SalesSummary:
    order_count: int
    units_sold: int
    revenue_cents: int
    top_skus: list[tuple[str, int]] = field(default_factory=list)

def summarize(service, top_n=3):
    units_by_sku = Counter()
    revenue = 0
    count = 0
    for order in service.orders():
        if order.status == 'cancelled':
            continue
        count += 1
        revenue += service.total_cents(order)
        for line in order.lines:
            units_by_sku[line.sku] += line.qty
    ranked = sorted(units_by_sku.items(), key=lambda item: (-item[1], item[0]))
    return SalesSummary(count, sum(units_by_sku.values()), revenue, ranked[:top_n])

def format_summary(summary):
    lines = [f'Orders: {summary.order_count}', f'Units sold: {summary.units_sold}', f'Revenue: {format_money(summary.revenue_cents)}']
    if summary.top_skus:
        lines.append('Top products:')
        for rank, (sku, units) in enumerate(summary.top_skus, start=1):
            lines.append(f'  {rank}. {sku} - {units} units')
    return '\n'.join(lines)

def stock_report(inventory, threshold=5):
    lines = []
    for product in inventory:
        flag = ' LOW' if product.quantity < threshold else ''
        lines.append(f'{product.sku:<8} {product.name:<20} {product.quantity:>5}{flag}')
    lines.append(f'Total value: {format_money(inventory.total_value_cents())}')
    return '\n'.join(lines)
