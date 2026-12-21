"""3.7.28: emoji sequences that draw one glyph, and U+FE0F after non-emoji.

A skin-tone modifier (U+1F3FB-U+1F3FF) after an emoji modifier base was
measured as two more columns ('thumbs up medium' was 4, not 2) and wrapping,
truncation and slicing could separate it from its base. Regional indicator
pairs (flags) and keycap sequences were measured right but could be split
the same way.

U+FE0F widened any one-column character before it, spaces included, so the
padding space a cell puts before a leading stray selector became two
columns and the row grew by one. When slice_columns replaced a cut wide
character by spaces, a selector stranded behind an escape then widened one
of those spaces and the slice came out wider than asked.
"""

import random

import pytest

from flexablelib import Table, _frames
from flexablelib import fast
from flexablelib import text_width as tw

try:
    from flexablelib import _speedups as _c_core
except ImportError:  # pragma: no cover - the core extension is optional
    _c_core = None

try:
    from flexablelib_speedups import _frames as _c_frames
except ImportError:  # pragma: no cover - the C frames are optional
    _c_frames = None

THUMB = '\U0001f44d\U0001f3fd'          # thumbs up, medium skin tone
FLAG = '\U0001f1f2\U0001f1fd'           # Mexico flag
KEYCAP = '1\ufe0f\u20e3'                # keycap 1
HEART = '\u2764\ufe0f'                  # red heart


def widths(text):
    result = [tw.visible_width(text), fast.visible_width(text)]
    if _c_core is not None:
        result.append(_c_core.visible_width(text))
    return result


@pytest.mark.parametrize('text, width', [
    (THUMB, 2),
    ('\U0001f44d\U0001f3fb', 2),
    ('\U0001f44d\U0001f3ff', 2),
    ('\u261d\U0001f3fb', 2),            # the bare index is one column
    ('\u261d\ufe0f\U0001f3fb', 2),
    ('\U0001f469\U0001f3fd', 2),
    ('\U0001f3fd', 2),                  # a modifier on its own is a swatch
    ('a\U0001f3fd', 3),                 # not after a modifier base
    ('\U0001f600\U0001f3fd', 4),        # a grinning face takes no skin tone
    (FLAG, 2),
    ('\U0001f1f2', 1),
    (FLAG + '\U0001f1fa\U0001f1f8', 4),
    (FLAG + '\U0001f1fa', 3),
    (KEYCAP, 2),
    ('#\ufe0f\u20e3', 2),
    ('1\u20e3', 1),
    (HEART, 2),
    ('\u26a0\ufe0f', 2),
    ('\u2600\ufe0f', 2),
    ('\u2708\ufe0f', 2),
    (' \ufe0f', 1),                     # a space is not an emoji
    ('a\ufe0f', 1),
    ('\ufe0fx', 1),
    ('\u6f22\ufe0f', 2),
])
def test_sequence_widths(text, width):
    assert widths(text) == [width] * len(widths(text))


@pytest.mark.parametrize('text, width', [
    ('\U0001f44d\x1b[0m\U0001f3fd', 2),
    ('\u261d\x1b[31m\U0001f3fb', 2),
    ('\u261d\ufe0f\x1b[31m\U0001f3fb', 2),
    ('\U0001f1f2\x1b[0m\U0001f1fd', 2),
    ('1\ufe0f\x1b[0m\u20e3', 2),
    ('\u26a0\x1b[0m\ufe0f', 2),
    (' \x1b[0m\ufe0f', 1),
    ('a\x1b[0m\ufe0f', 1),
])
def test_sequences_split_by_escapes_measure_the_same(text, width):
    assert widths(text) == [width] * len(widths(text))
    assert sum(w for _, _, w in tw.measured_tokens(text)) == width


@pytest.mark.parametrize('sequence', [THUMB, FLAG, KEYCAP, HEART])
def test_wrap_keeps_sequences_whole(sequence):
    lines = tw.wrap_to_width('ab' + sequence + 'cd', 3)
    assert any(sequence in tw.strip_ansi(line) for line in lines)
    for line in lines:
        assert tw.visible_width(line) <= 3


@pytest.mark.parametrize('sequence', [THUMB, FLAG, KEYCAP, HEART])
def test_truncate_keeps_sequences_whole(sequence):
    text = 'ab' + sequence + 'cd'
    assert tw.truncate_to_width(text, 3, '') == 'ab'
    assert tw.truncate_to_width(text, 4, '') == 'ab' + sequence
    assert tw.truncate_to_width(text, 5, '') == 'ab' + sequence + 'c'


@pytest.mark.parametrize('sequence', [THUMB, FLAG, KEYCAP, HEART])
def test_splice_replaces_whole_sequence(sequence):
    text = 'ab' + sequence + 'cd'
    # The sequence occupies columns 2 and 3.
    assert tw.splice_by_width(text, 2, 3, 'X') == 'abXcd'
    # Column 4 is the 'c' after the sequence.
    assert tw.splice_by_width(text, 4, 5, 'X') == 'ab' + sequence + 'Xd'
    assert tw.splice_by_width(text, 2, 4, 'X') == 'abXcd'


