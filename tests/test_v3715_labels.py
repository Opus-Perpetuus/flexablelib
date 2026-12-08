import pytest

from flexablelib import Table
from flexablelib.text_width import visible_width


def _table(rows=1):
    table = Table(headers=['a'])
    for _ in range(rows):
        table.add_row(['x'])
    return table


@pytest.mark.parametrize('attr', ['title', 'subtitle', 'caption'])
@pytest.mark.parametrize('text', ['🙂', '0.🙂|-', '中文', '🙂\n🙂'])
def test_wide_label_at_width_one_does_not_recurse(attr, text):
    table = _table(rows=0)
    setattr(table, attr, text)
    out = table.render(width=1)
    assert all(visible_width(line) <= 1 for line in str(out).split('\n'))


def test_wide_title_over_cards_reaches_the_card_check():
    table = _table()
    table.title = '🙂'
    table.cell_padding = 0
    with pytest.raises(ValueError, match='too narrow'):
        table.render(width=1)


def test_wide_title_still_wraps_when_it_fits():
    table = _table(rows=0)
    table.title = '🙂🙂'
    out = str(table.render(width=2))
    assert '🙂\n🙂' in out
