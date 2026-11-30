from minilib.text import truncate


def test_short_text_is_unchanged():
    assert truncate("hello", 8) == "hello"


def test_long_text_is_cut_to_width_with_ellipsis():
    assert truncate("hello world", 8) == "hello w…"
