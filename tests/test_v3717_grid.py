"""3.7.17: a track bound with min 0 behaves like min 1."""
from flexablelib.layout import Grid, _Track, solve_tracks, strip_ansi


def test_zero_minimum_fraction_track_still_fits():
    tracks = [_Track('auto'), _Track(('1fr', 0, 35))]
    assert solve_tracks(tracks, 47, [50, 37]) == [46, 1]


def test_zero_minimum_auto_track_never_gets_zero_columns():
    tracks = [_Track(('auto', 0, None)), _Track('1fr'), _Track(22),
              _Track(0.5), _Track(2)]
    natural = [10, 44, 20, 26, 15]
    assert solve_tracks(tracks, 26, natural) is None
    assert solve_tracks(tracks, 27, natural) == [1, 1, 22, 1, 2]


def test_grid_with_zero_minimum_keeps_its_columns():
    def lines(low):
        grid = Grid(['x' * 60, 'y' * 37], gap=2,
                    column_widths=['auto', ('1fr', low, 35)])
        return strip_ansi(grid.render(width=49)).split('\n')
    assert lines(0) == lines(1)
    assert lines(0)[0].endswith('  y')
