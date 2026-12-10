"""
3.7.18: colour specs read the same in the terminal and in HTML/Excel --
an int index keeps its colour, ``reverse`` swaps the halves and any
whitespace separates words.
"""

import re

import pytest

import flexablelib as fl
from flexablelib.colors import (background_hex, foreground_hex, parse_spec,
                                spec_to_css)
from flexablelib.writers import to_simple_html


def test_int_index_gives_the_same_css_as_its_string():
    assert spec_to_css(93) == spec_to_css('93') == 'color:#8700FF'
    assert foreground_hex(196) == 'FF0000'


def test_int_coloured_merge_keeps_its_colour_in_html():
    table = fl.Table([[1, 2], [3, 4]], headers=['a', 'b'])
    table.merge_cells(0, 0, 0, 1, color=93)
    cell = re.search(r'<td[^>]*colspan[^>]*>', to_simple_html(table)).group(0)
    assert 'color:#8700FF' in cell


def test_reverse_swaps_fill_and_text_like_the_terminal():
    assert background_hex('reverse red on white') == background_hex('on red')
    assert foreground_hex('reverse red on white') == foreground_hex('white')
    css = spec_to_css('bold reverse red on white')
    assert 'background-color:#DC2626' in css
    assert 'color:#F9FAFB' in css
    assert 'font-weight:600' in css


def test_reverse_with_one_half_only_paints_the_other_side():
    assert background_hex('reverse green') == background_hex('on green')
    assert foreground_hex('reverse green') is None
    assert foreground_hex('reverse on blue') == foreground_hex('blue')
    assert background_hex('reverse on blue') is None


@pytest.mark.parametrize('spec', ['red\ton\twhite', 'red\non white',
                                  '  red   on\twhite  ', 'on\twhite red'])
def test_any_whitespace_separates_words(spec):
    words = ' '.join(spec.split())
    assert parse_spec(spec) == parse_spec(words)
    assert spec_to_css(spec) == spec_to_css(words)


def test_lone_on_is_still_an_error():
    with pytest.raises(ValueError):
        parse_spec('on')


def test_tui_contrast_reads_tabs_like_spaces():
    accessibility = pytest.importorskip('flexablelib_tui.accessibility')
    assert (accessibility.spec_colors('black\ton\twhite')
            == accessibility.spec_colors('black on white'))
