"""End-to-end: video path + seed click -> traced, browser-playable .mp4."""
import numpy as np
from tracer.config import Point, TracerConfig
from tracer.geometry import make_bbox, crop
from tracer.detection import to_gray
from tracer.impact import frame_diff_score, find_impact_index
from tracer.tracking import track_ball
from tracer.curve_fit import fit_polynomial, interpolate_curve, progress_index
from tracer.rendering import draw_trail
from tracer.video_io import read_video, write_video, reencode_h264


def _detect_impact(frames, seed, config, size):
    bbox = make_bbox(seed, config.roi_size, size[0], size[1])
    prev = to_gray(crop(frames[0], bbox))
    scores = []
    for i in range(1, len(frames)):
        curr = to_gray(crop(frames[i], bbox))
        scores.append(frame_diff_score(prev, curr))
        prev = curr
    idx = find_impact_index(scores, config.impact_diff_threshold)
    return 0 if idx is None else idx + 1  # +1: scores[i] compares frame i+1 to i


def _render_trace(frames, detections, config):
    """Draw the progressive arc onto a copy of frames.

    detections: list[(frame_index, Point)] sorted ascending, len may be < 2.
    Rendering starts at the first detection's frame. Returns a new frame list
    (originals kept where nothing is drawn).
    """
    out_frames = list(frames)
    points = [p for _, p in detections]
    idxs = [i for i, _ in detections]
    if len(points) < 2:
        return out_frames
    impact = idxs[0]
    n = len(frames)
    coeffs = fit_polynomial(points, config.poly_degree)
    xs = [p.x for p in points]
    sign = 1.0 if xs[-1] >= xs[0] else -1.0
    dense = interpolate_curve(coeffs, xs[0], xs[-1], config.curve_samples)
    for f in range(impact, n):
        cur_x = float(np.interp(f, idxs, xs, left=xs[0], right=xs[-1]))
        k = progress_index(dense, cur_x, sign)
        out_frames[f] = draw_trail(
            frames[f], dense, k,
            config.line_color, config.line_thickness, config.line_alpha,
        )
    return out_frames


def _write_output(input_path, out_frames, fps, size, report):
    tmp = input_path + ".mp4v.mp4"
    write_video(out_frames, tmp, fps, size)
    out = input_path + ".traced.mp4"
    reencode_h264(tmp, out)
    report(1.0)
    return out


def process_video(input_path, seed, config=TracerConfig(), impact_index=None,
                  progress_cb=None):
    def report(p):
        if progress_cb:
            progress_cb(min(1.0, p))

    frames, fps, size = read_video(input_path)
    n = len(frames)
    report(0.05)

    if impact_index is None:
        impact = _detect_impact(frames, seed, config, size)
    else:
        impact = max(0, min(int(impact_index), n - 1))  # manual override, clamped
    report(0.3)

    detections = track_ball(frames, impact, seed, config)
    report(0.6)

    out_frames = _render_trace(frames, detections, config)
    report(0.9)
    return _write_output(input_path, out_frames, fps, size, report)


def process_video_manual(input_path, anchors, config=TracerConfig(), progress_cb=None):
    """Draw an arc through user-placed anchors: list[(frame_index, Point)].

    Bypasses automatic detection entirely — the human supplies every anchor, so
    the arc lies on the ball. Anchors are clamped to valid frames, sorted, and
    de-duplicated per frame (last click on a frame wins). Requires >= 2 anchors
    on distinct frames.
    """
    def report(p):
        if progress_cb:
            progress_cb(min(1.0, p))

    if len(anchors) < 2:
        raise ValueError("need at least 2 anchor points to draw an arc")

    frames, fps, size = read_video(input_path)
    n = len(frames)
    report(0.25)

    by_frame = {}
    for i, p in anchors:
        by_frame[max(0, min(int(i), n - 1))] = p
    detections = sorted(by_frame.items())  # [(frame_index, Point), ...] ascending
    if len(detections) < 2:
        raise ValueError("anchors must span at least 2 distinct frames")
    report(0.45)

    out_frames = _render_trace(frames, detections, config)
    report(0.9)
    return _write_output(input_path, out_frames, fps, size, report)
