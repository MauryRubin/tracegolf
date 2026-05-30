import pytest
from tracer.config import Point
from tracer.display import display_scale, to_original


def test_display_scale_is_ratio_of_widths():
    assert display_scale(960, 480) == 2.0
    assert display_scale(480, 480) == 1.0


def test_display_scale_rejects_nonpositive_target():
    with pytest.raises(ValueError):
        display_scale(960, 0)


def test_to_original_scales_click_back():
    p = to_original(Point(10.0, 20.0), 2.0)
    assert (p.x, p.y) == (20.0, 40.0)
