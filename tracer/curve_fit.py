"""Parabolic curve fitting and progressive-reveal helpers."""
import numpy as np
from tracer.config import Point


def fit_polynomial(points, degree: int):
    """Fit y = f(x) and return coeffs (highest power first).

    Degree is lowered if there are too few points to support it.
    """
    xs = np.array([p.x for p in points], dtype=float)
    ys = np.array([p.y for p in points], dtype=float)
    effective = min(degree, len(points) - 1)
    if effective < 1:
        raise ValueError("need at least 2 points to fit a curve")
    return np.polyfit(xs, ys, effective)


def interpolate_curve(coeffs, x_start, x_end, num: int):
    """Sample `num` points from x_start to x_end (order preserved)."""
    xs = np.linspace(x_start, x_end, num)
    ys = np.polyval(coeffs, xs)
    return [Point(float(x), float(y)) for x, y in zip(xs, ys)]


def progress_index(dense_points, current_x: float, direction_sign: float) -> int:
    """How many leading dense points to reveal given the ball's current x.

    direction_sign > 0 means travel is left->right (x increasing), else reverse.
    Always returns at least 2 so a line segment can be drawn.
    """
    if direction_sign >= 0:
        count = sum(1 for p in dense_points if p.x <= current_x)
    else:
        count = sum(1 for p in dense_points if p.x >= current_x)
    return max(2, count)
