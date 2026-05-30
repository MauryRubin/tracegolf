import os
import cv2
import numpy as np
import tracer.pipeline as pipeline
from tracer.config import Point, TracerConfig
from tracer.pipeline import process_video


def _read_frames(path):
    cap = cv2.VideoCapture(path)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    return frames


def _has_yellow(frame_bgr) -> bool:
    """True if the frame contains tracer-yellow pixels (BGR ~0,255,255)."""
    yellow = (frame_bgr[:, :, 0] < 120) & (frame_bgr[:, :, 1] > 180) & (frame_bgr[:, :, 2] > 180)
    return bool(yellow.sum() > 0)


def test_process_video_creates_traced_output(synthetic_video):
    path, seed, _ = synthetic_video
    progress = []
    out = process_video(path, Point(*seed), TracerConfig(), progress_cb=progress.append)
    assert os.path.exists(out) and os.path.getsize(out) > 0
    assert progress and progress[-1] == 1.0


def test_process_video_draws_colored_pixels(synthetic_video):
    path, seed, _ = synthetic_video
    out = process_video(path, Point(*seed), TracerConfig())
    cap = cv2.VideoCapture(out)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    last = frames[-1]
    # yellow tracer (BGR 0,255,255): some pixels with high G+R, low B
    yellowish = (last[:, :, 0] < 120) & (last[:, :, 1] > 180) & (last[:, :, 2] > 180)
    assert yellowish.sum() > 0


def test_manual_impact_index_skips_autodetect(synthetic_video, monkeypatch):
    path, seed, true_impact = synthetic_video

    def boom(*args, **kwargs):
        raise AssertionError("_detect_impact must not run when impact_index is given")

    monkeypatch.setattr(pipeline, "_detect_impact", boom)
    out = process_video(path, Point(*seed), TracerConfig(), impact_index=true_impact)
    assert os.path.exists(out) and os.path.getsize(out) > 0


def test_manual_impact_no_trace_before_impact(synthetic_video):
    path, seed, true_impact = synthetic_video
    out = process_video(path, Point(*seed), TracerConfig(), impact_index=true_impact)
    frames = _read_frames(out)
    # No tracer should appear on any frame before the chosen impact frame.
    assert not any(_has_yellow(f) for f in frames[:true_impact])


def test_autodetect_used_when_impact_index_none(synthetic_video, monkeypatch):
    path, seed, _ = synthetic_video
    calls = []
    original = pipeline._detect_impact

    def spy(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "_detect_impact", spy)
    process_video(path, Point(*seed), TracerConfig(), impact_index=None)
    assert calls, "auto-detect should run when no manual impact frame is supplied"


def test_render_trace_draws_from_first_detection_frame():
    from tracer.pipeline import _render_trace
    from tests.conftest import gray_frame
    frames = [gray_frame() for _ in range(20)]
    detections = [(5, Point(60, 200)), (10, Point(120, 120)), (15, Point(180, 170))]
    out = _render_trace(frames, detections, TracerConfig())
    # Frames before the first detection are untouched objects; from it on, replaced.
    assert out[4] is frames[4]
    assert out[5] is not frames[5]
    assert out[19] is not frames[19]


def test_process_video_manual_draws_arc_and_starts_at_first_anchor(synthetic_video):
    from tracer.pipeline import process_video_manual
    path, _, _ = synthetic_video
    anchors = [(6, Point(60, 200)), (12, Point(130, 120)), (18, Point(200, 170))]
    out = process_video_manual(path, anchors, TracerConfig())
    frames = _read_frames(out)
    assert not any(_has_yellow(f) for f in frames[:6])   # nothing before first anchor
    assert any(_has_yellow(f) for f in frames[18:])       # arc visible after last anchor


def test_process_video_manual_requires_two_distinct_frames(synthetic_video):
    from tracer.pipeline import process_video_manual
    import pytest
    path, _, _ = synthetic_video
    with pytest.raises(ValueError):
        process_video_manual(path, [(5, Point(60, 200))], TracerConfig())
    with pytest.raises(ValueError):
        process_video_manual(path, [(5, Point(1, 1)), (5, Point(2, 2))], TracerConfig())


def test_process_video_manual_sorts_and_clamps_anchors(synthetic_video):
    from tracer.pipeline import process_video_manual
    path, _, _ = synthetic_video
    # Out of order + an out-of-range frame index that must clamp, not crash.
    anchors = [(18, Point(200, 170)), (6, Point(60, 200)), (9999, Point(250, 200))]
    out = process_video_manual(path, anchors, TracerConfig())
    assert os.path.exists(out) and os.path.getsize(out) > 0
