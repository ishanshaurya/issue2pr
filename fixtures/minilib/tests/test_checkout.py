from minilib.checkout import total


def test_no_coupon():
    assert total([(1000, 2)], tax_rate_percent=10) == 2200


def test_coupon_comes_off_before_tax():
    # (2000 - 500) * 1.10
    assert total([(1000, 2)], tax_rate_percent=10, coupon_cents=500) == 1650


def test_coupon_larger_than_subtotal_is_free_not_negative():
    assert total([(300, 1)], tax_rate_percent=10, coupon_cents=1000) == 0
