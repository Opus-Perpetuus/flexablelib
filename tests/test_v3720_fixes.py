"""3.7.20: labels and renderables in cells.

- A long title, subtitle or caption no longer pushes a table that fits
  into card mode in ``render(width)``.
- In card mode a title with ``title_position='border'`` falls back to the
  line right above the cards, under the subtitle, as above a table.
"""

import pytest

from flexablelib import Table
from flexablelib.layout import Card, Grid
from flexablelib.text_width import strip_ansi, visible_width

LONG = 'A very long title that does not fit'


def _table(rows=None, **options):
    table = Table(rows or [[1, 2], [3, 4]], headers=['a', 'b'])
    for name, value in options.items():
        setattr(table, name, value)
    return table


def _lines(text):
    return [line.rstrip() for line in strip_ansi(text).split('\n')]


class TestLongLabelsKeepTheTable(object):
    @pytest.mark.parametrize('options', [
        {'title': LONG},
        {'title': LONG, 'title_position': 'border'},
        {'title': LONG, 'subtitle': 'sub', 'title_position': 'border'},
        {'subtitle': LONG + ' ' + LONG},
        {'caption': LONG},
    ])
    def test_long_label_does_not_force_cards(self, options):
        table = _table(**options)
        assert table.render_mode(24) == 'table'
        out = _lines(table.render(width=24))
        assert '| 1 | 2 |' in out
        assert all(visible_width(line) <= 24 for line in out)

    def test_render_matches_max_width(self):
        rendered = _table(title=LONG, subtitle='sub',
                          title_position='border').render(width=24)
        fixed = _table(title=LONG, subtitle='sub',
                       title_position='border', max_width=24)
        assert rendered == str(fixed)

    def test_columns_too_wide_still_go_to_cards(self):
        table = Table([['a long value here', 'another long value']],
                      headers=['first column', 'second column'])
        table.title = LONG
        assert table.render_mode(12) == 'cards'


class TestBorderTitleInCardMode(object):
    def test_border_title_goes_under_the_subtitle(self):
        table = _table(title='Short', subtitle='sub',
                       title_position='border', breakpoints={'cards': 40})
        assert table.render_mode(30) == 'cards'
        out = _lines(table.render(width=30))
        assert out[0].strip() == 'sub'
        assert out[1].strip() == 'Short'

    def test_plain_title_stays_over_the_subtitle(self):
        table = _table(title='Short', subtitle='sub',
                       breakpoints={'cards': 40})
        out = _lines(table.render(width=30))
        assert out[0].strip() == 'Short'
        assert out[1].strip() == 'sub'

    def test_multiline_subtitle_then_border_title(self):
        table = _table(title='Short', subtitle='one\ntwo',
                       title_position='border', breakpoints={'cards': 40})
        out = [line.strip() for line in _lines(table.render(width=30))]
        assert out[:3] == ['one', 'two', 'Short']


