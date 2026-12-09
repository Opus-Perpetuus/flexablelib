"""3.7.16: Hangul jamo widths and LaTeX rows starting with '[' or '*'.

Conjoining Hangul vowels and final consonants (U+1160-U+11FF,
U+D7B0-U+D7FF) measured one column each, so decomposed Korean (NFD, the
way macOS stores file names) came out wider than the terminal draws it:
'가' spelled U+1100 U+1161 measured 3 instead of 2, and the borders after
it were pushed out.

``to_latex`` wrote each row straight after the previous line's ``\\\\``,
which skips spaces and the line break looking for ``*`` or ``[length]``:
a row whose first cell started with ``[`` ('[1] citation') stopped LaTeX
with "Missing number", and a leading ``*`` was swallowed.
"""

import unicodedata

import pytest

from flexablelib import Table, fast
from flexablelib import text_width as tw

WIDTHS = [tw.visible_width, fast.visible_width]


@pytest.mark.parametrize('width', WIDTHS)
@pytest.mark.parametrize('word', ['가', '각', '한국어', '힣'])
def test_decomposed_hangul_measures_like_composed(width, word):
    nfd = unicodedata.normalize('NFD', word)
    assert nfd != word
    assert width(nfd) == width(word) == 2 * len(word)


@pytest.mark.parametrize('width', WIDTHS)
def test_conjoining_jamo_are_zero_width(width):
    # Old-Korean syllable: leading consonant, vowel, extended-B final.
    assert width('\u1100\u1161\ud7cb') == 2
    assert width('\u1160') == 0
    assert width('\u11ff') == 0
    assert width('\ud7b0') == 0
    # Leading consonants stay two columns.
    assert width('\u1100') == 2
    assert width('\ua960') == 2


def test_decomposed_hangul_table_pads_like_composed():
    def render(word):
        return Table([[word, 'x'], ['abcdef', 'y']],
                     headers=['a', 'b']).render()
    nfd = unicodedata.normalize('NFD', '한국어')
    assert unicodedata.normalize('NFC', render(nfd)) == render('한국어')


@pytest.mark.parametrize('lead', ['[1] ref', '*note', '[', '*'])
def test_latex_row_cannot_start_with_bracket_or_star(lead):
    tex = Table([['a', 'b'], [lead, '[x]'], ['c', '*d']],
                headers=['h', 'k']).to_latex()
    rows = [line for line in tex.splitlines()
            if line.endswith(r' \\')]
    assert len(rows) == 4
    for line in rows:
        assert line.lstrip()[:1] not in ('[', '*')
    assert ('{' + lead[0] + '}' + lead[1:] + ' & [x]') in tex
    # Only the start of a row needs it; other cells are left alone.
    assert 'c & *d' in tex


def test_latex_header_starting_with_bracket():
    tex = Table([['1', '2']], headers=['[m]', '*k']).to_latex()
    assert r'{[}m] & *k \\' in tex
