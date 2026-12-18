"""Regression tests for 3.7.26 TUI/PTY input fixes."""
import os
import sys
import threading
import time

import pytest

tui = pytest.importorskip('flexablelib_tui')
from flexablelib_tui import Terminal
from flexablelib_tui.keys import KeyParser, parse_keys


class TestKeyParserUtf8:

    def test_invalid_byte_does_not_stall_following_keys(self):
        p = KeyParser()
        assert [str(k) for k in p.feed(b'\xff')] == ['\ufffd']
        assert not p.pending
        assert [str(k) for k in p.feed(b'a')] == ['a']

    def test_invalid_byte_and_ascii_in_same_chunk(self):
        p = KeyParser()
        assert [str(k) for k in p.feed(b'\xffa')] == ['\ufffd', 'a']
        assert not p.pending

    def test_broken_multibyte_followed_by_ascii_recovers_immediately(self):
        p = KeyParser()
        assert p.feed(b'\xf0\x9f') == []
        assert p.pending
        assert [str(k) for k in p.feed(b'a')] == ['\ufffd', 'a']
        assert not p.pending

    def test_flush_drains_trailing_incomplete_utf8(self):
        p = KeyParser()
        assert p.feed(b'\xf0\x9f') == []
        assert p.pending
        assert [str(k) for k in p.flush()] == ['\ufffd']
        assert not p.pending

    def test_str_feed_flushes_pending_incomplete_utf8(self):
        p = KeyParser()
        assert p.feed(b'\xf0\x9f') == []
        assert [str(k) for k in p.feed('x')] == ['\ufffd', 'x']
        assert not p.pending

    def test_valid_split_utf8_still_assembles(self):
        p = KeyParser()
        raw = '😀'.encode('utf-8')
        assert p.feed(raw[:2]) == []
        assert p.pending
        assert [str(k) for k in p.feed(raw[2:])] == ['😀']
        assert not p.pending

    def test_incomplete_utf8_inside_unterminated_paste_flushes(self):
        p = KeyParser()
        assert p.feed(b'\x1b[200~hola\xf0\x9f') == []
        keys = p.flush()
        assert [str(k) for k in keys] == ['paste']
        assert keys[0].char == 'hola\ufffd'
        assert not p.pending


class TestMouseBounds:

    @pytest.mark.parametrize('seq', [
        '\x1b[<0;0;0M',
        '\x1b[<0;1;0M',
        '\x1b[<0;0;1M',
        '\x1b[32;0;0M',
        '\x1b[0;1;1M',
    ])
    def test_malformed_mouse_coords_ignored(self, seq):
        assert parse_keys(seq) == []


class TestTerminalReadKeysNoStall:

    def test_split_escape_returns_without_waiting_full_timeout(self):
        chunks = [b'\x1b', b'[A']
        calls = []

        term = Terminal(keyboard='legacy')

        def fake_read(timeout):
            calls.append(timeout)
            return chunks.pop(0) if chunks else b''

        term._read_raw = fake_read
        keys = term.read_keys(timeout=5.0)
        assert [str(k) for k in keys] == ['up']
        # First call uses timeout=5.0, second uses ESCAPE_DELAY; no second 5.0s wait.
        assert len(calls) == 2
        assert calls[0] == 5.0
        assert calls[1] < 0.2

    def test_multi_chunk_paste_completes_without_extra_timeout(self):
        chunks = [b'\x1b[200~hola ', b'mundo', b'\x1b[201~']
        calls = []

        term = Terminal(keyboard='legacy')

        def fake_read(timeout):
            calls.append(timeout)
            return chunks.pop(0) if chunks else b''

        term._read_raw = fake_read
        keys = term.read_keys(timeout=5.0)
        assert [str(k) for k in keys] == ['paste']
        assert keys[0].char == 'hola mundo'
        assert len(calls) == 3
        assert calls[0] == 5.0
        assert all(t < 0.2 for t in calls[1:])

    @pytest.mark.skipif(sys.platform == 'win32', reason='POSIX PTY only')
    def test_real_pty_split_escape_does_not_stall(self):
        import pty
        master, slave = pty.openpty()

        def sender():
            time.sleep(0.03)
            os.write(master, b'\x1b')
            time.sleep(0.005)
            os.write(master, b'[A')

        t = threading.Thread(target=sender)
        t.start()
        sin = os.fdopen(slave, 'rb', buffering=0)
        sout = os.fdopen(os.dup(slave), 'w')
        try:
            with Terminal(stdin=sin, stdout=sout, keyboard='legacy') as term:
                t0 = time.monotonic()
                keys = term.read_keys(timeout=1.5)
                elapsed = time.monotonic() - t0
        finally:
            sin.close()
            sout.close()
            t.join()
            os.close(master)
        assert [str(k) for k in keys] == ['up']
        assert elapsed < 0.6
