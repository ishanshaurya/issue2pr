from minilib.slugify import slugify


def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_collapses_punctuation_and_trims():
    assert slugify("  --Rock & Roll!--  ") == "rock-roll"
