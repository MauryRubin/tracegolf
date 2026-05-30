import os
import cv2
import numpy as np
from tracer.config import Point, TracerConfig
from tracer.pipeline import process_video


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
