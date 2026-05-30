"""Pure geometry helpers: ROI boxes, cropping, and the predictive cone."""
import math
import numpy as np
from tracer.config import Point, BBox


def make_bbox(point: Point, half: int, frame_w: int, frame_h: int) -> BBox:
    """A square box of side 2*half centered on point, clamped to the frame."""
    x0 = max(0, int(point.x) - half)
    y0 = max(0, int(point.y) - half)
    x1 = min(frame_w, int(point.x) + half)
    y1 = min(frame_h, int(point.y) + half)
    return BBox(x0, y0, x1 - x0, y1 - y0)


def bbox_center(b: BBox) -> Point:
    return Point(b.x + b.w / 2.0, b.y + b.h / 2.0)


def crop(frame: np.ndarray, b: BBox) -> np.ndarray:
    """Return a copy of the sub-region (never a view, to preserve immutability)."""
    return frame[b.y:b.y + b.h, b.x:b.x + b.w].copy()


def point_in_cone(
    p: Point, apex: Point, direction: Point, length: float, half_angle_deg: float
) -> bool:
    """True if p lies inside the cone from apex along direction.

    If direction is the zero vector, falls back to a radius check of `length`.
    """
    vx, vy = p.x - apex.x, p.y - apex.y
    dist = math.hypot(vx, vy)
    if dist == 0:
        return True
    if dist > length:
        return False
    dmag = math.hypot(direction.x, direction.y)
    if dmag == 0:
        return True  # radius mode
    cos_ang = (vx * direction.x + vy * direction.y) / (dist * dmag)
    cos_ang = max(-1.0, min(1.0, cos_ang))
    return math.degrees(math.acos(cos_ang)) <= half_angle_deg
