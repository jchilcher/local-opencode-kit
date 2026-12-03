import pytest
from solution import parse_ini


def test_example():
    text = 'g = 1\n[server]\nhost = example.com   ; main host\nmotd = "  hi ; there  "\n'
    assert parse_ini(text) == {"": {"g": "1"}, "server": {"host": "example.com", "motd": "  hi ; there  "}}


def test_sections_and_trim():
    assert parse_ini("[ a ]\n  x   =   1  \ny=2\n[b]\nz = 3") == {"a": {"x": "1", "y": "2"}, "b": {"z": "3"}}


def test_comments_blank_and_empty_section():
    text = "; top\n\n# also\n[a]\n   ; indented comment\n\n[b]\n"
    assert parse_ini(text) == {"a": {}, "b": {}}


def test_no_global_section_when_empty():
    assert "" not in parse_ini("[a]\nx=1")
    assert parse_ini("") == {}


def test_inline_comments():
    text = "[a]\nx = b;c\ny = b ;c\nz = b\t# c\nu = http://h/p#frag\nv = ;all comment\nw=#x\n"
    assert parse_ini(text) == {"a": {"x": "b;c", "y": "b", "z": "b", "u": "http://h/p#frag", "v": "", "w": "#x"}}


def test_equals_in_value():
    assert parse_ini("[a]\nexpr = x=y+1") == {"a": {"expr": "x=y+1"}}


def test_quoted_values():
    text = ('[q]\n'
            'a = "  hi  "\n'
            'b = "x ; y # z"   ; trailing comment\n'
            'c = "line1\\nline2\\tend"\n'
            'd = "say \\"hi\\" \\\\ ok"\n'
            'e = ""\n')
    assert parse_ini(text) == {"q": {"a": "  hi  ", "b": "x ; y # z", "c": "line1\nline2\tend",
                                     "d": 'say "hi" \\ ok', "e": ""}}


def test_duplicates_and_merge():
    text = "[a]\nx=1\n[b]\ny=2\n[a]\nx=3\nz=4\n"
    assert parse_ini(text) == {"a": {"x": "3", "z": "4"}, "b": {"y": "2"}}


def test_case_sensitive_keys():
    assert parse_ini("[a]\nKey=1\nkey=2") == {"a": {"Key": "1", "key": "2"}}


@pytest.mark.parametrize("text", ["[a]\njust text", "[a", "[a]\nx = \"open", "[a]\nx = \"v\" junk",
                                  "[a]\nx = \"v\";c"])
def test_errors(text):
    with pytest.raises(ValueError):
        parse_ini(text)
