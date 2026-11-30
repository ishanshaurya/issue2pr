from minilib.pricing import add_tax, is_bulk, line_total


def test_below_threshold_is_not_bulk():
    assert not is_bulk(9)


def test_threshold_is_bulk():
    assert is_bulk(10)


def test_small_line_has_no_discount():
    assert line_total(500, 2) == 1000


def test_bulk_line_gets_ten_percent_off():
    assert line_total(100, 20) == 1800


def test_add_tax_rounds_to_cent():
    assert add_tax(999, 8) == 1079
