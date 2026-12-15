"""3.7.20: labels and renderables in cells.

- A long title, subtitle or caption no longer pushes a table that fits
  into card mode in ``render(width)``.
- In card mode a title with ``title_position='border'`` falls back to the
  line right above the cards, under the subtitle, as above a table.
- A Card, Grid or widget used as a cell value keeps its lines inside the
  cell instead of breaking the frame.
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


def _rectangular(text):
    lines = strip_ansi(text).split('\n')
    widths = {visible_width(line) for line in lines}
    return len(widths) == 1 and all(
        line[:1] in '+|╭│╰├' for line in lines)


class TestRenderableCells(object):
    def test_card_in_cell_keeps_the_frame(self):
        card = Card('C', body='hello world')
        out = str(Table([['x', card], [card, 'y']], headers=['a', 'b']))
        assert _rectangular(out), out
        lines = _lines(out)
        assert '|                 | │ hello world │ |' in lines
        assert lines == _lines(str(Table(
            [['x', str(card)], [str(card), 'y']], headers=['a', 'b'])))

    def test_small_grid_in_cell_keeps_the_frame(self):
        grid = Grid([Card('C', body='hi')], width=20)
        out = str(Table([['x', grid]], headers=['a', 'b']))
        assert _rectangular(out), out

    @pytest.mark.parametrize('style', ['rounded', 'markdown', 'ascii_rows'])
    def test_card_in_cell_other_styles(self, style):
        card = Card('C', body='hello world')
        out = str(Table([['x', card]], headers=['a', 'b'],
                        style_name=style))
        widths = {visible_width(line)
                  for line in strip_ansi(out).split('\n')}
        assert len(widths) == 1, out

