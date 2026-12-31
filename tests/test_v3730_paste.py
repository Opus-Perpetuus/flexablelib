# -*- coding: utf-8 -*-
"""3.7.30: pasted text separated by lone carriage returns."""
import io
import os

import pytest

pytest.importorskip('flexablelib_tui')
pytest.importorskip('flexablelib_components')

from flexablelib_components import PasswordInput, TextArea, TextInput
from flexablelib_tui import App, Terminal
from flexablelib_tui.keys import parse_keys


@pytest.mark.parametrize('brk', ['\n', '\r\n', '\r'])
@pytest.mark.parametrize('cls', [TextInput, PasswordInput])
def test_single_line_paste_turns_every_break_into_space(cls, brk):
    field = cls(value='<>')
    field.cursor_pos = 1
    assert field.on_key(parse_keys('\x1b[200~uno' + brk + '日本\x1b[201~')[0])
    assert field.text == '<uno 日本>'


@pytest.mark.parametrize('brk', ['\n', '\r\n', '\r'])
@pytest.mark.parametrize('value', ['', 'abcdef'])
def test_textarea_paste_keeps_lines_for_every_break(brk, value):
    field = TextArea(value=value)
    field.row, field.col = 0, min(2, len(value))
    pasted = 'uno' + brk + brk + '日本' + brk
    assert field.on_key(parse_keys('\x1b[200~' + pasted + '\x1b[201~')[0])
    assert field.text == value[:2] + 'uno\n\n日本\n' + value[2:]
    assert (field.row, field.col) == (3, 0)


@pytest.mark.skipif(os.name != 'posix', reason='POSIX PTY only')
@pytest.mark.parametrize('cls,want', [(TextInput, 'uno dos tres'),
                                     (TextArea, 'uno\ndos\ntres')])
def test_cr_paste_through_real_pty(cls, want):
    import pty
    master, slave = pty.openpty()
    stream = os.fdopen(slave, 'rb', buffering=0)
    try:
        field = cls()
        app = App(body=field, use_colors=False, screen_reader=False)
        app.render(40, 8)
        with Terminal(stdin=stream, stdout=io.StringIO(),
                      keyboard='legacy') as term:
            os.write(master, b'\x1b[200~uno\rdos\rtres\x1b[201~')
            for key in term.read_keys(timeout=1.0):
                app.dispatch(key)
        assert field.text == want
    finally:
        stream.close()
        os.close(master)
