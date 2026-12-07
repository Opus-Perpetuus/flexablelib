"""
3.7.13: colour specs read the same everywhere -- HTML/Excel colours and
contrast checks see attributes on either side of the background and the
16 base colours given as 256-palette indexes.
"""

import pytest

from flexablelib.colors import background_hex, foreground_hex, spec_to_css


@pytest.mark.parametrize('spec', ['white on bold blue', 'white on blue bold',
                                  'bold white on blue'])
def test_css_keeps_background_and_weight_wherever_bold_sits(spec):
    css = spec_to_css(spec)
    assert 'background-color:#2563EB' in css
    assert 'color:#F9FAFB' in css
    assert 'font-weight:600' in css


def test_background_hex_skips_attributes_before_the_colour():
    assert background_hex('black on underline yellow') == 'CA8A04'
    assert background_hex('black on bold') is None


@pytest.mark.parametrize('index, name', [(0, 'black'), (1, 'red'), (7, 'white'),
                                         (8, 'bright_black'), (9, 'bright_red'),
                                         (15, 'bright_white')])
def test_base_palette_indexes_get_the_named_colour(index, name):
    assert foreground_hex(f'color:{index}') == foreground_hex(name)
    assert foreground_hex(str(index)) == foreground_hex(name)
    assert background_hex(f'on colour:{index}') == background_hex(f'on {name}')


def test_css_paints_a_base_palette_spec_the_terminal_draws():
    from flexablelib.colors import parse_spec
    assert parse_spec('color:1 on colour:4') == '\x1b[38;5;1;48;5;4m'
    css = spec_to_css('color:1 on colour:4')
    assert css == 'background-color:#2563EB;color:#991B1B'


fc = pytest.importorskip('flexablelib_components')


def test_spec_colors_sees_attributes_after_the_background():
    from flexablelib_tui.accessibility import spec_colors
    fg, bg, attrs = spec_colors('white on blue reverse bold')
    assert bg == spec_colors('on blue')[1]
    assert attrs == ('reverse', 'bold')


@pytest.mark.parametrize('spec', ['reverse red', 'red reverse', 'on red reverse'])
def test_contrast_of_reverse_with_a_missing_half_uses_the_swapped_default(spec):
    from flexablelib_components.base import Theme
    from flexablelib_tui.accessibility import contrast_ratio, spec_colors
    theme = Theme(selection=spec)
    red = spec_colors('red')[0]
    if spec.startswith('on '):
        # default foreground on red, reversed: red text on the foreground.
        expected = contrast_ratio(red, theme.foreground)
    else:
        # red text on the default background, reversed: background on red.
        expected = contrast_ratio(theme.background, red)
    assert theme.contrast()['selection'] == round(expected, 2)
