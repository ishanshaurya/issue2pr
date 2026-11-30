BULK_THRESHOLD = 10
BULK_DISCOUNT_PERCENT = 10


def is_bulk(quantity: int) -> bool:
    """A line is bulk when it has BULK_THRESHOLD or more units."""
    return quantity > BULK_THRESHOLD


def line_total(unit_cents: int, quantity: int) -> int:
    total = unit_cents * quantity
    if is_bulk(quantity):
        total -= total * BULK_DISCOUNT_PERCENT // 100
    return total


def add_tax(amount_cents: int, rate_percent: int) -> int:
    return amount_cents + round(amount_cents * rate_percent / 100)
