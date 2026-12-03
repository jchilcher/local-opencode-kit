from solution import slugify


def test_basic():
    assert slugify("Hello, World!") == "hello-world"


def test_underscores_and_spaces():
    assert slugify("  a__b  ") == "a-b"


def test_digits_kept():
    assert slugify("Top 10 Tips") == "top-10-tips"


def test_non_ascii_is_separator():
    assert slugify("Café Crème") == "caf-cr-me"


def test_empty_results():
    assert slugify("") == ""
    assert slugify("!!! ---") == ""


def test_already_slug():
    assert slugify("already-a-slug") == "already-a-slug"


def test_runs_collapse():
    assert slugify("a -- b ... c") == "a-b-c"
