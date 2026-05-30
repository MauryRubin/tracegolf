"""Synthetic frames and videos for testing the CV pipeline without real footage."""
import numpy as np
import pytest


def gray_frame(w=320, h=240, value=120):
    """A flat mid-gray BGR frame."""
    return np.full((h, w, 3), value, dtype=np.uint8)


def draw_disk(frame, cx, cy, radius=5, color=(255, 255, 255)):
    """Return a NEW frame with a filled bright disk drawn on it."""
    import cv2
    out = frame.copy()
    cv2.circle(out, (int(cx), int(cy)), radius, color, -1)
    return out


@pytest.fixture
def blank_frame():
    return gray_frame()


@pytest.fixture
def ball_frame():
    return draw_disk(gray_frame(), 60, 200, radius=5)


@pytest.fixture
def synthetic_swing_frames():
    """30 frames: ball rests, club strikes at frame 8, ball flies on a parabola.

    Returns (frames, seed_xy, impact_index).
    """
    frames = []
    seed = (60, 200)
    impact = 8
    n = 30
    for i in range(n):
        f = gray_frame()
        if i < impact:
            f = draw_disk(f, seed[0], seed[1], radius=5)
        elif i == impact:
            # large change in ROI: dark club bar sweeps through
            import cv2
            f = f.copy()
            cv2.rectangle(f, (40, 180), (90, 220), (20, 20, 20), -1)
        else:
            t = i - impact
            x = seed[0] + 9 * t
            y = seed[1] - (60 * t - 1.8 * t * t)  # rise then fall
            if 0 <= x < 320 and 0 <= y < 240:
                f = draw_disk(f, x, y, radius=4)
        frames.append(f)
    return frames, seed, impact


@pytest.fixture
def synthetic_video(tmp_path, synthetic_swing_frames):
    """Write the synthetic swing to a real .mp4 and return (path, seed, impact)."""
    import cv2
    frames, seed, impact = synthetic_swing_frames
    path = str(tmp_path / "swing.mp4")
    h, w = frames[0].shape[:2]
    vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (w, h))
    for f in frames:
        vw.write(f)
    vw.release()
    return path, seed, impact
