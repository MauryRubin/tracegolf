import dataclasses
import pytest
from tracer.config import Point, BBox, TracerConfig


def test_point_is_frozen():
    p = Point(1.0, 2.0)
    assert (p.x, p.y) == (1.0, 2.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.x = 5.0


def test_bbox_holds_top_left_and_size():
    b = BBox(10, 20, 30, 40)
    assert (b.x, b.y, b.w, b.h) == (10, 20, 30, 40)


def test_tracer_config_defaults_and_frozen():
    c = TracerConfig()
    assert c.poly_degree == 2
    assert c.line_color == (0, 255, 255)
    assert 0.0 < c.line_alpha <= 1.0
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.poly_degree = 3
