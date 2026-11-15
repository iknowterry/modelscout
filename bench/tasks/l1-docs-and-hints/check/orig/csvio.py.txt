import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .errors import ValidationError
from .inventory import Inventory
from .models import Product
FIELDS = ['sku', 'name', 'price', 'quantity']

def parse_price(text):
    cleaned = text.strip().lstrip('$').replace(',', '')
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValidationError(f'invalid price: {text!r}') from None
    cents = value * 100
    if not value.is_finite() or value < 0 or cents != cents.to_integral_value():
        raise ValidationError(f'invalid price: {text!r}')
    return int(cents)

def format_price(cents):
    dollars, rem = divmod(cents, 100)
    return f'{dollars}.{rem:02d}'

def read_products(fileobj):
    reader = csv.DictReader(fileobj)
    for column in FIELDS:
        if column not in (reader.fieldnames or []):
            raise ValidationError(f'missing column: {column}')
    products = []
    for number, row in enumerate(reader, start=1):
        try:
            price = parse_price(row['price'])
        except ValidationError as exc:
            raise ValidationError(f'row {number}: {exc}') from None
        try:
            quantity = int(row['quantity'])
        except ValueError:
            raise ValidationError(f"row {number}: invalid quantity: {row['quantity']!r}") from None
        if quantity < 0:
            raise ValidationError(f"row {number}: invalid quantity: {row['quantity']!r}")
        products.append(Product(sku=row['sku'].strip(), name=row['name'].strip(), price_cents=price, quantity=quantity))
    return products

def write_products(products, fileobj):
    writer = csv.DictWriter(fileobj, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    for product in products:
        writer.writerow({'sku': product.sku, 'name': product.name, 'price': format_price(product.price_cents), 'quantity': product.quantity})

def load_catalog(path):
    inventory = Inventory()
    if not Path(path).exists():
        return inventory
    with open(path, newline='') as fileobj:
        for product in read_products(fileobj):
            inventory.add_product(product)
    return inventory

def save_catalog(inventory, path):
    with open(path, 'w', newline='') as fileobj:
        write_products(list(inventory), fileobj)

def write_orders(service, fileobj):
    writer = csv.writer(fileobj, lineterminator='\n')
    writer.writerow(['id', 'status', 'units', 'total'])
    for order in service.orders():
        writer.writerow([order.id, order.status, order.units, format_price(service.total_cents(order))])
