"""3.7.24: a spec with several colours in one half is drawn with the last
one (the terminal keeps the last SGR colour), and the contrast check, the
HTML/CSS export and the cell background read that same colour."""
import pytest

from flexablelib.colors import (background_hex, foreground_hex, parse_spec,
                                spec_to_css)

tui = pytest.importorskip('flexablelib_tui.accessibility')


def test_last_background_wins_in_hex_and_css():
    spec = 'black on #ffffff #000000'
    assert parse_spec(spec).endswith('48;2;0;0;0m')
    assert background_hex(spec) == '000000'
    assert 'background-color:#000000' in spec_to_css(spec)


def test_last_foreground_wins():
    assert foreground_hex('#ff0000 #0000ff') == '0000FF'
    assert foreground_hex('red bold #00ff00') == '00FF00'


def test_reverse_uses_last_colours():
    spec = 'reverse #111111 #222222 on #333333 #444444'
    assert background_hex(spec) == '222222'
    assert foreground_hex(spec) == '444444'


def test_spec_colors_last_wins_so_invisible_text_is_caught():
    fg, bg, _ = tui.spec_colors('black on white black')
    assert bg == tui.parse_color('black')
    assert round(tui.contrast_ratio(fg, bg), 2) == 1.0
    fg, bg, _ = tui.spec_colors('#ff0000 #0000ff on #000000')
    assert fg == (0, 0, 255)


def test_single_colour_specs_unchanged():
    assert foreground_hex('bold red on white') == foreground_hex('red')
    assert background_hex('white on bold blue') == background_hex('white on blue')
    assert tui.spec_colors('red on blue')[0] == tui.parse_color('red')
