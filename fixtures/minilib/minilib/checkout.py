from minilib.coupons import apply_flat
from minilib.pricing import add_tax, line_total


def total(lines: list[tuple[int, int]], tax_rate_percent: int, coupon_cents: int = 0) -> int:
    """Order total in cents. `lines` is a list of (unit_cents, quantity)."""
    subtotal = sum(line_total(unit, qty) for unit, qty in lines)
    taxed = add_tax(subtotal, tax_rate_percent)
    return apply_flat(taxed, coupon_cents)
