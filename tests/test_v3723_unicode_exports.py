"""3.7.23: a stranded emoji selector, and backslashes before a pipe in Markdown.

U+FE0F promotes the character before it to two columns even when an escape
sits between them ('⚠\\x1b[0m\\ufe0f'), and ``visible_width`` counted it so.
The cutting functions walked each run of text on its own and gave the
selector no width, so ``partition_by_width``, ``truncate_to_width`` and
``splice_by_width`` (and the C frame cut) worked one column short of what
``visible_width`` measured.

``to_markdown`` escaped a pipe as ``\\|`` but left the backslashes before it
alone. GitHub reads any ``\\|`` as an escaped pipe and drops its backslash,
so a cell holding ``x\\|y`` rendered as ``x|y``.
"""

import random

import pytest

from flexablelib import Table, _frames
from flexablelib import text_width as tw

STRANDED = '⚠\x1b[0m\ufe0f'

try:
    from flexablelib_speedups import _frames as _c_frames
except ImportError:  # pragma: no cover - the C frames are optional
    _c_frames = None


def test_stranded_selector_counts_in_partition():
    assert tw.visible_width(STRANDED) == 2
    before, inside, after = tw.partition_by_width(STRANDED + 'ab', 2, 3)
    assert before == STRANDED
    assert inside == 'a' and after == 'b'


def test_stranded_selector_counts_in_truncate():
    text = STRANDED + 'abc'
    assert tw.visible_width(text) == 5
    cut = tw.truncate_to_width(text, 4, '')
    assert tw.visible_width(cut) <= 4
    assert tw.strip_ansi(cut) == '⚠\ufe0fab'


def test_stranded_selector_counts_in_splice():
    text = STRANDED + 'ab'
    out = tw.splice_by_width(text, 2, 3, 'X')
    assert tw.strip_ansi(out) == '⚠\ufe0fXb'
    assert tw.visible_width(out) == tw.visible_width(text)


def test_selector_after_wide_or_nothing_stays_zero():
    for text in ('漢\x1b[0m\ufe0fa', '\x1b[1m\ufe0fa', '\u0301\x1b[0m\ufe0fa'):
        before, inside, _ = tw.partition_by_width(text, 0, tw.visible_width(text) - 1)
        assert tw.visible_width(before + inside) == tw.visible_width(text) - 1


def test_expand_tabs_after_stranded_selector():
    assert tw.expand_tabs(STRANDED + '\tx', 4) == STRANDED + '  x'


def test_slice_columns_counts_stranded_selector():
    assert _frames._py_slice_columns(STRANDED + 'ab', 2, 1) == '\x1b[0ma\x1b[0m'


@pytest.mark.skipif(_c_frames is None, reason='flexablelib-speedups not built')
def test_c_frames_match_python_on_selectors():
    rng = random.Random(3723)
    alphabet = ['⚠', 'a', '漢', '\ufe0f', '\x1b[31m', '\x1b[0m', '\u0301', '👍']
    for _ in range(3000):
        text = ''.join(rng.choice(alphabet) for _ in range(rng.randint(0, 8)))
        width = rng.randint(0, tw.visible_width(text) + 1)
        start = rng.randint(0, width)
        assert _c_frames.truncate(text, width, '..') == \
            tw.truncate_to_width(text, width, '..')
        assert _c_frames.slice_columns(text, start, width) == \
            _frames._py_slice_columns(text, start, width)
        assert tw.visible_width(tw.truncate_to_width(text, width, '')) <= width


@pytest.mark.parametrize('value, written', [
    ('x\\|y', 'x\\\\\\|y'),
    ('|', '\\|'),
    ('a\\\\|', 'a\\\\\\\\\\|'),
    ('C:\\dir', 'C:\\dir'),
])
def test_markdown_doubles_backslashes_before_pipes(value, written):
    md = Table([[value]], headers=['h']).to_markdown(align=False)
    assert md.splitlines()[-1][2:-1].rstrip() == written


@pytest.mark.parametrize('value', ['x\\|y', '|', '\\|', 'a\\\\|b', 'p|q|', 'C:\\dir'])
def test_markdown_pipes_round_trip(value):
    md = Table([[value, 'z']], headers=['h', 'k']).to_markdown()
    back = Table.from_markdown(md)
    assert back.to_markdown() == md
    assert '| ' + Table([[value]], headers=['h']).to_markdown(align=False) \
        .splitlines()[-1][2:] in back.to_markdown(align=False)


def test_old_markdown_reads_as_github_renders_it():
    # '\\\\|' was what 3.7.22 wrote for 'x\\|y'; GitHub shows it as 'x|y'.
    back = Table.from_markdown('| h |\n| --- |\n| x\\\\|y |')
    assert 'x\\|y' in back.to_markdown(align=False)
