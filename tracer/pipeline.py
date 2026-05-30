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


def process_video(input_path, seed, config=TracerConfig(), progress_cb=None):
    def report(p):
        if progress_cb:
            progress_cb(min(1.0, p))

    frames, fps, size = read_video(input_path)
    n = len(frames)
    report(0.05)

    impact = _detect_impact(frames, seed, config, size)
    report(0.3)

    detections = track_ball(frames, impact, seed, config)
    report(0.55)

    points = [p for _, p in detections]
    idxs = [i for i, _ in detections]
    out_frames = list(frames)  # new list; frames replaced as we draw

    if len(points) >= 2:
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
            report(0.55 + 0.35 * (f - impact + 1) / max(1, n - impact))

    tmp = input_path + ".mp4v.mp4"
    write_video(out_frames, tmp, fps, size)
    out = input_path + ".traced.mp4"
    reencode_h264(tmp, out)
    report(1.0)
    return out
