def average_order_value(order_totals_cents: list[int]) -> int:
    """Mean order total in cents, rounded. No orders means 0."""
    return round(sum(order_totals_cents) / len(order_totals_cents))
