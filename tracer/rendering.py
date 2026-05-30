"""Draw the semi-transparent cumulative tracer line onto frames."""
import cv2
import numpy as np


def blend(base: np.ndarray, overlay: np.ndarray, alpha: float) -> np.ndarray:
    """Weighted average; alpha is the overlay's weight. Returns a new array."""
    return cv2.addWeighted(overlay, alpha, base, 1.0 - alpha, 0.0)


def draw_trail(frame, points, up_to: int, color, thickness: int, alpha: float):
    """Return a NEW frame with a polyline through points[:up_to] alpha-blended on."""
    visible = points[:up_to]
    if len(visible) < 2:
        return frame.copy()
    overlay = frame.copy()
    pts = np.array([[int(p.x), int(p.y)] for p in visible], dtype=np.int32)
    cv2.polylines(overlay, [pts], isClosed=False, color=color,
                  thickness=thickness, lineType=cv2.LINE_AA)
    return blend(frame, overlay, alpha)
