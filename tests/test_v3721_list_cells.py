"""3.7.21: a list or tuple used as a cell value is written like any other
value instead of raising TypeError."""

import pytest

import flexablelib as F
from flexablelib.text_width import visible_width


@pytest.mark.parametrize('value', [['a', 'b'], ('x', 1), [], (), [1, [2]]])
def test_list_cell_renders_as_its_str(value):
    table = F.Table(headers=['v', 'n'], rows=[[value, 1]])
    lines = str(table).split('\n')
    assert any(str(value) in line for line in lines)
    assert len({visible_width(line) for line in lines}) == 1


def test_list_cells_in_cards_and_exports():
    table = F.Table(headers=['v', 'n'], rows=[[['a', 'b'], ('x', 1)]])
    assert "('x'," in table.render(width=14)
    assert '"[\'a\', \'b\']"' in table.to_csv()
    assert "('x', 1)" in table.to_markdown()


def test_value_is_kept():
    table = F.Table(headers=['v'], rows=[[['a', 'b']]])
    str(table)
    assert table.rows[0][0] == ['a', 'b']
