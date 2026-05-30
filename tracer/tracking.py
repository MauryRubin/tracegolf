"""Frame-to-frame ball tracking constrained by the predictive cone."""
import cv2
from tracer.config import Point, TracerConfig
from tracer.detection import to_gray, threshold_bright, find_ball_candidates
from tracer.geometry import point_in_cone


def select_best_candidate(candidates, last: Point, prev, config: TracerConfig):
    """Choose the nearest candidate inside the forward cone from `last`.

    `prev` gives the velocity direction; if None, the cone degenerates to a
    radius check (used right after impact when no velocity is known yet).
    """
    if not candidates or last is None:
        return None
    direction = Point(0.0, 0.0) if prev is None else Point(last.x - prev.x, last.y - prev.y)
    in_cone = [
        c for c in candidates
        if point_in_cone(c, last, direction, config.cone_length, config.cone_half_angle_deg)
    ]
    if not in_cone:
        return None
    return min(in_cone, key=lambda c: (c.x - last.x) ** 2 + (c.y - last.y) ** 2)


class BallTracker:
    """Stateful tracker wrapping MOG2 background subtraction + detection."""

    def __init__(self, config: TracerConfig):
        self.config = config
        self.bg = cv2.createBackgroundSubtractorMOG2(
            history=config.bg_history,
            varThreshold=config.bg_var_threshold,
            detectShadows=False,
        )
        self.last = None
        self.prev = None

    def prime(self, frame_bgr):
        """Feed a frame to the background model without tracking."""
        self.bg.apply(frame_bgr)

    def update(self, frame_bgr):
        fg = self.bg.apply(frame_bgr)
        bright = threshold_bright(to_gray(frame_bgr), self.config.brightness_min)
        mask = cv2.bitwise_and(fg, bright)
        candidates = find_ball_candidates(mask, self.config)
        chosen = select_best_candidate(candidates, self.last, self.prev, self.config)
        if chosen is not None:
            self.prev = self.last
            self.last = chosen
        return chosen


def track_ball(frames, impact_index: int, seed: Point, config: TracerConfig):
    """Return [(frame_index, Point), ...] starting from the seed at impact."""
    tracker = BallTracker(config)
    for i in range(0, impact_index):
        tracker.prime(frames[i])
    tracker.last = seed
    tracker.prev = None
    detections = [(impact_index, seed)]
    for i in range(impact_index, len(frames)):
        chosen = tracker.update(frames[i])
        if chosen is not None:
            detections.append((i, chosen))
    return detections
