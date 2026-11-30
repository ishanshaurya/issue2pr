from minilib.shipping import shipping_cents


def test_flat_rate_under_threshold():
    assert shipping_cents(1000) == 499


def test_free_from_threshold():
    assert shipping_cents(5000) == 0


def test_express_adds_surcharge():
    assert shipping_cents(1000, express=True) == 1499
