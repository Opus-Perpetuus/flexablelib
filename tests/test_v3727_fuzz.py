"""3.7.27: bugs found by property-based fuzzing (hypothesis).

``overlay`` did not clip ``top`` horizontally when ``x < 0`` or
``x + visible_width(line) > width``: negative ``x`` drew off-screen columns
at column 0 and stretched ``right_w`` past ``width``, while positive overflow
appended ``top`` past the right edge of the frame.

``BarChart.render`` forced ``bar_w = max(1, width - label_w - 1)`` even when
``width <= label_w + 1``, prepending the label and separator space so very
narrow renders (width 1 or 2) overflowed the requested width.
"""

import pytest

from flexablelib.text_width import visible_width
from flexablelib.widgets import BarChart as CoreBarChart

try:
    import flexablelib_tui as tui
except ImportError:
    tui = None

try:
    from hypothesis import given, settings, strategies as st, HealthCheck
except ImportError:
    given = None


# ---- BarChart narrow width regressions ----

@pytest.mark.parametrize('items', [
    [('', 0.0)],
    [('a', 10.0)],
    [('alpha', 5.0), ('beta', 10.0)],
    [('中', 3.0)],
])
@pytest.mark.parametrize('width', [1, 2, 3, 4, 6])
def test_barchart_never_exceeds_width(items, width):
    out = CoreBarChart(items, use_colors=False).render(width)
    for line in out.split('\n'):
        assert visible_width(line) <= width


def test_barchart_width_1_and_2_drop_label():
    out1 = CoreBarChart([('alpha', 10)], use_colors=False).render(1)
    assert out1 == '█'
    assert visible_width(out1) == 1

    out2 = CoreBarChart([('alpha', 10)], use_colors=False).render(2)
    assert out2 == '██'
    assert visible_width(out2) == 2

    out_empty_label = CoreBarChart([('', 0.0)], use_colors=False).render(1)
    assert out_empty_label == ' '
    assert visible_width(out_empty_label) == 1


# ---- overlay horizontal clipping regressions ----

@pytest.mark.skipif(tui is None, reason='flexablelib_tui not installed')
class TestOverlayClipping:
    def test_negative_x_clips_left_and_preserves_width(self):
        out = tui.overlay(['abcdef'], ['WXYZ'], -2, 0, 6)
        assert out == ['YZcdef']
        assert visible_width(out[0]) == 6

    def test_negative_x_empty_top_does_not_expand(self):
        out = tui.overlay([' '], [''], -1, 0, 1)
        assert out == [' ']
        assert visible_width(out[0]) == 1

    def test_right_overflow_clips_to_width(self):
        out = tui.overlay(['abcdef'], ['WXYZ'], 4, 0, 6)
        assert out == ['abcdWX']
        assert visible_width(out[0]) == 6

    def test_both_sides_overflow(self):
        out = tui.overlay(['abcd'], ['12345678'], -2, 0, 4)
        assert out == ['3456']
        assert visible_width(out[0]) == 4

    def test_completely_offscreen_leaves_base_unchanged(self):
        base = ['abcdef']
        assert tui.overlay(base, ['XY'], -5, 0, 6) == base
        assert tui.overlay(base, ['XY'], 6, 0, 6) == base
        assert tui.overlay(base, ['XY'], 10, 0, 6) == base
        assert tui.overlay(base, ['XY'], 0, 0, 0) == base

    def test_wide_chars_clipped_cleanly(self):
        out = tui.overlay(['abcdef'], ['漢字'], -1, 0, 6)
        assert visible_width(out[0]) == 6
        out_r = tui.overlay(['abcdef'], ['漢字'], 5, 0, 6)
        assert visible_width(out_r[0]) == 6


# ---- Hypothesis property-based tests (run when hypothesis is installed) ----

if given is not None:
    _no_nl = st.text(
        alphabet=st.characters(
            blacklist_categories=('Cs', 'Cc'),
        ),
        min_size=0,
        max_size=12,
    )

    @settings(max_examples=60, deadline=None,
              suppress_health_check=[HealthCheck.too_slow])
    @given(
        items=st.lists(
            st.tuples(
                _no_nl,
                st.floats(min_value=0.0, max_value=1e6,
                          allow_nan=False, allow_infinity=False),
            ),
            min_size=1,
            max_size=5,
        ),
        width=st.integers(min_value=1, max_value=40),
    )
    def test_prop_barchart_respects_width(items, width):
        out = CoreBarChart(items, use_colors=False).render(width)
        for line in out.split('\n'):
            assert visible_width(line) <= width

    if tui is not None:
        @settings(max_examples=80, deadline=None,
                  suppress_health_check=[HealthCheck.too_slow])
        @given(
            base_lines=st.lists(_no_nl, min_size=1, max_size=4),
            top_lines=st.lists(_no_nl, min_size=1, max_size=3),
            x=st.integers(min_value=-6, max_value=20),
            y=st.integers(min_value=-3, max_value=6),
            width=st.integers(min_value=1, max_value=24),
        )
        def test_prop_overlay_respects_width(base_lines, top_lines, x, y, width):
            from flexablelib.text_width import pad_to_width, truncate_to_width
            base = [pad_to_width(truncate_to_width(l, width), width)
                    for l in base_lines]
            out = tui.overlay(base, top_lines, x, y, width)
            assert len(out) == len(base)
            for line in out:
                assert visible_width(line) == width
