"""
3.7.22: the pure-Python width tables are the C extension's tables.

`text_width.char_width` used to ask `unicodedata` at runtime while the C
extension searched tables generated once from Unicode 16. On Python 3.8-3.13
the interpreter ships an older Unicode, so characters Unicode 16 made wide --
the trigrams U+2630-U+2637, the hexagrams U+4DC0-U+4DFF, and about 230 more
-- measured one column without the extension and two with it, and the same
table drew a different border depending on what happened to be installed.
"""

import re
import unicodedata
from pathlib import Path

import pytest

from flexablelib import Table, fast, text_width
from flexablelib import _width_data

ROOT = Path(__file__).resolve().parent.parent

# Characters whose width changed between the Unicode revisions CPython ships.
NEWLY_WIDE = ['\u2630', '\u2637', '\u268a', '\u31e4', '\u4dc0', '\u4dff']


@pytest.fixture
def old_unicodedata(monkeypatch):
    """Pretend the interpreter ships a Unicode where those were narrow."""
    real_width = unicodedata.east_asian_width
    narrow = set(NEWLY_WIDE)
    monkeypatch.setattr(
        unicodedata, 'east_asian_width',
        lambda char: 'N' if char in narrow else real_width(char))
    monkeypatch.setattr(text_width, '_width_cache', {})
    yield


@pytest.mark.parametrize('char', NEWLY_WIDE)
def test_width_does_not_depend_on_the_interpreter_unicode(old_unicodedata,
                                                          char):
    assert text_width.char_width(char) == 2
    assert text_width.visible_width(char + 'x') == 3


def test_python_tables_are_the_c_tables():
    header = (ROOT / 'flexablelib' / '_width_tables.h').read_text()

    def ranges(name):
        body = header.split('%s[] = {' % name)[1].split('};')[0]
        return [(int(a, 16), int(b, 16))
                for a, b in re.findall(r'\{0x([0-9A-F]+), 0x([0-9A-F]+)\}',
                                       body)]

    assert ranges('zero_width_ranges') == list(zip(
        _width_data.ZERO_WIDTH_STARTS, _width_data.ZERO_WIDTH_ENDS))
    assert ranges('wide_ranges') == list(zip(
        _width_data.WIDE_STARTS, _width_data.WIDE_ENDS))


def test_speedups_package_ships_the_same_header():
    core = (ROOT / 'flexablelib' / '_width_tables.h').read_text()
    extra = ROOT / 'packages' / 'speedups' / 'flexablelib_speedups' \
        / '_width_tables.h'
    if not extra.exists():
        pytest.skip('speedups sources not in this checkout')
    assert extra.read_text() == core


@pytest.mark.skipif(not fast.ACCELERATED, reason='C extension not built')
def test_every_codepoint_agrees_with_the_extension():
    from flexablelib import _speedups
    text_width._width_cache.clear()
    mismatched = [
        hex(codepoint) for codepoint in range(0x110000)
        if _speedups.visible_width(chr(codepoint))
        != text_width.visible_width(chr(codepoint))
    ]
    assert mismatched == []


def test_table_border_is_the_same_on_both_backends(old_unicodedata):
    table = Table(headers=['sign', 'name'],
                  rows=[['\u2630', 'heaven'], ['\u4dc0', 'creative']])
    lines = str(table).splitlines()
    widths = {text_width.visible_width(line) for line in lines}
    assert len(widths) == 1
    if fast.ACCELERATED:
        assert {fast.visible_width(line) for line in lines} == widths
