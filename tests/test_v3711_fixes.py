"""Regressions fixed in 3.7.11: RST grid tables measured like docutils."""

import unicodedata

import pytest

from flexablelib import Table


def _docutils_columns(line):
    return sum(
        0 if unicodedata.combining(c)
        else 2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1
        for c in line
    )


CELLS = ['x\ty', 'a\u200bb', '\u00ad', '\U0001F468\u200d\U0001F469', 'e\u0301', '漢字']


@pytest.mark.parametrize('value', CELLS)
def test_rst_grid_lines_all_have_the_same_docutils_width(value):
    text = Table([[value, 'b']], headers=['h1', 'h2']).to_rst()
    widths = {_docutils_columns(line) for line in text.split('\n')}
    assert len(widths) == 1


def test_rst_expands_tabs():
    text = Table([['x\ty']], headers=['h']).to_rst()
    assert '\t' not in text
    assert 'x       y' in text


@pytest.mark.parametrize('value', CELLS)
def test_docutils_accepts_the_grid(value):
    core = pytest.importorskip('docutils.core')
    text = Table([[value, 'b']], headers=['h1', 'h2']).to_rst()
    core.publish_doctree(text, settings_overrides={
        'report_level': 5, 'halt_level': 3})
