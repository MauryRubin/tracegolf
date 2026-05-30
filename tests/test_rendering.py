import numpy as np
from tests.conftest import gray_frame
from tracer.config import Point
from tracer.rendering import blend, draw_trail


def test_blend_is_weighted_average():
    base = np.zeros((4, 4, 3), dtype=np.uint8)
    overlay = np.full((4, 4, 3), 100, dtype=np.uint8)
    out = blend(base, overlay, alpha=0.5)
    assert int(out.mean()) == 50


def test_draw_trail_does_not_mutate_input():
    frame = gray_frame()
    original = frame.copy()
    pts = [Point(10, 10), Point(50, 30), Point(90, 70)]
    _ = draw_trail(frame, pts, up_to=3, color=(0, 255, 255), thickness=4, alpha=0.7)
    assert np.array_equal(frame, original)


def test_draw_trail_changes_pixels_along_path():
    frame = gray_frame()
    pts = [Point(10, 10), Point(50, 30), Point(90, 70)]
    out = draw_trail(frame, pts, up_to=3, color=(0, 255, 255), thickness=4, alpha=0.7)
    assert not np.array_equal(out, frame)


def test_draw_trail_noop_when_fewer_than_two_points():
    frame = gray_frame()
    out = draw_trail(frame, [Point(10, 10)], up_to=1, color=(0, 255, 255), thickness=4, alpha=0.7)
    assert np.array_equal(out, frame)
