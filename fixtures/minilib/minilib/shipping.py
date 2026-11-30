FLAT_RATE_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000


def shipping_cents(order_cents: int) -> int:
    if order_cents >= FREE_SHIPPING_FROM_CENTS:
        return 0
    return FLAT_RATE_CENTS
