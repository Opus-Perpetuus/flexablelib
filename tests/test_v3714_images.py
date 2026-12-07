"""3.7.14: an Image keeps to the height and width it gets -- the caption
and the focus line take rows of their own, and the caption under a link or
warning is cut to the width like the one under a picture."""

import pytest

g = pytest.importorskip('flexablelib_tui.graphics')
fc = pytest.importorskip('flexablelib_components')

from flexablelib import _images as I
from flexablelib.text_width import strip_ansi, visible_width
from flexablelib_tui import accessibility as a11y


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for name in ('FLEXABLELIB_IMAGE', 'NO_COLOR', 'TMUX', 'FORCE_COLOR'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('FLEXABLELIB_NO_BROWSER', '1')
    g.reset_cache()
    monkeypatch.setattr(g, 'detect', lambda *a, **k: g.GraphicsInfo(
        color='truecolor', unicode=True, cell=(10, 20), cell_known=True,
        kitty=True, order=['kitty', 'iterm', 'sixel']))
    with a11y.configure(screen_reader=False, ascii=False,
                        reduced_motion=False):
        yield
    g.reset_cache()


def blank(w, h):
    return I.Bitmap(w, h, bytes([90, 120, 200, 255]) * (w * h))


@pytest.mark.parametrize('method', ['half', 'quadrant', 'braille', 'kitty'])
@pytest.mark.parametrize('fit', ['contain', 'cover', 'fill', 'none'])
@pytest.mark.parametrize('caption', [False, True])
@pytest.mark.parametrize('height', [3, 8])
def test_focus_line_and_caption_fit_the_height(method, fit, caption, height):
    img = fc.Image(blank(400, 400), alt='Gato', method=method, fit=fit,
                   caption=caption, focusable=True)
    img.focused = True
    lines = img.draw(16, height)
    assert len(lines) <= height
    assert 'Enter' in strip_ansi(lines[-1])
    if caption:
        assert 'Gato' in strip_ansi(lines[-2])


def test_unfocused_picture_still_uses_every_row():
    img = fc.Image(blank(400, 400), alt='Gato', method='half', fit='fill',
                   focusable=True)
    assert len(img.draw(16, 8)) == 8
    img.focused = True
    assert len(img.draw(16, 8)) == 8


@pytest.mark.parametrize('method', ['link', None])
def test_caption_under_a_fallback_is_cut_to_the_width(method):
    # width 1 leaves no room for a picture: the warning shows instead.
    img = fc.Image(blank(40, 40), alt='un gato con un nombre largo 猫猫',
                   method=method, caption=True)
    for width in (1, 5, 12):
        lines = img.draw(width, None)
        assert all(visible_width(l) <= width for l in lines), (width, lines)
