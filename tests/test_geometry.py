import numpy as np
from tracer.config import Point, BBox
from tracer.geometry import make_bbox, bbox_center, crop, point_in_cone


def test_make_bbox_centers_and_clamps_to_frame():
    b = make_bbox(Point(100, 100), half=20, frame_w=320, frame_h=240)
    assert (b.x, b.y, b.w, b.h) == (80, 80, 40, 40)


def test_make_bbox_clamps_at_top_left_corner():
    b = make_bbox(Point(5, 5), half=20, frame_w=320, frame_h=240)
    assert b.x == 0 and b.y == 0
    assert b.w <= 25 and b.h <= 25


def test_bbox_center_returns_midpoint():
    c = bbox_center(BBox(80, 80, 40, 40))
    assert (c.x, c.y) == (100.0, 100.0)


def test_crop_returns_subregion():
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    frame[80:120, 80:120] = 255
    sub = crop(frame, BBox(80, 80, 40, 40))
    assert sub.shape == (40, 40, 3)
    assert int(sub.mean()) == 255


def test_point_in_cone_forward_accept_and_reject():
    apex = Point(0, 0)
    direction = Point(1, 0)  # pointing +x
    assert point_in_cone(Point(100, 5), apex, direction, length=450, half_angle_deg=40)
    # behind the apex -> rejected
    assert not point_in_cone(Point(-100, 0), apex, direction, length=450, half_angle_deg=40)
    # beyond length -> rejected
    assert not point_in_cone(Point(900, 0), apex, direction, length=450, half_angle_deg=40)


def test_point_in_cone_zero_direction_is_radius_mode():
    apex = Point(0, 0)
    zero = Point(0, 0)
    assert point_in_cone(Point(0, 100), apex, zero, length=450, half_angle_deg=40)
    assert not point_in_cone(Point(0, 900), apex, zero, length=450, half_angle_deg=40)
