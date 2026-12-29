# -*- coding: utf-8 -*-
"""3.7.30: LogView tabs."""
import pytest

pytest.importorskip('flexablelib_tui')

from flexablelib_tui import LogView


@pytest.mark.parametrize('wrap', [False, True])
@pytest.mark.parametrize('line,want', [
    ('a\tb', 'a       b'),
    ('日\tERROR', '日      ERROR'),
    ('\x1b[35ma\tb\x1b[0m', '\x1b[35ma       b\x1b[0m'),
])
def test_logview_expands_tabs(line, want, wrap):
    log = LogView([line], wrap=wrap, use_colors=True)
    assert log.render(20) == LogView([want], wrap=wrap,
                                     use_colors=True).render(20)
    assert '\t' not in log.render(6)
    assert log.natural_width() == LogView([want]).natural_width()
