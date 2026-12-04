import pytest

from app.textformat import plain_text


@pytest.mark.parametrize(("markdown", "plain"), [
    ("# Optics\n\n**Lens** power is *one* over <u>focal</u> length", "Optics Lens power is one over focal length"),
    ("- one\n- two\n1. three", "one two three"),
    ("- [ ] buy\n- [x] read", "buy read"),
    ("> a quote\n\n~~old~~ `code`", "a quote old code"),
    ("see [the docs](https://x.io) &amp; more", "see the docs & more"),
    ("2 * 3 * 4 = 24 and snake_case_name", "2 * 3 * 4 = 24 and snake_case_name"),  # not italic
    ("lens power is one over focal length", "lens power is one over focal length"),  # a transcript stays the same
])
def test_plain_text(markdown, plain):
    assert plain_text(markdown) == plain
