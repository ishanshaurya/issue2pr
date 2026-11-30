from minilib.stats import average_order_value


def test_average_rounds_to_cent():
    assert average_order_value([100, 200, 201]) == 167


def test_no_orders_is_zero():
    assert average_order_value([]) == 0