@pytest.mark.parametrize('sequence', [THUMB, FLAG, KEYCAP, HEART])
def test_slice_columns_never_splits_a_sequence(sequence):
    text = 'ab' + sequence + 'cd'
    assert _frames._py_slice_columns(text, 2, 2) == sequence
    assert _frames._py_slice_columns(text, 2, 1) == ' '
    assert _frames._py_slice_columns(text, 3, 2) == ' c'
    assert _frames._py_slice_columns(text, 0, 3) == 'ab '


def test_table_with_skin_tones_and_flags_is_aligned():
    table = Table([[THUMB, FLAG], [KEYCAP, HEART], ['ab', 'cd']],
                  headers=['x', 'y'])
    lines = str(table).splitlines()
    assert len({tw.visible_width(line) for line in lines}) == 1


def test_leading_stray_selector_does_not_widen_padding():
    padded = tw.pad_to_width('\ufe0fx', 6, 'r')
    assert tw.visible_width(padded) == 6
    assert fast.visible_width(padded) == 6
    lines = str(Table([['\ufe0fx', 'b'], ['yy', 'c']])).splitlines()
    assert len({tw.visible_width(line) for line in lines}) == 1


@pytest.mark.parametrize('text', [
    '\u6f22\x1b[0m\ufe0f',
    '\U0001f44d\x1b[31m\ufe0f',
    THUMB + '\x1b[31m\ufe0f',
])
def test_slice_columns_padding_is_not_widened_by_stranded_selector(text):
    for start in range(0, 4):
        for width in range(1, 5):
            piece = _frames._py_slice_columns(text, start, width)
            assert tw.visible_width(piece) == width, (start, width, piece)


ALPHABET = ['\u26a0', 'a', '\u6f22', '\ufe0f', '\x1b[31m', '\x1b[0m',
            '\u0301', '\U0001f44d', '\U0001f3fd', '\U0001f3fb', '\u261d',
            '\u261d\ufe0f', '\U0001f1f2', '\U0001f1f8', '\U0001f1f9', '1',
            '#', '\u20e3', ' ', '\u2764', '\u200d', 'b', '\ufe0e']


def _random_texts(seed, count=4000):
    rng = random.Random(seed)
    for _ in range(count):
        yield rng, ''.join(rng.choice(ALPHABET)
                           for _ in range(rng.randint(0, 9)))


def test_token_widths_add_up_to_visible_width():
    for _, text in _random_texts(3728):
        assert sum(w for _, _, w in tw.measured_tokens(text)) == \
            tw.visible_width(text), ascii(text)


@pytest.mark.skipif(_c_core is None, reason='core C extension not built')
def test_core_c_width_matches_python():
    for _, text in _random_texts(28):
        assert _c_core.visible_width(text) == tw.visible_width(text), \
            ascii(text)


@pytest.mark.skipif(_c_frames is None, reason='flexablelib-speedups not built')
def test_c_frames_match_python_on_emoji_sequences():
    for rng, text in _random_texts(2800):
        width = rng.randint(0, tw.visible_width(text) + 2)
        start = rng.randint(0, width + 1)
        for suffix in ('..', ''):
            assert _c_frames.truncate(text, width, suffix) == \
                tw.truncate_to_width(text, width, suffix), ascii(text)
        assert _c_frames.slice_columns(text, start, width) == \
            _frames._py_slice_columns(text, start, width), ascii(text)
        assert _c_frames.fit_line(text, width) == \
            _frames._py_fit_line(text, width), ascii(text)


def test_flag_halves_split_by_escapes_are_cut_consistently():
    # The second indicator after the escape pairs with the one before it;
    # the rest of its run is paired afresh.
    split = '\U0001f1f2\x1b[0m\U0001f1f9\U0001f1f2'
    assert [(c, w) for k, c, w in tw.measured_tokens(split)] == [
        ('\U0001f1f2', 1), ('\x1b[0m', 0), ('\U0001f1f9', 1),
        ('\U0001f1f2', 1)]
    split = '\U0001f1f2\x1b[0m\U0001f1f9\ufe0f'
    assert [(c, w) for k, c, w in tw.measured_tokens(split)] == [
        ('\U0001f1f2', 1), ('\x1b[0m', 0), ('\U0001f1f9\ufe0f', 1)]
    assert tw.visible_width(split) == 2
    # A keycap followed by selectors, then a selector across an escape.
    text = '1\u20e3\ufe0f\x1b[0m\ufe0f\u20e3b'
    assert tw.visible_width(text) == 2
    assert sum(w for _, _, w in tw.measured_tokens(text)) == 2
