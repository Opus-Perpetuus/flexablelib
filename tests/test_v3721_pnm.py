"""3.7.21: 16-bit PGM/PPM with a maxval below 65535 keep their levels."""

import struct

import pytest

from flexablelib import _images as I


def pgm(maxval, values):
    head = 'P5\n{0} 1\n{1}\n'.format(len(values), maxval).encode()
    return head + b''.join(struct.pack('>H', v) for v in values)


@pytest.mark.parametrize('maxval', [256, 300, 1023, 4095, 65535])
def test_wide_pgm_scales_by_the_whole_maxval(maxval):
    values = [0, 255, maxval // 2, maxval - 1, maxval]
    bm = I.decode_pnm(pgm(maxval, values))
    got = [bm.pixel(x, 0) for x in range(len(values))]
    want = [round(v * 255 / maxval) for v in values]
    assert [p[0] for p in got] == want
    assert all(p[0] == p[1] == p[2] and p[3] == 255 for p in got)


def test_wide_ppm_channels():
    data = b'P6\n1 1\n1023\n' + struct.pack('>HHH', 1023, 512, 0)
    assert I.decode_pnm(data).pixel(0, 0) == (255, 128, 0, 255)


def test_wide_pnm_truncated():
    with pytest.raises(I.ImageError):
        I.decode_pnm(b'P5\n2 1\n1023\n\x03')
