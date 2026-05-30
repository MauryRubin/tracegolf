import numpy as np
from tracer.config import Point
from tracer.curve_fit import fit_polynomial, interpolate_curve, progress_index


def _parabola_points():
    # y = 0.5x^2 - 2x + 1 sampled at a few x
    xs = [0, 1, 2, 3, 4, 5]
    return [Point(x, 0.5 * x * x - 2 * x + 1) for x in xs]


def test_fit_polynomial_recovers_coeffs():
    coeffs = fit_polynomial(_parabola_points(), degree=2)
    assert np.allclose(coeffs, [0.5, -2.0, 1.0], atol=1e-6)


def test_fit_polynomial_lowers_degree_when_too_few_points():
    coeffs = fit_polynomial([Point(0, 0), Point(1, 2)], degree=2)
    # only 2 points -> degree drops to 1 (line y = 2x)
    assert len(coeffs) == 2
    assert np.allclose(coeffs, [2.0, 0.0], atol=1e-6)


def test_interpolate_curve_endpoints_and_count():
    coeffs = fit_polynomial(_parabola_points(), degree=2)
    pts = interpolate_curve(coeffs, 0, 5, num=11)
    assert len(pts) == 11
    assert pts[0].x == 0 and pts[-1].x == 5
    assert abs(pts[0].y - 1.0) < 1e-6


def test_progress_index_forward_and_reverse():
    pts = [Point(float(i), 0.0) for i in range(10)]  # x = 0..9
    assert progress_index(pts, current_x=4.0, direction_sign=1.0) == 5
    # reverse travel: x decreasing
    rpts = [Point(float(9 - i), 0.0) for i in range(10)]  # x = 9..0
    assert progress_index(rpts, current_x=4.0, direction_sign=-1.0) == 6
