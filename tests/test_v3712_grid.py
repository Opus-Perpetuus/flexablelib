"""Regressions fixed in 3.7.12: Grid padding no longer makes a fitting child fail."""

import pytest

from flexablelib.layout import Card, Grid, GridCell, strip_ansi
from flexablelib.text_width import visible_width


def _card():
    return Card(title='T', fields=[('k', 'v')])


def _widths(text):
    return {visible_width(strip_ansi(line)) for line in str(text).split('\n')}


@pytest.mark.parametrize('width,padding,border', [
    (8, 2, 'single'), (10, 3, 'single'), (13, 5, 'single'),
    (8, 3, None), (12, 5, None),
])
def test_padding_gives_way_to_a_card_that_fits_the_width(width, padding,
                                                         border):
    grid = Grid([_card()], border=border, padding=padding, use_colors=False)
    out = grid.render(width=width)
    assert 'T' in out and 'v' in out
    assert max(_widths(out)) <= width
    if border:
        assert len(_widths(out)) == 1


def test_cell_padding_gives_way_too():
    grid = Grid([GridCell(_card(), padding=4)], border='single',
                use_colors=False)
    out = grid.render(width=9)
    assert _widths(out) == {9}


def test_padding_kept_when_the_card_fits_inside_it():
    out = Grid([_card()], border='single', padding=2,
               use_colors=False).render(width=20)
    assert all(line.startswith('│  ') for line in out.split('\n')[1:-1])


def test_card_wider_than_the_grid_still_raises():
    with pytest.raises(ValueError):
        Grid([_card()], border='single', padding=1,
             use_colors=False).render(width=4)


def test_two_columns_with_padding_stack_then_fit():
    grid = Grid([_card(), _card()], columns=2, border='single', padding=3,
                use_colors=False)
    out = grid.render(width=10)
    assert out.count('T') == 2
    assert _widths(out) == {10}
