# -*- coding: utf-8 -*-
"""3.7.25: a bordered cell's padding gives way to content that cannot get
narrower (a wide character in a one-column slot) instead of cutting it."""
import collections

from flexablelib.layout import Grid, GridCell
from flexablelib.text_width import strip_ansi, visible_width

BOX = set('─│┌┐└┘├┤┬┴┼')


def _chars(text):
    return collections.Counter(c for c in strip_ansi(text)
                               if c not in BOX and not c.isspace())


def test_wide_char_in_narrow_bordered_track_keeps_its_glyph():
    out = Grid(['abc', '中'], border='single',
               column_widths=['1fr', 3]).render(width=12)
    assert '中' in out
    assert {visible_width(line) for line in out.split('\n')} == {12}


def test_emoji_with_modifier_survives_padding():
    out = Grid(['x' * 6, '👍🏽'], border='single', gap=1,
               column_widths=['auto', ('1fr', 3, 8)]).render(width=14)
    assert _chars(out) == _chars('x' * 6 + '👍🏽')


def test_cjk_word_in_padded_track_loses_no_letter():
    words = '長い単語です ok'
    out = Grid([GridCell(words, padding=2), 'a'], border='single',
               column_widths=[5, 'auto']).render(width=12)
    assert _chars(out) == _chars(words + 'a')


def test_padding_stays_when_content_fits():
    out = Grid(['ab', 'cd'], border='single',
               column_widths=[4, 4]).render(width=11)
    assert out.split('\n')[1] == '│ ab │ cd │'


def test_wide_char_in_one_column_track_stacks_instead_of_vanishing():
    out = Grid(['中', 'x'], columns=2, gap=1).render(width=3)
    assert '中' in out and 'x' in out
    assert max(visible_width(line) for line in out.split('\n')) <= 3


def test_one_column_tracks_that_fit_keep_their_columns():
    assert Grid(['a', 'b'], columns=2, gap=1).render(width=3) == 'a b'
