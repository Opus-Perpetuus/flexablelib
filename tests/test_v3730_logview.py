# -*- coding: utf-8 -*-
"""3.7.30: LogView line breaks."""
import os
import random
import re
import select

import pytest

pytest.importorskip('flexablelib_tui')

from flexablelib_tui import Live, LogView, Screen

BREAKS = ['\n', '\r', '\r\n', '\v', '\f', '\x1c', '\x1d', '\x1e', '\x85',
          '\u2028', '\u2029']


@pytest.mark.parametrize('brk', BREAKS)
@pytest.mark.parametrize('wrap', [False, True])
def test_logview_splits_every_line_break(brk, wrap):
    log = LogView(['INFO uno' + brk + 'ERROR dos' + brk], wrap=wrap,
                  use_colors=False)
    want = LogView(['INFO uno\nERROR dos\n'], wrap=wrap, use_colors=False)
    assert log.lines == want.lines == ['INFO uno', 'ERROR dos', '']
    assert log.render(20, 4) == want.render(20, 4)


def test_logview_random_line_breaks():
    rnd = random.Random(3730)
    for _ in range(200):
        parts = [''.join(rnd.choice('abc 日😀')
                         for _ in range(rnd.randrange(9)))
                 for _ in range(rnd.randint(1, 6))]
        brk = rnd.choice(BREAKS)
        log = LogView(max_lines=4, use_colors=False).append(brk.join(parts))
        assert log.lines == parts[-4:]


@pytest.mark.skipif(os.name != 'posix', reason='POSIX PTY only')
def test_logview_crlf_in_real_pty():
    import pty
    master, slave = pty.openpty()
    out = os.fdopen(slave, 'w', encoding='utf-8')
    try:
        log = LogView(['INFO uno\r\nERROR dos\r\nfin'], use_colors=False)
        with Live(Screen(body=log, margin=1), stream=out, width=20, height=5,
                  transient=True) as live:
            live.update()
        chunks = []
        while select.select([master], [], [], 0.1)[0]:
            chunks.append(os.read(master, 65536))
        data = b''.join(chunks).decode('utf-8')
        assert '\r\n' in data
        assert re.search('\r(?!\n)', data) is None
        assert 'ERROR dos' in data
    finally:
        out.close()
        os.close(master)
