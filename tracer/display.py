"""Pure helpers for click selection on a resized display image."""
from tracer.config import Point


def display_scale(orig_w: int, shown_w: int) -> float:
    """Factor to multiply displayed-image coords by to recover original coords."""
    if shown_w <= 0:
        raise ValueError("shown_w must be positive")
    return orig_w / float(shown_w)


def to_original(point: Point, scale: float) -> Point:
    """Map a click in the shown (resized) image back to original-frame coords."""
    return Point(point.x * scale, point.y * scale)
